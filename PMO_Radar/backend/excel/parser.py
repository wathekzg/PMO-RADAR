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


def _safe_date_str(val) -> Optional[str]:
    """
    Normalise n'importe quelle représentation Excel d'une date vers 'JJ/MM/AAAA' :
    - cellule Excel formatée en texte "01/08/2026"           -> "01/08/2026"
    - cellule Excel réellement typée date, lue par pandas
      (dtype=str) sous la forme "2026-08-01 00:00:00"        -> "01/08/2026"
    Sans cette normalisation, les deux formats coexistent en base et cassent
    la comparaison de dates (ex: détection de retard dans le calcul des KPIs).
    """
    s = _safe_str(val)
    if not s:
        return None
    ts = pd.to_datetime(s, dayfirst=True, errors="coerce")
    if pd.isna(ts):
        return s  # valeur non reconnaissable comme date : on la garde telle quelle
    return ts.strftime("%d/%m/%Y")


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


def parse_project_plan(db: Session, path: Path, project_id: int):
    """
    Parse l'onglet "Project Plan" : planning détaillé multi-entités avec
    hiérarchie Phase -> sous-tâches (RACI + Start/End date + Progress).
    Stocke TOUTES les entités trouvées (tag `entity`) — c'est à l'utilisateur
    de choisir, côté dashboard, quelle entité afficher (menu déroulant),
    plutôt que de deviner automatiquement.
    """
    import openpyxl
    from backend.models.base_models import ProjectPlanItem

    src = str(path)
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
    except Exception as e:
        log.warning(f"Cannot open {path.name} for Project Plan parsing: {e}")
        return
    if "Project Plan" not in wb.sheetnames:
        return
    ws = wb["Project Plan"]

    # Localise la ligne d'en-tête (contient "Start date") pour démarrer la lecture juste après
    header_row = None
    for row in ws.iter_rows(min_row=1, max_row=min(10, ws.max_row)):
        for cell in row:
            if isinstance(cell.value, str) and "start date" in cell.value.lower():
                header_row = cell.row
                break
        if header_row:
            break
    if header_row is None:
        log.warning(f"'Project Plan' sheet in {path.name}: en-tête introuvable (colonne 'Start date').")
        return

    # ── 1. Découpe brute en blocs "entité -> phases -> tâches" ─────────────
    blocks: dict[str, list[dict]] = {}
    current_entity = None
    current_phase = None
    ordre = 0

    for row in ws.iter_rows(min_row=header_row + 1, max_row=ws.max_row, max_col=6, values_only=True):
        a, b, c, d, e, f = row
        if a is None:
            continue
        a = str(a).strip()
        has_dates = d is not None and e is not None
        has_raci = b is not None or c is not None

        if not has_dates and not has_raci:
            # ligne "entité" (ex: "COFICAB INDIA")
            current_entity = a
            current_phase = None
            blocks.setdefault(current_entity, [])
            continue

        if current_entity is None:
            continue  # ligne orpheline avant toute entité déclarée : on ignore

        ordre += 1
        progression = None
        if f is not None:
            try:
                progression = round(float(f) * 100, 1)
            except (ValueError, TypeError):
                progression = None

        if has_dates and not has_raci:
            # ligne "phase" de synthèse
            current_phase = a
            blocks[current_entity].append({
                "phase": current_phase, "task": None, "ordre": ordre,
                "date_debut": d, "date_fin": e, "progression": None,
            })
        else:
            # ligne "tâche" détaillée, rattachée à la dernière phase vue
            blocks[current_entity].append({
                "phase": current_phase or "Non classé", "task": a, "ordre": ordre,
                "date_debut": d, "date_fin": e, "progression": progression,
            })

    if not blocks:
        return

    # ── 2. Calcule la progression des lignes "phase" = moyenne de ses sous-tâches ──
    def _fmt_date(v):
        if v is None:
            return None
        try:
            return v.strftime("%d/%m/%Y")
        except AttributeError:
            return str(v)

    items = []
    for entity, rows in blocks.items():
        by_phase_tasks: dict[str, list[float]] = {}
        for r in rows:
            if r["task"] is not None and r["progression"] is not None:
                by_phase_tasks.setdefault(r["phase"], []).append(r["progression"])

        for r in rows:
            progression = r["progression"]
            if r["task"] is None:
                task_scores = by_phase_tasks.get(r["phase"])
                if task_scores:
                    progression = round(sum(task_scores) / len(task_scores), 1)
            items.append(ProjectPlanItem(
                entity=entity, phase=r["phase"], task=r["task"], ordre=r["ordre"],
                date_debut=_fmt_date(r["date_debut"]), date_fin=_fmt_date(r["date_fin"]),
                progression=progression,
            ))

    _upsert_bulk(db, ProjectPlanItem, project_id, "PREPARE", items, src)


