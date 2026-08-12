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
LOWER_IS_BETTER = {
    "risk_exposure", "defect_density", "open_critical_risks",
    # KPIs par phase
    "risk_exposure_prepare", "risk_exposure_explore",
    "risk_exposure_realize", "risk_exposure_deploy",
    "open_critical_risks_prepare", "open_critical_risks_explore",
    "open_critical_risks_realize", "open_critical_risks_deploy",
}


def _rag(kpi_id: str, value: float) -> str:
    t = KPI_THRESHOLDS.get(kpi_id)
    if not t:
        return "Vert"
    if kpi_id in LOWER_IS_BETTER:
        return "Vert" if value <= t["green"] else ("Orange" if value <= t["orange"] else "Rouge")
    return "Vert" if value >= t["green"] else ("Orange" if value >= t["orange"] else "Rouge")


def _pct(num: int, den: int) -> float:
    return round(num / den * 100, 1) if den > 0 else 0.0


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
        snaps.append(_snap(project_id, "PREPARE", "planning_adherence",
                           "Planning Adherence", "Planning", _pct(done, len(tasks))))
    charges = db.query(PlanDeCharge).filter(PlanDeCharge.project_id == project_id).all()
    if charges:
        planned = sum(c.charge_planifiee_jh or 0 for c in charges)
        actual  = sum(c.charge_reelle_jh or 0 for c in charges)
        snaps.append(_snap(project_id, "PREPARE", "resource_utilization",
                           "Resource Utilization", "Resources",
                           _pct(int(actual), int(planned)) if planned else 0.0))
    return snaps


