"""FastAPI router — all /api/v1 endpoints."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import asyncio
import json
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from backend.database.engine import get_db
from backend.models.base_models import (
    Project, KPISnapshot, Alert, Risque, Issue,
    Workshop, FitGap, WRICEF, TestCase, MacroPlanning, SupportTicket,
    TimelinePhase, TimelineTask,
)
from backend.api.schemas import (
    ProjectCreate, ProjectOut, KPIOut, AlertOut, RisqueOut, IssueOut,
    WorkshopOut, FitGapOut, WRICEFOut, TestCaseOut, MacroPlanningOut,
    SupportTicketOut, SyncResult, DashboardSummary,
    TimelineOut, TimelineSiteOut, TimelinePhaseOut, TimelineTaskOut,
    ActionPlanOut, DecisionOut,
)
from backend.excel.parser import sync_all_phases
from backend.kpi.engine import recalculate_all_kpis
from backend.alerts.engine import process_alerts
from backend.alerts.deadline_engine import process_deadline_alerts
from backend.services.watcher import subscribe_sse, unsubscribe_sse

router = APIRouter()
log = logging.getLogger(__name__)


# ── Projects ──────────────────────────────────────────────────────────────────

@router.get("/projects", response_model=List[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).all()


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    p = Project(**payload.model_dump())
    db.add(p); db.commit(); db.refresh(p)
    return p


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(404, "Project not found")
    return p


# ── Sync ──────────────────────────────────────────────────────────────────────

@router.post("/projects/{project_id}/sync", response_model=SyncResult)
def sync_project(project_id: int, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(404, "Project not found")
    files    = sync_all_phases(db, project_id)
    kpis     = recalculate_all_kpis(db, project_id)
    alerts   = process_alerts(db, kpis, project_id)
    d_alerts = process_deadline_alerts(db, project_id)
    db.commit()
    return SyncResult(
        files_synced=files,
        kpis_computed=len(kpis),
        alerts_created=len(alerts) + len(d_alerts),
        message=f"Sync complet : {len(alerts)} alertes KPI + {len(d_alerts)} rappels d'échéance.",
    )


@router.post("/projects/{project_id}/check-deadlines")
def check_deadlines(project_id: int, db: Session = Depends(get_db)):
    """Déclenche manuellement la vérification des échéances sans re-sync Excel."""
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(404, "Project not found")
    new_alerts = process_deadline_alerts(db, project_id)
    return {"deadline_alerts_created": len(new_alerts)}


# ── KPIs ──────────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/kpis", response_model=List[KPIOut])
def get_kpis(project_id: int, phase: Optional[str] = Query(None),
             category: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(KPISnapshot).filter(KPISnapshot.project_id == project_id)
    if phase:
        q = q.filter(KPISnapshot.phase == phase.upper())
    if category:
        q = q.filter(KPISnapshot.category == category)
    return q.order_by(KPISnapshot.phase, KPISnapshot.kpi_name).all()


@router.get("/projects/{project_id}/kpis/{kpi_id}", response_model=KPIOut)
def get_kpi(project_id: int, kpi_id: str, db: Session = Depends(get_db)):
    snap = (db.query(KPISnapshot)
            .filter(KPISnapshot.project_id == project_id,
                    KPISnapshot.kpi_id == kpi_id)
            .order_by(KPISnapshot.computed_at.desc()).first())
    if not snap:
        raise HTTPException(404, f"KPI '{kpi_id}' not found")
    return snap


# ── Dashboard ─────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/dashboard", response_model=DashboardSummary)
def get_dashboard(project_id: int, db: Session = Depends(get_db)):
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(404, "Project not found")
    kpis    = db.query(KPISnapshot).filter(KPISnapshot.project_id == project_id).all()
    kpi_map = {k.kpi_id: k.value for k in kpis}
    unread  = db.query(Alert).filter(Alert.project_id == project_id,
                                     Alert.is_read == False,
                                     Alert.resolved_at == None).count()  # noqa: E711
    c_risks = db.query(Risque).filter(Risque.project_id == project_id,
                                      Risque.impact == "Élevé").filter(
        ~Risque.statut.in_(["Clos", "Résolu"])).count()
    o_issues = db.query(Issue).filter(Issue.project_id == project_id).filter(
        ~Issue.statut.in_(["Résolu", "Clos"])).count()
    return DashboardSummary(
        project=ProjectOut.model_validate(p),
        programme_health_index=kpi_map.get("programme_health_index", 0.0),
        kpis=[KPIOut.model_validate(k) for k in kpis],
        unread_alerts=unread, critical_risks=c_risks, open_issues=o_issues,
        planning_adherence=kpi_map.get("planning_adherence"),
        test_pass_rate=kpi_map.get("test_pass_rate"),
        migration_success_rate=kpi_map.get("migration_success_rate"),
        user_adoption=kpi_map.get("user_adoption"),
    )


# ── Alerts ────────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/alerts", response_model=List[AlertOut])
def get_alerts(project_id: int, unread_only: bool = Query(False),
               db: Session = Depends(get_db)):
    q = db.query(Alert).filter(Alert.project_id == project_id,
                               Alert.resolved_at == None)  # noqa: E711
    if unread_only:
        q = q.filter(Alert.is_read == False)  # noqa: E712
    return q.order_by(Alert.created_at.desc()).all()


@router.patch("/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, db: Session = Depends(get_db)):
    a = db.query(Alert).filter(Alert.id == alert_id).first()
    if not a:
        raise HTTPException(404, "Alert not found")
    a.is_read = True; db.commit()
    return {"ok": True}


# ── Risks & Issues ────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/risks", response_model=List[RisqueOut])
def get_risks(project_id: int, phase: Optional[str] = Query(None),
              db: Session = Depends(get_db)):
    q = db.query(Risque).filter(Risque.project_id == project_id)
    if phase:
        q = q.filter(Risque.phase == phase.upper())
    return q.all()


@router.get("/projects/{project_id}/issues", response_model=List[IssueOut])
def get_issues(project_id: int, phase: Optional[str] = Query(None),
               db: Session = Depends(get_db)):
    q = db.query(Issue).filter(Issue.project_id == project_id)
    if phase:
        q = q.filter(Issue.phase == phase.upper())
    return q.all()


@router.get("/projects/{project_id}/actions", response_model=List[ActionPlanOut])
def get_actions(project_id: int, phase: Optional[str] = Query(None),
                db: Session = Depends(get_db)):
    from backend.models.base_models import ActionPlan
    q = db.query(ActionPlan).filter(ActionPlan.project_id == project_id)
    if phase:
        q = q.filter(ActionPlan.phase == phase.upper())
    return q.all()


@router.get("/projects/{project_id}/decisions", response_model=List[DecisionOut])
def get_decisions(project_id: int, phase: Optional[str] = Query(None),
                  db: Session = Depends(get_db)):
    from backend.models.base_models import Decision
    q = db.query(Decision).filter(Decision.project_id == project_id)
    if phase:
        q = q.filter(Decision.phase == phase.upper())
    return q.all()


# ── Planning ──────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/planning", response_model=List[MacroPlanningOut])
def get_planning(project_id: int, db: Session = Depends(get_db)):
    return db.query(MacroPlanning).filter(
        MacroPlanning.project_id == project_id
    ).order_by(MacroPlanning.date_debut).all()


# ── Project Timeline ──────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/timeline", response_model=TimelineOut)
def get_timeline(project_id: int, db: Session = Depends(get_db)):
    """
    Returns the project timeline grouped by site then phase with tasks.
    Computed from the 'project plan' sheet of 02_Master_Project_Plan.xlsx.
    """
    phases = (
        db.query(TimelinePhase)
        .filter(TimelinePhase.project_id == project_id)
        .order_by(TimelinePhase.site, TimelinePhase.start_date)
        .all()
    )
    tasks = (
        db.query(TimelineTask)
        .filter(TimelineTask.project_id == project_id)
        .order_by(TimelineTask.site, TimelineTask.phase, TimelineTask.start_date)
        .all()
    )

    # Index tasks by (site, phase)
    from collections import defaultdict
    task_map: dict = defaultdict(list)
    for t in tasks:
        task_map[(t.site, t.phase)].append(TimelineTaskOut.model_validate(t))

    # Build site → phases structure
    site_map: dict = {}
    for ph in phases:
        if ph.site not in site_map:
            site_map[ph.site] = {}
        ph_out = TimelinePhaseOut(
            id=ph.id,
            site=ph.site,
            phase=ph.phase,
            start_date=ph.start_date,
            end_date=ph.end_date,
            progress=ph.progress,
            tasks=task_map.get((ph.site, ph.phase), []),
        )
        # Keep first occurrence per phase per site (dedup)
        if ph.phase not in site_map[ph.site]:
            site_map[ph.site][ph.phase] = ph_out

    ordered_phases = [
        "Project Preparation", "Fit to Coremodel",
        "Realize", "Deploy", "Go-live", "Hypercare and Guaranty",
    ]

    sites_out: list[TimelineSiteOut] = []
    for site, phases_dict in site_map.items():
        sorted_phases = sorted(
            phases_dict.values(),
            key=lambda p: ordered_phases.index(p.phase)
            if p.phase in ordered_phases else 99,
        )
        sites_out.append(TimelineSiteOut(site=site, phases=sorted_phases))

    sites_out.sort(key=lambda s: s.site)

    return TimelineOut(
        sites=[s.site for s in sites_out],
        data=sites_out,
    )


# ── Workshops ─────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/workshops", response_model=List[WorkshopOut])
def get_workshops(project_id: int, module: Optional[str] = Query(None),
                  db: Session = Depends(get_db)):
    q = db.query(Workshop).filter(Workshop.project_id == project_id)
    if module:
        q = q.filter(Workshop.module == module)
    return q.all()


# ── Fit-Gap / WRICEF ──────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/fitgap", response_model=List[FitGapOut])
def get_fitgap(project_id: int, module: Optional[str] = Query(None),
               fit_gap: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(FitGap).filter(FitGap.project_id == project_id)
    if module:
        q = q.filter(FitGap.module == module)
    if fit_gap:
        q = q.filter(FitGap.fit_gap == fit_gap)
    return q.all()


@router.get("/projects/{project_id}/wricef", response_model=List[WRICEFOut])
def get_wricef(project_id: int, statut: Optional[str] = Query(None),
               db: Session = Depends(get_db)):
    q = db.query(WRICEF).filter(WRICEF.project_id == project_id)
    if statut:
        q = q.filter(WRICEF.statut == statut)
    return q.all()


# ── Tests ─────────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/tests", response_model=List[TestCaseOut])
def get_tests(project_id: int, phase: Optional[str] = Query(None),
              test_type: Optional[str] = Query(None), db: Session = Depends(get_db)):
    q = db.query(TestCase).filter(TestCase.project_id == project_id)
    if phase:
        q = q.filter(TestCase.phase == phase.upper())
    if test_type:
        q = q.filter(TestCase.test_type == test_type)
    return q.all()


# ── Tickets ───────────────────────────────────────────────────────────────────

@router.get("/projects/{project_id}/tickets", response_model=List[SupportTicketOut])
def get_tickets(project_id: int, db: Session = Depends(get_db)):
    return db.query(SupportTicket).filter(
        SupportTicket.project_id == project_id).all()


# ── SSE ───────────────────────────────────────────────────────────────────────

@router.get("/events")
async def sse_stream():
    """Server-Sent Events — pushed whenever an Excel file changes."""
    q = subscribe_sse()

    async def generator():
        try:
            while True:
                try:
                    data = await asyncio.wait_for(q.get(), timeout=30.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            unsubscribe_sse(q)

    return StreamingResponse(generator(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})