def parse_master_plan(db: Session, path: Path, project_id: int):
    from backend.models.base_models import MacroPlanning, PlanDeCharge
    src = str(path)
    df = _read_sheet(path, "Macro-planning")
    if df is not None:
        _upsert_bulk(db, MacroPlanning, project_id, "PREPARE", [
            MacroPlanning(ordre=_safe_int(r.get("Ordre")),
                          tache_jalon=_safe_str(r.get("Tâche/Jalon")),
                          phase=_safe_str(r.get("Phase")),
                          niveau=_safe_int(r.get("Niveau")),
                          date_debut=_safe_date_str(r.get("Date début")),
                          date_fin=_safe_date_str(r.get("Date fin")),
                          progression=_safe_float(r.get("Progression (%)")),
                          statut=_safe_str(r.get("Statut")))
            for _, r in df.iterrows() if _safe_str(r.get("Tâche/Jalon"))], src)
    df = _read_sheet(path, "Plan de charge")
    if df is not None:
        _upsert_bulk(db, PlanDeCharge, project_id, "PREPARE", [
            PlanDeCharge(ressource=_safe_str(r.get("Ressource")),
                         module=_safe_str(r.get("Module")),
                         charge_planifiee_jh=_safe_float(r.get("Charge planifiée (j/h)")),
                         charge_reelle_jh=_safe_float(r.get("Charge réelle (j/h)")))
            for _, r in df.iterrows()], src)
    # Planning détaillé hiérarchique (onglet "Project Plan", si présent dans le même classeur)
    parse_project_plan(db, path, project_id)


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


def _cleanup_orphaned_rows(db: Session, project_id: int, synced_sources: set) -> int:
    """
    Purge automatiquement, pour ce projet, toute ligne dont le source_file ne
    correspond à aucun fichier Excel réellement synchronisé lors de ce run
    (fichier renommé/supprimé, ou données orphelines insérées hors du flux
    normal de sync, ex: données de démo/seed avec un source_file différent
    ou NULL). Remplace le besoin de nettoyer la base manuellement.

    N'est appelé qu'après un sync COMPLET (sync_all_phases) — jamais après un
    sync d'un seul fichier (watcher), sinon on supprimerait à tort les données
    de tous les autres fichiers non touchés par ce run partiel.
    """
    from backend.models.base_models import Base
    total = 0
    for mapper in Base.registry.mappers:
        model = mapper.class_
        cols = {c.name for c in mapper.columns}
        if "project_id" not in cols or "source_file" not in cols:
            continue
        q = db.query(model).filter(model.project_id == project_id)
        if synced_sources:
            q = q.filter(
                ~model.source_file.in_(synced_sources) | model.source_file.is_(None)
            )
        else:
            # aucun fichier synchronisé ce run (dossiers vides) : on ne touche
            # qu'aux lignes déjà orphelines (source_file NULL), jamais à tout.
            q = q.filter(model.source_file.is_(None))
        n = q.delete(synchronize_session=False)
        total += n
    if total:
        db.commit()
        log.info(f"Cleanup: {total} lignes orphelines supprimées (fichiers absents/renommés/désynchronisés)")
    return total


def sync_all_phases(db: Session, project_id: int) -> int:
    count = 0
    synced_sources: set = set()
    for phase, directory in PHASE_DIRS.items():
        if not directory.exists():
            log.warning(f"Phase dir missing: {directory}")
            continue
        for xlsx in sorted(directory.glob("*.xlsx")):
            if xlsx.stem.startswith("~$"):
                continue
            if sync_file(db, xlsx, project_id):
                count += 1
                synced_sources.add(str(xlsx))
    _cleanup_orphaned_rows(db, project_id, synced_sources)
    log.info(f"Full sync: {count} files processed")
    return count