def _kpi_risks(db: Session, project_id: int) -> List[KPISnapshot]:
    """
    Calcule les KPIs RAID **par phase** — chaque KPI est divisé uniquement
    par les éléments de la phase concernée, pas sur la totalité du projet.
    Produit aussi un KPI ALL pour le dashboard exécutif (agrégat global).
    """
    snaps: List[KPISnapshot] = []

    # ── Statuts considérés comme "clos" ──────────────────────────────────────
    CLOSED_RISK    = {"clos", "résolu", "fermé"}
    CLOSED_ISSUE   = {"résolu", "clos"}
    CLOSED_ACTION  = {"terminé", "clos", "résolu", "validé", "done", "fermé"}
    CRITICAL_IMPACT = {"élevé", "elevé", "eleve"}

    # ── Calcul par phase ──────────────────────────────────────────────────────
    for phase in ("PREPARE", "EXPLORE", "REALIZE", "DEPLOY"):
        risks   = db.query(Risque).filter(
            Risque.project_id == project_id,
            Risque.phase == phase,
        ).all()
        issues  = db.query(Issue).filter(
            Issue.project_id == project_id,
            Issue.phase == phase,
        ).all()
        actions = db.query(ActionPlan).filter(
            ActionPlan.project_id == project_id,
            ActionPlan.phase == phase,
        ).all()
        decisions = db.query(Decision).filter(
            Decision.project_id == project_id,
            Decision.phase == phase,
        ).all()

        # ── Risk Exposure par phase ───────────────────────────────────────────
        if risks:
            open_risks = sum(
                1 for r in risks
                if (r.statut or "").lower() not in CLOSED_RISK
            )
            critical = sum(
                1 for r in risks
                if (r.impact or "").lower() in CRITICAL_IMPACT
                and (r.statut or "").lower() not in CLOSED_RISK
            )
            snaps.append(_snap(
                project_id, phase, f"risk_exposure_{phase.lower()}",
                f"Risk Exposure ({phase})", "Risk",
                _pct(open_risks, len(risks)),
            ))
            snaps.append(_snap(
                project_id, phase, f"open_critical_risks_{phase.lower()}",
                f"Critical Open Risks ({phase})", "Risk",
                float(critical), "count",
            ))

        # ── Issue Closure Rate par phase ──────────────────────────────────────
        if issues:
            closed_issues = sum(
                1 for i in issues
                if (i.statut or "").lower() in CLOSED_ISSUE
            )
            snaps.append(_snap(
                project_id, phase, f"issue_closure_rate_{phase.lower()}",
                f"Issue Closure Rate ({phase})", "Governance",
                _pct(closed_issues, len(issues)),
            ))

        # ── Action Closure Rate par phase ─────────────────────────────────────
        if actions:
            closed_actions = sum(
                1 for a in actions
                if (a.statut or "").lower() in CLOSED_ACTION
            )
            snaps.append(_snap(
                project_id, phase, f"action_closure_rate_{phase.lower()}",
                f"Action Closure Rate ({phase})", "Governance",
                _pct(closed_actions, len(actions)),
            ))

        # ── Decisions Logged par phase ────────────────────────────────────────
        if decisions:
            snaps.append(_snap(
                project_id, phase, f"decision_velocity_{phase.lower()}",
                f"Decisions Logged ({phase})", "Governance",
                float(len(decisions)), "count",
            ))

    # ── KPIs ALL (agrégat toutes phases — utilisés par le dashboard exécutif) ─
    all_risks   = db.query(Risque).filter(Risque.project_id == project_id).all()
    all_issues  = db.query(Issue).filter(Issue.project_id == project_id).all()
    all_actions = db.query(ActionPlan).filter(ActionPlan.project_id == project_id).all()
    all_decisions = db.query(Decision).filter(Decision.project_id == project_id).all()

    if all_risks:
        open_all = sum(
            1 for r in all_risks
            if (r.statut or "").lower() not in {"clos", "résolu", "fermé"}
        )
        critical_all = sum(
            1 for r in all_risks
            if (r.impact or "").lower() in {"élevé", "elevé", "eleve"}
            and (r.statut or "").lower() not in {"clos", "résolu", "fermé"}
        )
        snaps.append(_snap(project_id, "ALL", "risk_exposure",
                           "Risk Exposure (Open %)", "Risk",
                           _pct(open_all, len(all_risks))))
        snaps.append(_snap(project_id, "ALL", "open_critical_risks",
                           "Critical Open Risks", "Risk",
                           float(critical_all), "count"))

    if all_issues:
        closed_all = sum(
            1 for i in all_issues
            if (i.statut or "").lower() in {"résolu", "clos"}
        )
        snaps.append(_snap(project_id, "ALL", "issue_closure_rate",
                           "Issue Closure Rate", "Governance",
                           _pct(closed_all, len(all_issues))))

    if all_actions:
        cl_all = sum(
            1 for a in all_actions
            if (a.statut or "").lower() in
            {"terminé", "clos", "résolu", "validé", "done", "fermé"}
        )
        snaps.append(_snap(project_id, "ALL", "action_closure_rate",
                           "Action Closure Rate", "Governance",
                           _pct(cl_all, len(all_actions))))

    snaps.append(_snap(project_id, "ALL", "decision_velocity",
                       "Decisions Logged", "Governance",
                       float(len(all_decisions)), "count"))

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


