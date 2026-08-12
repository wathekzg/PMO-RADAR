"""
Excel parser — maps every workbook sheet to ORM objects.
Single Source of Truth: all persisted data originates here.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import logging
from datetime import datetime
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from config.settings import PHASE_DIRS

log = logging.getLogger(__name__)


# ── helpers ───────────────────────────────────────────────────────────────────

def _safe_str(val) -> Optional[str]:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    return str(val).strip()


def _safe_float(val) -> Optional[float]:
    try:
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return None
        return float(str(val).replace("%", "").replace(",", ".").strip())
    except (ValueError, TypeError):
        return None


def _safe_int(val) -> Optional[int]:
    f = _safe_float(val)
    return int(f) if f is not None else None


def _read_sheet(path: Path, sheet_name: str) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_excel(path, sheet_name=sheet_name, header=0, dtype=str)
        return df.dropna(how="all")
    except Exception as e:
        log.warning(f"Cannot read {path.name}!{sheet_name}: {e}")
        return None


def _upsert_bulk(db: Session, model, project_id: int, phase: str,
                 new_rows: list, source_file: str):
    """Delete existing rows for this project+source then bulk-insert new rows."""
    db.query(model).filter(
        model.project_id == project_id,
        model.source_file == source_file,
    ).delete(synchronize_session=False)
    db.flush()
    for obj in new_rows:
        obj.project_id = project_id
        obj.source_file = source_file
        obj.synced_at = datetime.utcnow()
        db.add(obj)
    db.flush()
    log.info(f"Synced {len(new_rows)} rows → {model.__tablename__}")


# ── PREPARE ───────────────────────────────────────────────────────────────────

def parse_pmp(db: Session, path: Path, project_id: int):
    from backend.models.base_models import Gouvernance, RACI, Staffing
    src = str(path)
    df = _read_sheet(path, "Gouvernance")
    if df is not None:
        _upsert_bulk(db, Gouvernance, project_id, "PREPARE", [
            Gouvernance(instance=_safe_str(r.get("Instance")),
                        role=_safe_str(r.get("Rôle")),
                        frequence_reunion=_safe_str(r.get("Fréquence réunion")),
                        participants=_safe_str(r.get("Participants")),
                        objet=_safe_str(r.get("Objet")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "RACI")
    if df is not None:
        _upsert_bulk(db, RACI, project_id, "PREPARE", [
            RACI(activite_livrable=_safe_str(r.get("Activité/Livrable")),
                 responsible=_safe_str(r.get("R")), accountable=_safe_str(r.get("A")),
                 consulted=_safe_str(r.get("C")), informed=_safe_str(r.get("I")),
                 phase=_safe_str(r.get("Phase")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Staffing")
    if df is not None:
        _upsert_bulk(db, Staffing, project_id, "PREPARE", [
            Staffing(nom=_safe_str(r.get("Nom")), role=_safe_str(r.get("Rôle")),
                     module=_safe_str(r.get("Module")),
                     pct_allocation=_safe_float(r.get("% Allocation")),
                     date_debut=_safe_str(r.get("Date début")),
                     date_fin=_safe_str(r.get("Date fin")))
            for _, r in df.iterrows()], src)


def parse_master_plan(db: Session, path: Path, project_id: int):
    from backend.models.base_models import MacroPlanning, PlanDeCharge
    src = str(path)
    df = _read_sheet(path, "Macro-planning")
    if df is not None:
        _upsert_bulk(db, MacroPlanning, project_id, "PREPARE", [
            MacroPlanning(tache_jalon=_safe_str(r.get("Tâche/Jalon")),
                          phase=_safe_str(r.get("Phase")),
                          date_debut=_safe_str(r.get("Date début")),
                          date_fin=_safe_str(r.get("Date fin")),
                          statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Plan de charge")
    if df is not None:
        _upsert_bulk(db, PlanDeCharge, project_id, "PREPARE", [
            PlanDeCharge(ressource=_safe_str(r.get("Ressource")),
                         module=_safe_str(r.get("Module")),
                         charge_planifiee_jh=_safe_float(r.get("Charge planifiée (j/h)")),
                         charge_reelle_jh=_safe_float(r.get("Charge réelle (j/h)")))
            for _, r in df.iterrows()], src)
    # ── Project Plan timeline sheet ───────────────────────────────────────────
    parse_project_plan_timeline(db, path, project_id)


def parse_project_plan_timeline(db: Session, path: Path, project_id: int):
    """
    Parse the 'project plan' sheet from 02_Master_Project_Plan.xlsx.
    Structure:
      Col 0 : task/phase/site name
      Col 1 : Inetum
      Col 2 : Coficab
      Col 3 : Start date
      Col 4 : End date
      Col 5 : Progress (0-1 float)
    Rows without Col3/Col4 are headers/empty. Site rows (e.g. COFICAB EGYPT)
    have no start/end date. Phase rows (e.g. Project Preparation) have no
    progress. Task rows have all fields.
    """
    from backend.models.base_models import TimelinePhase, TimelineTask

    try:
        raw = pd.read_excel(path, sheet_name="project plan", header=0, dtype=str)
    except Exception as e:
        log.warning(f"Cannot read project plan sheet: {e}")
        return

    PHASE_NAMES = {
        "Project Preparation", "Fit to Coremodel",
        "Realize", "Deploy", "Go-live", "Hypercare and Guaranty",
    }
    SITE_NAMES = {
        "COFICAB EGYPT", "COFICAB INDIA", "COFICAB KENITRA",
        "COFICAB MA & INT", "COFICAB MAROCCO TANGIER",
    }

    src = str(path)

    # Delete existing timeline data for this project/file
    db.query(TimelinePhase).filter(
        TimelinePhase.project_id == project_id,
        TimelinePhase.source_file == src,
    ).delete(synchronize_session=False)
    db.query(TimelineTask).filter(
        TimelineTask.project_id == project_id,
        TimelineTask.source_file == src,
    ).delete(synchronize_session=False)
    db.flush()

    current_site: str | None = None
    current_phase: str | None = None
    phase_rows: list = []
    task_rows: list = []

    def _fmt_date(raw_val: str | None) -> str | None:
        if not raw_val or raw_val in ("nan", "None", "NaT", ""):
            return None
        # Remove time part if present
        s = raw_val.split(" ")[0]
        return s

    for _, row in raw.iterrows():
        name  = _safe_str(row.iloc[0])
        start = _fmt_date(_safe_str(row.iloc[3]))
        end   = _fmt_date(_safe_str(row.iloc[4]))
        prog_raw = _safe_str(row.iloc[5])
        prog: float | None = None
        try:
            if prog_raw and prog_raw not in ("nan", ""):
                prog = float(prog_raw)
        except (ValueError, TypeError):
            pass

        if not name or name in ("nan", "NaN"):
            continue

        if name in SITE_NAMES:
            current_site = name
            current_phase = None
            continue

        if name in PHASE_NAMES and current_site:
            current_phase = name
            if start and end:
                phase_rows.append(TimelinePhase(
                    project_id=project_id,
                    site=current_site,
                    phase=name,
                    start_date=start,
                    end_date=end,
                    progress=prog,
                    source_file=src,
                    synced_at=datetime.utcnow(),
                ))
            continue

        # Task row — must have start + end + be under a known phase
        if current_site and current_phase and start and end:
            task_rows.append(TimelineTask(
                project_id=project_id,
                site=current_site,
                phase=current_phase,
                task_name=name,
                start_date=start,
                end_date=end,
                progress=prog,
                source_file=src,
                synced_at=datetime.utcnow(),
            ))

    for obj in phase_rows + task_rows:
        db.add(obj)
    db.flush()
    log.info(
        f"Timeline synced: {len(phase_rows)} phases, "
        f"{len(task_rows)} tasks from {path.name}"
    )


def parse_rid_log(db: Session, path: Path, project_id: int, phase: str):
    from backend.models.base_models import Risque, Issue, Decision, ActionPlan
    src = str(path)
    df = _read_sheet(path, "Risques")
    if df is not None:
        _upsert_bulk(db, Risque, project_id, phase, [
            Risque(phase=phase, rid_id=_safe_str(r.get("ID")),
                   description=_safe_str(r.get("Description")),
                   impact=_safe_str(r.get("Impact")),
                   probabilite=_safe_str(r.get("Probabilité")),
                   responsable=_safe_str(r.get("Responsable")),
                   statut=_safe_str(r.get("Statut")),
                   criticite_go_live=_safe_str(r.get("Criticité Go-Live")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Issues")
    if df is not None:
        _upsert_bulk(db, Issue, project_id, phase, [
            Issue(phase=phase, rid_id=_safe_str(r.get("ID")),
                  description=_safe_str(r.get("Description")),
                  priorite=_safe_str(r.get("Priorité")),
                  responsable=_safe_str(r.get("Responsable")),
                  date=_safe_str(r.get("Date")), statut=_safe_str(r.get("Statut")),
                  criticite_go_live=_safe_str(r.get("Criticité Go-Live")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Décisions")
    if df is not None:
        _upsert_bulk(db, Decision, project_id, phase, [
            Decision(phase=phase, rid_id=_safe_str(r.get("ID")),
                     sujet=_safe_str(r.get("Sujet")),
                     decision_prise=_safe_str(r.get("Décision prise")),
                     decideur=_safe_str(r.get("Décideur")),
                     date=_safe_str(r.get("Date")), impact=_safe_str(r.get("Impact")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Plan d'actions")
    if df is not None:
        _upsert_bulk(db, ActionPlan, project_id, phase, [
            ActionPlan(phase=phase, rid_id=_safe_str(r.get("ID")),
                       action=_safe_str(r.get("Action")),
                       lie_a=_safe_str(r.get("Lié à (Risque/Issue)")),
                       responsable=_safe_str(r.get("Responsable")),
                       echeance=_safe_str(r.get("Échéance")),
                       statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)


def parse_paqsi(db: Session, path: Path, project_id: int):
    from backend.models.base_models import IndicateurQualite, ValidationLivrable
    src = str(path)
    df = _read_sheet(path, "Indicateurs qualité")
    if df is not None:
        _upsert_bulk(db, IndicateurQualite, project_id, "PREPARE", [
            IndicateurQualite(indicateur=_safe_str(r.get("Indicateur")),
                              cible=_safe_str(r.get("Cible")),
                              valeur_actuelle=_safe_str(r.get("Valeur actuelle")),
                              frequence=_safe_str(r.get("Fréquence")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Validation livrables")
    if df is not None:
        _upsert_bulk(db, ValidationLivrable, project_id, "PREPARE", [
            ValidationLivrable(phase="PREPARE",
                               livrable=_safe_str(r.get("Livrable")),
                               critere_validation=_safe_str(r.get("Critère validation")),
                               statut=_safe_str(r.get("Statut")),
                               valide_par=_safe_str(r.get("Validé par")))
            for _, r in df.iterrows()], src)


# ── EXPLORE ───────────────────────────────────────────────────────────────────

def parse_workshop(db: Session, path: Path, project_id: int):
    from backend.models.base_models import Workshop, WorkshopPresence
    src = str(path)
    df = _read_sheet(path, "Planning ateliers")
    if df is not None:
        _upsert_bulk(db, Workshop, project_id, "EXPLORE", [
            Workshop(ws_id=_safe_str(r.get("ID Workshop")),
                     module=_safe_str(r.get("Module")),
                     sujet=_safe_str(r.get("Sujet")),
                     date=_safe_str(r.get("Date")),
                     animateur=_safe_str(r.get("Animateur")),
                     statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Présence")
    if df is not None:
        _upsert_bulk(db, WorkshopPresence, project_id, "EXPLORE", [
            WorkshopPresence(workshop_id=_safe_str(r.get("Workshop")),
                             participant=_safe_str(r.get("Participant")),
                             societe=_safe_str(r.get("Société")),
                             present=_safe_str(r.get("Présent (O/N)")))
            for _, r in df.iterrows()], src)


def parse_fit_gap(db: Session, path: Path, project_id: int):
    from backend.models.base_models import FitGap, WRICEF
    src = str(path)
    df = _read_sheet(path, "Fit-Gap")
    if df is not None:
        _upsert_bulk(db, FitGap, project_id, "EXPLORE", [
            FitGap(fg_id=_safe_str(r.get("ID")), module=_safe_str(r.get("Module")),
                   besoin=_safe_str(r.get("Besoin")),
                   fit_gap=_safe_str(r.get("Fit/Gap")),
                   priorite=_safe_str(r.get("Priorité")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "WRICEF")
    if df is not None:
        _upsert_bulk(db, WRICEF, project_id, "EXPLORE", [
            WRICEF(wricef_id=_safe_str(r.get("ID WRICEF")),
                   type=_safe_str(r.get("Type")), module=_safe_str(r.get("Module")),
                   description=_safe_str(r.get("Description")),
                   statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)


def parse_deliverables(db: Session, path: Path, project_id: int):
    from backend.models.base_models import Deliverable
    src = str(path)
    for sheet, dtype in [("SFG", "SFG"), ("SFD", "SFD")]:
        df = _read_sheet(path, sheet)
        if df is not None:
            _upsert_bulk(db, Deliverable, project_id, "EXPLORE", [
                Deliverable(phase="EXPLORE", doc_type=dtype,
                            doc_id=_safe_str(r.get("ID")),
                            module=_safe_str(r.get("Module")),
                            version=_safe_str(r.get("Version")),
                            responsable=_safe_str(r.get("Responsable")),
                            statut=_safe_str(r.get("Statut")))
                for _, r in df.iterrows()], src + f"!{sheet}")


def parse_data_migration(db: Session, path: Path, project_id: int, phase: str):
    from backend.models.base_models import MigrationObjet, MigrationMock
    src = str(path)
    df = _read_sheet(path, "Objets de migration")
    if df is not None:
        _upsert_bulk(db, MigrationObjet, project_id, phase, [
            MigrationObjet(phase=phase, objet=_safe_str(r.get("Objet")),
                           source=_safe_str(r.get("Source")),
                           volume_estime=_safe_str(r.get("Volume estimé")),
                           priorite=_safe_str(r.get("Priorité")),
                           statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Chargements (Mock)")
    if df is not None:
        _upsert_bulk(db, MigrationMock, project_id, phase, [
            MigrationMock(num_mock=_safe_str(r.get("N° Mock")),
                          objet=_safe_str(r.get("Objet")),
                          date=_safe_str(r.get("Date")),
                          volume_charge=_safe_int(r.get("Volume chargé")),
                          taux_reussite=_safe_str(r.get("Taux réussite")))
            for _, r in df.iterrows()], src)


# ── REALIZE ───────────────────────────────────────────────────────────────────

def parse_dev_config(db: Session, path: Path, project_id: int):
    from backend.models.base_models import Parametrage, WRICEF, TransportLog
    src = str(path)
    df = _read_sheet(path, "Paramétrages")
    if df is not None:
        _upsert_bulk(db, Parametrage, project_id, "REALIZE", [
            Parametrage(module=_safe_str(r.get("Module")),
                        objet_config=_safe_str(r.get("Objet config")),
                        responsable=_safe_str(r.get("Responsable")),
                        statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Développements WRICEF")
    if df is not None:
        _upsert_bulk(db, WRICEF, project_id, "REALIZE", [
            WRICEF(wricef_id=_safe_str(r.get("ID")), type=_safe_str(r.get("Type")),
                   module=_safe_str(r.get("Module")),
                   developpeur=_safe_str(r.get("Développeur")),
                   statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src + "!WRICEF")
    df = _read_sheet(path, "Transports")
    if df is not None:
        _upsert_bulk(db, TransportLog, project_id, "REALIZE", [
            TransportLog(num_transport=_safe_str(r.get("N° Transport")),
                         objet_lie=_safe_str(r.get("Objet lié")),
                         date=_safe_str(r.get("Date")),
                         statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)


def parse_test_management(db: Session, path: Path, project_id: int, phase: str):
    from backend.models.base_models import TestCase, Anomalie
    src = str(path)
    sheet_map = {"Tests unitaires": "Unitaire", "Tests intégration": "Intégration",
                 "UAT": "UAT", "Régression": "Régression"}
    for sheet, ttype in sheet_map.items():
        df = _read_sheet(path, sheet)
        if df is None:
            continue
        _upsert_bulk(db, TestCase, project_id, phase, [
            TestCase(phase=phase, test_type=ttype,
                     test_id=_safe_str(r.get("ID")),
                     module=_safe_str(r.get("Module")),
                     modules_concernes=_safe_str(r.get("Modules concernés")),
                     scenario=_safe_str(r.get("Scénario")),
                     testeur=_safe_str(r.get("Testeur") or r.get("Testeur métier")),
                     resultat=_safe_str(r.get("Résultat")),
                     signoff=_safe_str(r.get("Signoff")))
            for _, r in df.iterrows()], src + f"!{sheet}")
    for sheet_name in ("Anomalies", "Anomalies UAT"):
        df = _read_sheet(path, sheet_name)
        if df is not None:
            _upsert_bulk(db, Anomalie, project_id, phase, [
                Anomalie(phase=phase, anomalie_id=_safe_str(r.get("ID")),
                         test_lie=_safe_str(r.get("Test lié")),
                         description=_safe_str(r.get("Description")),
                         priorite=_safe_str(r.get("Priorité")),
                         statut_correction=_safe_str(r.get("Statut correction")))
                for _, r in df.iterrows()], src + "!Anomalies")
            break


# ── DEPLOY ────────────────────────────────────────────────────────────────────

def parse_cutover(db: Session, path: Path, project_id: int):
    from backend.models.base_models import CutoverTask, GoLiveChecklist
    src = str(path)
    df = _read_sheet(path, "Plan de cutover")
    if df is not None:
        _upsert_bulk(db, CutoverTask, project_id, "DEPLOY", [
            CutoverTask(task_id=_safe_str(r.get("ID")),
                        etape=_safe_str(r.get("Étape")),
                        sequence=_safe_int(r.get("Séquence")),
                        responsable=_safe_str(r.get("Responsable")),
                        date_heure=_safe_str(r.get("Date/heure")),
                        duree=_safe_str(r.get("Durée")),
                        statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Checklist Go-Live")
    if df is not None:
        _upsert_bulk(db, GoLiveChecklist, project_id, "DEPLOY", [
            GoLiveChecklist(item=_safe_str(r.get("Item")),
                            responsable=_safe_str(r.get("Responsable")),
                            statut=_safe_str(r.get("Statut")),
                            heure_validation=_safe_str(r.get("Heure validation")))
            for _, r in df.iterrows()], src)


def parse_data_migration_deploy(db: Session, path: Path, project_id: int):
    from backend.models.base_models import MigrationObjet
    src = str(path)
    df = _read_sheet(path, "Migration finale")
    if df is not None:
        _upsert_bulk(db, MigrationObjet, project_id, "DEPLOY", [
            MigrationObjet(phase="DEPLOY", objet=_safe_str(r.get("Objet")),
                           volume_charge=_safe_int(r.get("Volume migré")),
                           statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)


# ── RUN ───────────────────────────────────────────────────────────────────────

def parse_hypercare(db: Session, path: Path, project_id: int):
    from backend.models.base_models import SupportTicket
    src = str(path)
    df = _read_sheet(path, "Tickets-Incidents")
    if df is not None:
        _upsert_bulk(db, SupportTicket, project_id, "RUN", [
            SupportTicket(ticket_id=_safe_str(r.get("ID")),
                          module=_safe_str(r.get("Module")),
                          priorite=_safe_str(r.get("Priorité")),
                          sla=_safe_str(r.get("SLA")),
                          date_ouverture=_safe_str(r.get("Date ouverture/résolution")),
                          statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)
    df = _read_sheet(path, "Suivi SLA")
    if df is not None:
        for _, r in df.iterrows():
            tid = _safe_str(r.get("Ticket lié"))
            if tid:
                db.query(SupportTicket).filter(
                    SupportTicket.ticket_id == tid,
                    SupportTicket.project_id == project_id,
                ).update({"sla_respecte": _safe_str(r.get("Respecté (O/N)"))})
        db.flush()


def parse_continuous_improvement(db: Session, path: Path, project_id: int):
    from backend.models.base_models import ContinuousImprovement
    src = str(path)
    df = _read_sheet(path, "Backlog évolutions")
    if df is not None:
        _upsert_bulk(db, ContinuousImprovement, project_id, "RUN", [
            ContinuousImprovement(evo_id=_safe_str(r.get("ID")),
                                  demandeur=_safe_str(r.get("Demandeur")),
                                  description=_safe_str(r.get("Description")),
                                  module=_safe_str(r.get("Module")),
                                  priorite=_safe_str(r.get("Priorité")),
                                  statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows()], src)


def parse_kpi_ops(db: Session, path: Path, project_id: int):
    from backend.models.base_models import AdoptionUtilisateur
    src = str(path)
    df = _read_sheet(path, "Adoption utilisateurs")
    if df is not None:
        _upsert_bulk(db, AdoptionUtilisateur, project_id, "RUN", [
            AdoptionUtilisateur(module=_safe_str(r.get("Module")),
                                nb_utilisateurs_actifs=_safe_int(r.get("Nb utilisateurs actifs")),
                                taux_adoption=_safe_str(r.get("Taux adoption")))
            for _, r in df.iterrows()], src)


def parse_knowledge_base(db: Session, path: Path, project_id: int):
    from backend.models.base_models import LessonLearned
    src = str(path)
    rows = []
    df = _read_sheet(path, "Bonnes pratiques")
    if df is not None:
        rows += [LessonLearned(ll_type="BonnePratique",
                               theme=_safe_str(r.get("Thème")),
                               description=_safe_str(r.get("Description")),
                               contexte=_safe_str(r.get("Contexte")),
                               auteur=_safe_str(r.get("Auteur")))
                 for _, r in df.iterrows()]
    df = _read_sheet(path, "Retours d'expérience")
    if df is not None:
        rows += [LessonLearned(ll_type="REX",
                               probleme=_safe_str(r.get("Problème rencontré")),
                               solution=_safe_str(r.get("Solution appliquée")),
                               recommandation=_safe_str(r.get("Recommandation")))
                 for _, r in df.iterrows()]
    if rows:
        _upsert_bulk(db, LessonLearned, project_id, "RUN", rows, src)


# ── MASTER FILE ROUTER ────────────────────────────────────────────────────────

FILE_ROUTER = {
    "01_Project_Management_Plan":        lambda db, p, pid: parse_pmp(db, p, pid),
    "02_Master_Project_Plan":            lambda db, p, pid: parse_master_plan(db, p, pid),
    "03_RID_Log":                        lambda db, p, pid: parse_rid_log(db, p, pid, "PREPARE"),
    "04_PAQSI":                          lambda db, p, pid: parse_paqsi(db, p, pid),
    "01_Workshop_Management_Workbook":   lambda db, p, pid: parse_workshop(db, p, pid),
    "02_Fit_Gap_Register":               lambda db, p, pid: parse_fit_gap(db, p, pid),
    "03_Deliverable_Register":           lambda db, p, pid: parse_deliverables(db, p, pid),
    "04_Data_Migration_Workbook_Explore": lambda db, p, pid: parse_data_migration(db, p, pid, "EXPLORE"),
    "01_Development_Configuration_Tracker": lambda db, p, pid: parse_dev_config(db, p, pid),
    "02_Test_Management_Workbook_Realize": lambda db, p, pid: parse_test_management(db, p, pid, "REALIZE"),
    "03_Data_Migration_Workbook_Realize": lambda db, p, pid: parse_data_migration(db, p, pid, "REALIZE"),
    "05_RID_Log_Realize":                lambda db, p, pid: parse_rid_log(db, p, pid, "REALIZE"),
    "01_Deployment_Cutover_Workbook":    lambda db, p, pid: parse_cutover(db, p, pid),
    "02_Test_Management_Workbook_Deploy": lambda db, p, pid: parse_test_management(db, p, pid, "DEPLOY"),
    "03_Data_Migration_Workbook_Deploy": lambda db, p, pid: parse_data_migration_deploy(db, p, pid),
    "05_RID_Log_Deploy":                 lambda db, p, pid: parse_rid_log(db, p, pid, "DEPLOY"),
    "01_Hypercare_Support_Tracker":      lambda db, p, pid: parse_hypercare(db, p, pid),
    "02_Continuous_Improvement_Register": lambda db, p, pid: parse_continuous_improvement(db, p, pid),
    "03_KPI_Operations_Dashboard":       lambda db, p, pid: parse_kpi_ops(db, p, pid),
    "04_Knowledge_Base_Lessons_Learned": lambda db, p, pid: parse_knowledge_base(db, p, pid),
}


def sync_file(db: Session, path: Path, project_id: int) -> bool:
    stem = path.stem
    for key, fn in FILE_ROUTER.items():
        if stem.startswith(key) or key in stem:
            try:
                fn(db, path, project_id)
                db.commit()
                log.info(f"Synced: {path.name}")
                return True
            except Exception as e:
                db.rollback()
                log.error(f"Error syncing {path.name}: {e}", exc_info=True)
                return False
    log.debug(f"No parser for: {path.name}")
    return False


def sync_all_phases(db: Session, project_id: int) -> int:
    count = 0
    for phase, directory in PHASE_DIRS.items():
        if not directory.exists():
            log.warning(f"Phase dir missing: {directory}")
            continue
        for xlsx in sorted(directory.glob("*.xlsx")):
            if xlsx.stem.startswith("~$"):
                continue
            if sync_file(db, xlsx, project_id):
                count += 1
    log.info(f"Full sync: {count} files processed")
    return count
