"""
KPI Calculation Engine — all values derived from SQLite, zero manual entry.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import logging
from datetime import datetime
from typing import List

from sqlalchemy.orm import Session

from config.settings import KPI_THRESHOLDS
from backend.models.base_models import (
    KPISnapshot, MacroPlanning, PlanDeCharge,
    Risque, Issue, ActionPlan, Decision,
    Workshop, FitGap, WRICEF, Deliverable,
    Parametrage, TestCase, Anomalie,
    MigrationMock, CutoverTask, GoLiveChecklist,
    SupportTicket, ContinuousImprovement, AdoptionUtilisateur,
)

log = logging.getLogger(__name__)
LOWER_IS_BETTER = {"risk_exposure", "defect_density", "open_critical_risks"}


def _rag(kpi_id: str, value: float) -> str:
    t = KPI_THRESHOLDS.get(kpi_id)
    if not t:
        return "Vert"
    if kpi_id in LOWER_IS_BETTER:
        return "Vert" if value <= t["green"] else ("Orange" if value <= t["orange"] else "Rouge")
    return "Vert" if value >= t["green"] else ("Orange" if value >= t["orange"] else "Rouge")


def _pct(num: int, den: int) -> float:
    return round(num / den * 100, 1) if den > 0 else 0.0


def _parse_date(raw) -> "datetime | None":
    if not raw:
        return None
    raw = str(raw).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def _has_overdue_task(tasks) -> bool:
    """True si une tâche non 'Terminé' a une Date fin déjà passée."""
    today = datetime.utcnow()
    for t in tasks:
        if (t.statut or "").strip() == "Terminé":
            continue
        end = _parse_date(t.date_fin)
        if end and end < today:
            return True
    return False


def _rag_planning_adherence(pct: float, has_overdue: bool) -> str:
    """
    Règle dédiée à Planning Adherence (pas la grille générique _rag/KPI_THRESHOLDS) :
      <75%  + date dépassée      -> Rouge
      <75%  + date respectée     -> Blanc
      >90%  + date respectée     -> Vert
      >75%  + date respectée     -> Jaune   (75% < pct <= 90%)
      tout le reste (ex: >=75% mais en retard, ou pile 75%) -> Blanc par défaut
    """
    if pct < 75:
        return "Rouge" if has_overdue else "Blanc"
    if not has_overdue:
        if pct > 90:
            return "Vert"
        if pct > 75:
            return "Jaune"
    return "Blanc"


def _snap(project_id, phase, kpi_id, name, category, value, unit="%"):
    return KPISnapshot(
        project_id=project_id, phase=phase, kpi_id=kpi_id,
        kpi_name=name, category=category, value=value,
        unit=unit, rag=_rag(kpi_id, value),
        computed_at=datetime.utcnow(),
    )


def _kpi_prepare(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    tasks = db.query(MacroPlanning).filter(MacroPlanning.project_id == project_id).all()
    if tasks:
        done = sum(1 for t in tasks if (t.statut or "").strip() == "Terminé")
        pct = _pct(done, len(tasks))
        rag = _rag_planning_adherence(pct, _has_overdue_task(tasks))
        snaps.append(KPISnapshot(
            project_id=project_id, phase="PREPARE", kpi_id="planning_adherence",
            kpi_name="Planning Adherence", category="Planning", value=pct,
            unit="%", rag=rag, computed_at=datetime.utcnow(),
        ))
    charges = db.query(PlanDeCharge).filter(PlanDeCharge.project_id == project_id).all()
    if charges:
        planned = sum(c.charge_planifiee_jh or 0 for c in charges)
        actual  = sum(c.charge_reelle_jh or 0 for c in charges)
        snaps.append(_snap(project_id, "PREPARE", "resource_utilization",
                           "Resource Utilization", "Resources",
                           _pct(int(actual), int(planned)) if planned else 0.0))
    return snaps


def _kpi_risks(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    risks   = db.query(Risque).filter(Risque.project_id == project_id).all()
    issues  = db.query(Issue).filter(Issue.project_id == project_id).all()
    actions = db.query(ActionPlan).filter(ActionPlan.project_id == project_id).all()
    decisions = db.query(Decision).filter(Decision.project_id == project_id).all()

    open_risks = sum(1 for r in risks if (r.statut or "").lower() not in ("clos", "résolu", "fermé"))
    critical   = sum(1 for r in risks if (r.impact or "").lower() in ("élevé", "elevé", "eleve")
                     and (r.statut or "").lower() not in ("clos", "résolu", "fermé"))
    snaps.append(_snap(project_id, "ALL", "risk_exposure",
                       "Risk Exposure (Open %)", "Risk",
                       _pct(open_risks, len(risks)) if risks else 0.0))
    snaps.append(_snap(project_id, "ALL", "open_critical_risks",
                       "Critical Open Risks", "Risk", float(critical), "count"))

    closed = sum(1 for i in issues if (i.statut or "").lower() in ("résolu", "clos"))
    snaps.append(_snap(project_id, "ALL", "issue_closure_rate",
                       "Issue Closure Rate", "Governance",
                       _pct(closed, len(issues)) if issues else 0.0))

    cl_a = sum(1 for a in actions if (a.statut or "").lower() in
               ("terminé", "clos", "résolu", "validé", "done", "fermé"))
    snaps.append(_snap(project_id, "ALL", "action_closure_rate",
                       "Action Closure Rate", "Governance",
                       _pct(cl_a, len(actions)) if actions else 0.0))
    snaps.append(_snap(project_id, "ALL", "decision_velocity",
                       "Decisions Logged", "Governance",
                       float(len(decisions)), "count"))
    return snaps


def _kpi_explore(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    ws = db.query(Workshop).filter(Workshop.project_id == project_id).all()
    if ws:
        done = sum(1 for w in ws if (w.statut or "").strip() in ("Terminé", "Réalisé"))
        # Fallback: if no statut set, count workshops whose date is in the past
        if done == 0:
            from datetime import datetime
            today = datetime.utcnow()
            for w in ws:
                if w.date:
                    try:
                        for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
                            try:
                                if datetime.strptime(str(w.date).strip(), fmt) <= today:
                                    done += 1
                                break
                            except ValueError:
                                continue
                    except Exception:
                        pass
        snaps.append(_snap(project_id, "EXPLORE", "workshop_progress",
                           "Workshop Progress", "Functional", _pct(done, len(ws))))
    fg = db.query(FitGap).filter(FitGap.project_id == project_id).all()
    if fg:
        fits = sum(1 for f in fg if (f.fit_gap or "").strip().lower() == "fit")
        snaps.append(_snap(project_id, "EXPLORE", "fit_standard_pct",
                           "Fit-to-Standard %", "Functional", _pct(fits, len(fg))))
        snaps.append(_snap(project_id, "EXPLORE", "open_gaps",
                           "Open Gaps Count", "Functional",
                           float(len(fg) - fits), "count"))
    wricef = db.query(WRICEF).filter(WRICEF.project_id == project_id).all()
    if wricef:
        done_w = sum(1 for w in wricef if (w.statut or "").strip() in
                     ("Terminé", "Livré", "Validé"))
        snaps.append(_snap(project_id, "EXPLORE", "wricef_progress",
                           "WRICEF Completion", "Development", _pct(done_w, len(wricef))))
    delivs = db.query(Deliverable).filter(Deliverable.project_id == project_id).all()
    if delivs:
        validated = sum(1 for d in delivs if (d.statut or "").strip() in ("Validé", "Signé"))
        snaps.append(_snap(project_id, "EXPLORE", "deliverable_validation_rate",
                           "Deliverable Validation Rate", "Quality",
                           _pct(validated, len(delivs))))
    return snaps


def _kpi_realize(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    params = db.query(Parametrage).filter(Parametrage.project_id == project_id).all()
    if params:
        done = sum(1 for p in params if (p.statut or "").strip() == "Terminé")
        snaps.append(_snap(project_id, "REALIZE", "config_progress",
                           "Configuration Progress", "Development", _pct(done, len(params))))
    tests = db.query(TestCase).filter(TestCase.project_id == project_id,
                                      TestCase.phase == "REALIZE").all()
    if tests:
        passed = sum(1 for t in tests if (t.resultat or "").strip().upper() == "OK")
        snaps.append(_snap(project_id, "REALIZE", "test_pass_rate",
                           "Test Pass Rate (Realize)", "Quality", _pct(passed, len(tests))))
        anomalies = db.query(Anomalie).filter(Anomalie.project_id == project_id,
                                              Anomalie.phase == "REALIZE").count()
        snaps.append(_snap(project_id, "REALIZE", "defect_density",
                           "Defect Density", "Quality", _pct(anomalies, len(tests))))
    mocks = db.query(MigrationMock).filter(MigrationMock.project_id == project_id).all()
    if mocks:
        rates = []
        for m in mocks:
            try:
                rates.append(float(str(m.taux_reussite or "0").replace("%", "").strip()))
            except ValueError:
                pass
        if rates:
            snaps.append(_snap(project_id, "REALIZE", "migration_success_rate",
                               "Data Migration Success Rate", "Data",
                               round(sum(rates) / len(rates), 1)))
    return snaps


def _kpi_deploy(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    uat = db.query(TestCase).filter(TestCase.project_id == project_id,
                                    TestCase.test_type == "UAT").all()
    if uat:
        signed = sum(1 for t in uat if (t.signoff or "").strip() in ("Signé", "OK"))
        snaps.append(_snap(project_id, "DEPLOY", "uat_signoff_rate",
                           "UAT Sign-Off Rate", "Quality", _pct(signed, len(uat))))
    cutover = db.query(CutoverTask).filter(CutoverTask.project_id == project_id).all()
    if cutover:
        done = sum(1 for c in cutover if (c.statut or "").strip() in ("Terminé", "OK"))
        snaps.append(_snap(project_id, "DEPLOY", "cutover_readiness",
                           "Cutover Readiness", "Deployment", _pct(done, len(cutover))))
    checklist = db.query(GoLiveChecklist).filter(
        GoLiveChecklist.project_id == project_id).all()
    if checklist:
        ok = sum(1 for c in checklist if (c.statut or "").strip().upper() == "OK")
        snaps.append(_snap(project_id, "DEPLOY", "golive_readiness",
                           "Go-Live Readiness", "Deployment", _pct(ok, len(checklist))))
    return snaps


def _kpi_run(db: Session, project_id: int) -> List[KPISnapshot]:
    snaps = []
    tickets = db.query(SupportTicket).filter(SupportTicket.project_id == project_id).all()
    if tickets:
        sla_ok = sum(1 for t in tickets if (t.sla_respecte or "").strip().upper() == "O")
        snaps.append(_snap(project_id, "RUN", "sla_compliance",
                           "SLA Compliance Rate", "Operations", _pct(sla_ok, len(tickets))))
    adoptions = db.query(AdoptionUtilisateur).filter(
        AdoptionUtilisateur.project_id == project_id).all()
    if adoptions:
        rates = []
        for a in adoptions:
            try:
                rates.append(float(str(a.taux_adoption or "0").replace("%", "").strip()))
            except ValueError:
                pass
        if rates:
            snaps.append(_snap(project_id, "RUN", "user_adoption",
                               "User Adoption (avg)", "Operations",
                               round(sum(rates) / len(rates), 1)))
    ci = db.query(ContinuousImprovement).filter(
        ContinuousImprovement.project_id == project_id).all()
    if ci:
        delivered = sum(1 for c in ci if c.date_livree and
                        str(c.date_livree).strip() not in ("", "None"))
        snaps.append(_snap(project_id, "RUN", "ci_delivery_rate",
                           "CI Delivery Rate", "Operations", _pct(delivered, len(ci))))
    return snaps


def _programme_health_index(snaps: List[KPISnapshot], project_id: int) -> KPISnapshot:
    weights = {"planning_adherence": 15, "risk_exposure": 15,
               "issue_closure_rate": 10, "workshop_progress": 10,
               "wricef_progress": 10, "test_pass_rate": 10,
               "migration_success_rate": 10, "uat_signoff_rate": 10, "user_adoption": 10}
    kpi_map = {s.kpi_id: s.value for s in snaps}
    total_w, weighted_sum = 0, 0.0
    for kid, w in weights.items():
        if kid in kpi_map:
            v = kpi_map[kid]
            if kid in LOWER_IS_BETTER:
                v = max(0.0, 100.0 - v)
            weighted_sum += v * w
            total_w += w
    phi = round(weighted_sum / total_w, 1) if total_w else 0.0
    return _snap(project_id, "ALL", "programme_health_index",
                 "Programme Health Index", "Executive", phi)


def recalculate_all_kpis(db: Session, project_id: int) -> List[KPISnapshot]:
    all_snaps: List[KPISnapshot] = []
    all_snaps += _kpi_prepare(db, project_id)
    all_snaps += _kpi_risks(db, project_id)
    all_snaps += _kpi_explore(db, project_id)
    all_snaps += _kpi_realize(db, project_id)
    all_snaps += _kpi_deploy(db, project_id)
    all_snaps += _kpi_run(db, project_id)
    all_snaps.append(_programme_health_index(all_snaps, project_id))
    db.query(KPISnapshot).filter(KPISnapshot.project_id == project_id).delete()
    for s in all_snaps:
        db.add(s)
    db.flush()
    db.commit()
    log.info(f"KPIs recalculated: {len(all_snaps)} computed")
    return all_snaps


def recalculate_kpis_for_file(db: Session, path: Path, project_id: int):
    return recalculate_all_kpis(db, project_id)