def _project_schedule_health(db: Session, project_id: int) -> List[KPISnapshot]:
    """
    Project Schedule Health (PSH) — mesure le respect des délais du projet.

    Pour chaque site (COFICAB EGYPT, INDIA, etc.) et chaque phase en cours
    (date_début ≤ aujourd'hui ≤ date_fin), on calcule un SPI :

        SPI = Avancement réel moyen des tâches
              ─────────────────────────────────
              Avancement théorique selon le calendrier

    Avancement théorique = (aujourd'hui − date_début) / (date_fin − date_début) × 100

    Puis le PSH global = moyenne des SPI de toutes les phases actives,
    tous sites confondus (ou du premier site si plusieurs).

    Cas particuliers :
    - Phase non commencée (aujourd'hui < date_début) → ignorée (pas encore applicable)
    - Phase terminée (aujourd'hui > date_fin + 7 jours) → ignorée (archivée)
    - Phase terminée récemment (≤ 7 jours après date_fin) → SPI = avancement réel / 100
    - Aucune tâche avec progress → avancement réel = 0 (retard supposé)
    """
    from backend.models.base_models import TimelinePhase, TimelineTask

    today = datetime.utcnow().date()
    snaps: List[KPISnapshot] = []

    DATE_FMTS = ["%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"]

    def _parse(raw: str | None):
        if not raw:
            return None
        for fmt in DATE_FMTS:
            try:
                return datetime.strptime(str(raw).strip()[:10], fmt[:10]).date()
            except ValueError:
                continue
        return None

    # ── Récupérer toutes les phases timeline ──────────────────────────────────
    all_phases = (
        db.query(TimelinePhase)
        .filter(TimelinePhase.project_id == project_id)
        .all()
    )
    all_tasks = (
        db.query(TimelineTask)
        .filter(TimelineTask.project_id == project_id)
        .all()
    )

    if not all_phases:
        return snaps   # données timeline absentes, PSH non calculable

    # Indexer les tâches par (site, phase)
    from collections import defaultdict
    task_map: dict = defaultdict(list)
    for t in all_tasks:
        task_map[(t.site, t.phase)].append(t)

    # ── Calculer SPI par phase et par site ────────────────────────────────────
    spi_values: List[float] = []          # collecte des SPI pour la moyenne globale
    phase_details: List[dict] = []        # pour les KPIs individuels par phase

    # Grouper par site
    sites: dict = defaultdict(list)
    for ph in all_phases:
        sites[ph.site].append(ph)

    # Utiliser le premier site comme référence principale (ou agréger tous)
    # On agrège tous les sites pour éviter biais mono-site
    for site, phases in sites.items():
        for ph in phases:
            start = _parse(ph.start_date)
            end   = _parse(ph.end_date)
            if not start or not end or end <= start:
                continue

            total_days   = (end - start).days
            elapsed_days = (today - start).days

            # Phase non commencée → passer
            if elapsed_days < 0:
                continue

            # Phase très ancienne (> 30 jours après fin) → passer
            if elapsed_days > total_days + 30:
                continue

            # Avancement théorique (ce qui aurait dû être fait)
            theo_pct = min(elapsed_days / total_days * 100, 100.0)

            # Avancement réel moyen des tâches de cette phase
            tasks = task_map.get((ph.site, ph.phase), [])
            prog_values = [
                t.progress * 100
                for t in tasks
                if t.progress is not None
            ]
            real_pct = round(sum(prog_values) / len(prog_values), 1) if prog_values else 0.0

            # SPI = réel / théorique (plafonné à 1.0 = pas de "sur-avancement" pénalisant)
            if theo_pct > 0:
                spi = min(real_pct / theo_pct, 1.0)
            else:
                spi = 1.0  # Phase vient de démarrer

            spi_values.append(spi)
            phase_details.append({
                "site":      site,
                "phase":     ph.phase,
                "spi":       spi,
                "real_pct":  real_pct,
                "theo_pct":  theo_pct,
                "start":     ph.start_date,
                "end":       ph.end_date,
            })

    if not spi_values:
        return snaps

    # PSH global = moyenne des SPI × 100 (exprimé en %)
    psh_global = round(sum(spi_values) / len(spi_values) * 100, 1)

    snaps.append(_snap(
        project_id, "ALL",
        "project_schedule_health",
        "Project Schedule Health",
        "Executive",
        psh_global,
    ))

    # KPI par phase active (premier site uniquement pour éviter doublons dans les cards)
    seen_phases: set = set()
    for d in phase_details:
        key = d["phase"]
        if key in seen_phases:
            continue
        seen_phases.add(key)
        snaps.append(_snap(
            project_id, "ALL",
            f"psh_{d['phase'].lower().replace(' ', '_').replace('-', '_')}",
            f"SPI — {d['phase']}",
            "Schedule",
            round(d["spi"] * 100, 1),
        ))

    log.info(
        f"PSH calculated: {psh_global:.1f}% "
        f"({len(spi_values)} active phases, sites={list(sites.keys())})"
    )
    return snaps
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
    all_snaps += _project_schedule_health(db, project_id)   # ← PSH
    db.query(KPISnapshot).filter(KPISnapshot.project_id == project_id).delete()
    for s in all_snaps:
        db.add(s)
    db.flush()
    db.commit()
    log.info(f"KPIs recalculated: {len(all_snaps)} computed")
    return all_snaps


def recalculate_kpis_for_file(db: Session, path: Path, project_id: int):
    return recalculate_all_kpis(db, project_id)
