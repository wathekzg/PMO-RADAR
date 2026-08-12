"""
Deadline Alert Engine
Génère des alertes de rappel (J-1, Jour J, Retard) pour :
  - Jalons du Macro-planning            (Statut ≠ Terminé, Date fin)
  - Plan d'actions RID toutes phases    (Statut non clos, Échéance)
  - Actions ateliers Explore            (Statut non clos, Échéance)
  - Suivi actions critiques Deploy      (Statut non clos, Échéance)
  - Étapes du Plan de cutover           (Date/heure)
  - Suivi livraison CI                  (Date cible, sans Date livrée)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from config.settings import PHASE_DIRS
from backend.models.base_models import Alert

log = logging.getLogger(__name__)

# ── Statuts qui indiquent qu'une tâche est terminée (pas de rappel) ───────────
CLOSED_STATUTS = {
    "terminé", "terminée", "clos", "close", "résolu", "résolue",
    "fermé", "fermée", "validé", "validée", "livré", "livrée",
    "done", "ok", "signé", "signée",
}

# ── Formats de date acceptés dans les fichiers Excel ─────────────────────────
DATE_FORMATS = [
    "%d/%m/%Y",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y %H:%M:%S",
]


def _parse_date(raw: Optional[str]) -> Optional[date]:
    """Parse une chaîne de date Excel en objet date Python. Retourne None si invalide."""
    if not raw or str(raw).strip() in ("", "None", "nan", "NaT"):
        return None
    raw = str(raw).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw[:len(fmt)], fmt).date()
        except ValueError:
            continue
    # Dernier recours : pandas
    try:
        return pd.to_datetime(raw, dayfirst=True).date()
    except Exception:
        return None


def _is_closed(statut: Optional[str]) -> bool:
    if not statut:
        return False
    return str(statut).strip().lower() in CLOSED_STATUTS


def _days_delta(d: date) -> int:
    """Nombre de jours entre aujourd'hui et la date cible (négatif = retard)."""
    return (d - date.today()).days


def _existing_deadline_key(db: Session, project_id: int, source_sheet: str,
                            message_prefix: str) -> bool:
    """Vérifie s'il existe déjà une alerte deadline active (non résolue) pour
    cette combinaison source_sheet + début de message afin d'éviter les doublons."""
    return db.query(Alert).filter(
        Alert.project_id == project_id,
        Alert.alert_type == "deadline",
        Alert.source_sheet == source_sheet,
        Alert.message.startswith(message_prefix),
        Alert.resolved_at == None,  # noqa: E711
    ).first() is not None


def _make_alert(project_id: int, phase: str, severity: str,
                message: str, corrective_action: str,
                deadline_date: str, responsible: Optional[str],
                source_sheet: str) -> Alert:
    return Alert(
        project_id=project_id,
        phase=phase,
        kpi_id=None,
        kpi_name=None,
        alert_type="deadline",
        severity=severity,
        message=message,
        corrective_action=corrective_action,
        deadline_date=deadline_date,
        responsible=responsible,
        source_sheet=source_sheet,
        is_read=False,
        created_at=datetime.utcnow(),
        resolved_at=None,
    )


# ── Résolution automatique des alertes deadline obsolètes ────────────────────

def _resolve_obsolete_deadline_alerts(db: Session, project_id: int):
    """
    Clôture les alertes deadline dont la date est maintenant dans le passé
    de plus de 2 jours (considérées comme traitées ou expirées).
    """
    from sqlalchemy import and_
    active = db.query(Alert).filter(
        Alert.project_id == project_id,
        Alert.alert_type == "deadline",
        Alert.resolved_at == None,  # noqa: E711
    ).all()
    resolved_count = 0
    for a in active:
        if a.deadline_date:
            d = _parse_date(a.deadline_date)
            if d and _days_delta(d) < -2:
                a.resolved_at = datetime.utcnow()
                resolved_count += 1
    if resolved_count:
        db.flush()
        log.info(f"Deadline alerts resolved (expired): {resolved_count}")


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE A — Macro-planning : jalons et tâches
# ══════════════════════════════════════════════════════════════════════════════

def _check_macro_planning(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    path = PHASE_DIRS["PREPARE"] / "02_Master_Project_Plan.xlsx"
    if not path.exists():
        log.warning("Macro-planning file not found — skipping deadline check")
        return alerts

    df = _read_sheet_safe(path, "Macro-planning")
    if df is None:
        return alerts

    for _, row in df.iterrows():
        label   = _safe_str(row.get("Tâche/Jalon"))
        statut  = _safe_str(row.get("Statut"))
        raw_end = _safe_str(row.get("Date fin"))

        if not label or not raw_end:
            continue
        if _is_closed(statut):
            continue

        d = _parse_date(raw_end)
        if not d:
            continue

        delta = _days_delta(d)
        source = f"Macro-planning / {path.name}"
        prefix = f"[JALON] {label}"

        if delta == 1:
            alerts.append(_make_alert(
                project_id=project_id,
                phase="PREPARE",
                severity="Orange",
                message=f"[JALON J-1] {label} — prévu demain {raw_end}",
                corrective_action=(
                    f"Vérifier l'avancement de « {label} » et s'assurer "
                    "que toutes les parties prenantes sont prêtes pour la date de fin."
                ),
                deadline_date=raw_end,
                responsible=None,
                source_sheet=source,
            ))
        elif delta == 0:
            alerts.append(_make_alert(
                project_id=project_id,
                phase="PREPARE",
                severity="Rouge",
                message=f"[JALON AUJOURD'HUI] {label} — dû aujourd'hui {raw_end}",
                corrective_action=(
                    f"Le jalon « {label} » est dû aujourd'hui. "
                    "Valider immédiatement le statut avec le chef de projet."
                ),
                deadline_date=raw_end,
                responsible=None,
                source_sheet=source,
            ))
        elif delta < 0:
            alerts.append(_make_alert(
                project_id=project_id,
                phase="PREPARE",
                severity="Rouge",
                message=(
                    f"[JALON EN RETARD] {label} — "
                    f"échéance dépassée de {-delta} jour(s) (prévu le {raw_end})"
                ),
                corrective_action=(
                    f"Le jalon « {label} » est en retard de {-delta} jour(s). "
                    "Escalader au COPIL et mettre à jour le planning."
                ),
                deadline_date=raw_end,
                responsible=None,
                source_sheet=source,
            ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE B — Plan d'actions (RID Log : Prepare / Realize / Deploy)
# ══════════════════════════════════════════════════════════════════════════════

def _check_action_plans(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    rid_files = [
        ("PREPARE", PHASE_DIRS["PREPARE"] / "03_RID_Log.xlsx"),
        ("REALIZE", PHASE_DIRS["REALIZE"] / "05_RID_Log_Realize.xlsx"),
        ("DEPLOY",  PHASE_DIRS["DEPLOY"]  / "05_RID_Log_Deploy.xlsx"),
    ]
    for phase, path in rid_files:
        if not path.exists():
            continue
        df = _read_sheet_safe(path, "Plan d'actions")
        if df is None:
            continue

        for _, row in df.iterrows():
            action      = _safe_str(row.get("Action"))
            echeance    = _safe_str(row.get("Échéance"))
            statut      = _safe_str(row.get("Statut"))
            responsable = _safe_str(row.get("Responsable"))

            if not action or not echeance:
                continue
            if _is_closed(statut):
                continue

            d = _parse_date(echeance)
            if not d:
                continue

            delta  = _days_delta(d)
            source = f"Plan d'actions / {path.name}"
            short  = action[:60] + ("…" if len(action) > 60 else "")

            if delta == 1:
                alerts.append(_make_alert(
                    project_id=project_id,
                    phase=phase,
                    severity="Orange",
                    message=f"[ACTION J-1] {short} — échéance demain {echeance}",
                    corrective_action=(
                        f"L'action « {action} » est due demain. "
                        f"Contacter {responsable or 'le responsable'} pour confirmer l'avancement."
                    ),
                    deadline_date=echeance,
                    responsible=responsable,
                    source_sheet=source,
                ))
            elif delta == 0:
                alerts.append(_make_alert(
                    project_id=project_id,
                    phase=phase,
                    severity="Rouge",
                    message=f"[ACTION AUJOURD'HUI] {short} — due aujourd'hui {echeance}",
                    corrective_action=(
                        f"L'action « {action} » est due aujourd'hui. "
                        f"Vérifier avec {responsable or 'le responsable'} et clôturer ou escalader."
                    ),
                    deadline_date=echeance,
                    responsible=responsable,
                    source_sheet=source,
                ))
            elif delta < 0:
                alerts.append(_make_alert(
                    project_id=project_id,
                    phase=phase,
                    severity="Rouge",
                    message=(
                        f"[ACTION EN RETARD] {short} — "
                        f"retard de {-delta} jour(s) (prévu le {echeance})"
                    ),
                    corrective_action=(
                        f"L'action « {action} » est en retard de {-delta} jour(s). "
                        f"Relancer {responsable or 'le responsable'} immédiatement et "
                        "mettre à jour le statut dans le RID Log."
                    ),
                    deadline_date=echeance,
                    responsible=responsable,
                    source_sheet=source,
                ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE C — Actions ateliers (Workshop Management Explore)
# ══════════════════════════════════════════════════════════════════════════════

def _check_workshop_actions(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    path = PHASE_DIRS["EXPLORE"] / "01_Workshop_Management_Workbook.xlsx"
    if not path.exists():
        return alerts

    df = _read_sheet_safe(path, "Actions")
    if df is None:
        return alerts

    for _, row in df.iterrows():
        action      = _safe_str(row.get("Action"))
        echeance    = _safe_str(row.get("Échéance"))
        statut      = _safe_str(row.get("Statut"))
        responsable = _safe_str(row.get("Responsable"))

        if not action or not echeance:
            continue
        if _is_closed(statut):
            continue

        d = _parse_date(echeance)
        if not d:
            continue

        delta  = _days_delta(d)
        source = f"Actions ateliers / {path.name}"
        short  = action[:60] + ("…" if len(action) > 60 else "")

        if delta == 1:
            alerts.append(_make_alert(
                project_id=project_id, phase="EXPLORE", severity="Orange",
                message=f"[ATELIER J-1] {short} — échéance demain {echeance}",
                corrective_action=(
                    f"Action atelier due demain : « {action} ». "
                    f"Relancer {responsable or 'le responsable'} pour finalisation."
                ),
                deadline_date=echeance, responsible=responsable, source_sheet=source,
            ))
        elif delta == 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="EXPLORE", severity="Rouge",
                message=f"[ATELIER AUJOURD'HUI] {short} — due aujourd'hui {echeance}",
                corrective_action=(
                    f"Action atelier due aujourd'hui : « {action} ». "
                    f"Vérifier avec {responsable or 'le responsable'} et clôturer."
                ),
                deadline_date=echeance, responsible=responsable, source_sheet=source,
            ))
        elif delta < 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="EXPLORE", severity="Rouge",
                message=f"[ATELIER EN RETARD] {short} — retard de {-delta} jour(s) (prévu le {echeance})",
                corrective_action=(
                    f"Action atelier en retard de {-delta} jour(s) : « {action} ». "
                    f"Relancer {responsable or 'le responsable'} et documenter dans le workbook."
                ),
                deadline_date=echeance, responsible=responsable, source_sheet=source,
            ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE D — Suivi actions critiques Deploy
# ══════════════════════════════════════════════════════════════════════════════

def _check_critical_actions_deploy(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    path = PHASE_DIRS["DEPLOY"] / "04_Project_Dashboard_Deploy.xlsx"
    if not path.exists():
        return alerts

    df = _read_sheet_safe(path, "Suivi actions critiques")
    if df is None:
        return alerts

    for _, row in df.iterrows():
        action   = _safe_str(row.get("Action"))
        echeance = _safe_str(row.get("Échéance"))
        statut   = _safe_str(row.get("Statut"))

        if not action or not echeance:
            continue
        if _is_closed(statut):
            continue

        d = _parse_date(echeance)
        if not d:
            continue

        delta  = _days_delta(d)
        source = f"Suivi actions critiques / {path.name}"
        short  = action[:60] + ("…" if len(action) > 60 else "")

        if delta == 1:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Orange",
                message=f"[CRITIQUE J-1] {short} — échéance demain {echeance}",
                corrective_action=(
                    f"Action critique Go-Live due demain : « {action} ». "
                    "Confirmer l'avancement avec le chef de projet immédiatement."
                ),
                deadline_date=echeance, responsible=None, source_sheet=source,
            ))
        elif delta == 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Rouge",
                message=f"[CRITIQUE AUJOURD'HUI] {short} — due aujourd'hui {echeance}",
                corrective_action=(
                    f"Action critique Go-Live due aujourd'hui : « {action} ». "
                    "Escalader au COPIL si non résolue avant 12h00."
                ),
                deadline_date=echeance, responsible=None, source_sheet=source,
            ))
        elif delta < 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Rouge",
                message=f"[CRITIQUE EN RETARD] {short} — retard de {-delta} jour(s) (prévu le {echeance})",
                corrective_action=(
                    f"Action critique Go-Live en retard de {-delta} jour(s) : « {action} ». "
                    "Escalader immédiatement. Go-Live potentiellement à risque."
                ),
                deadline_date=echeance, responsible=None, source_sheet=source,
            ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE E — Plan de cutover (granularité heure)
# ══════════════════════════════════════════════════════════════════════════════

def _check_cutover(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    path = PHASE_DIRS["DEPLOY"] / "01_Deployment_Cutover_Workbook.xlsx"
    if not path.exists():
        return alerts

    df = _read_sheet_safe(path, "Plan de cutover")
    if df is None:
        return alerts

    now   = datetime.utcnow()
    today = now.date()

    for _, row in df.iterrows():
        etape       = _safe_str(row.get("Étape"))
        date_heure  = _safe_str(row.get("Date/heure"))
        statut      = _safe_str(row.get("Statut"))
        responsable = _safe_str(row.get("Responsable"))

        if not etape or not date_heure:
            continue
        if _is_closed(statut):
            continue

        d = _parse_date(date_heure)
        if not d:
            continue

        delta = _days_delta(d)
        source = f"Plan de cutover / {path.name}"
        short = etape[:60] + ("…" if len(etape) > 60 else "")

        if delta == 1:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Orange",
                message=f"[CUTOVER J-1] {short} — prévu le {date_heure}",
                corrective_action=(
                    f"Étape cutover demain : « {etape} » prévue le {date_heure}. "
                    "Vérifier que toutes les ressources et prérequis sont confirmés."
                ),
                deadline_date=date_heure, responsible=responsable, source_sheet=source,
            ))
        elif delta == 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Rouge",
                message=f"[CUTOVER AUJOURD'HUI] {short} — prévu à {date_heure}",
                corrective_action=(
                    f"Étape cutover aujourd'hui : « {etape} » prévue à {date_heure}. "
                    "Suivre l'exécution en temps réel et mettre à jour le statut."
                ),
                deadline_date=date_heure, responsible=responsable, source_sheet=source,
            ))
        elif delta < 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="DEPLOY", severity="Rouge",
                message=f"[CUTOVER EN RETARD] {short} — retard de {-delta} jour(s) (prévu le {date_heure})",
                corrective_action=(
                    f"Étape cutover non terminée : « {etape} » prévue le {date_heure}. "
                    "Activer immédiatement le plan de rollback si nécessaire."
                ),
                deadline_date=date_heure, responsible=responsable, source_sheet=source,
            ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# SOURCE F — Suivi livraison CI (Continuous Improvement)
# ══════════════════════════════════════════════════════════════════════════════

def _check_ci_delivery(project_id: int) -> List[Alert]:
    alerts: List[Alert] = []
    path = PHASE_DIRS["RUN"] / "02_Continuous_Improvement_Register.xlsx"
    if not path.exists():
        return alerts

    df = _read_sheet_safe(path, "Suivi livraison")
    if df is None:
        return alerts

    for _, row in df.iterrows():
        description = _safe_str(row.get("Description") or row.get("Évolution"))
        date_cible  = _safe_str(row.get("Date cible"))
        date_livree = _safe_str(row.get("Date livrée"))

        # Ne rappeler que si pas encore livré
        if date_livree and date_livree not in ("", "None", "nan"):
            continue
        if not date_cible:
            continue

        d = _parse_date(date_cible)
        if not d:
            continue

        delta  = _days_delta(d)
        source = f"Suivi livraison / {path.name}"
        label  = description[:60] + ("…" if description and len(description) > 60 else "") if description else "Évolution"

        if delta == 1:
            alerts.append(_make_alert(
                project_id=project_id, phase="RUN", severity="Orange",
                message=f"[CI J-1] {label} — livraison cible demain {date_cible}",
                corrective_action=(
                    f"Évolution continue « {description or label} » à livrer demain. "
                    "Vérifier l'avancement et préparer la mise en production."
                ),
                deadline_date=date_cible, responsible=None, source_sheet=source,
            ))
        elif delta == 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="RUN", severity="Rouge",
                message=f"[CI AUJOURD'HUI] {label} — livraison cible aujourd'hui {date_cible}",
                corrective_action=(
                    f"Évolution continue « {description or label} » due aujourd'hui. "
                    "Finaliser et renseigner la Date livrée dans le registre CI."
                ),
                deadline_date=date_cible, responsible=None, source_sheet=source,
            ))
        elif delta < 0:
            alerts.append(_make_alert(
                project_id=project_id, phase="RUN", severity="Rouge",
                message=f"[CI EN RETARD] {label} — retard de {-delta} jour(s) (cible : {date_cible})",
                corrective_action=(
                    f"Évolution continue « {description or label} » en retard de {-delta} jour(s). "
                    "Revoir la priorité dans le backlog et communiquer au demandeur."
                ),
                deadline_date=date_cible, responsible=None, source_sheet=source,
            ))
    return alerts


# ══════════════════════════════════════════════════════════════════════════════
# POINT D'ENTRÉE PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════

def process_deadline_alerts(db: Session, project_id: int) -> List[Alert]:
    """
    Génère toutes les alertes de rappel deadline pour le projet.
    Déduplique par rapport aux alertes actives existantes.
    Résout automatiquement les alertes obsolètes (> 2 jours de retard).
    Appelé au démarrage et via le scheduler quotidien à 8h00.
    """
    # 1. Clôturer les alertes deadline expirées
    _resolve_obsolete_deadline_alerts(db, project_id)

    # 2. Collecter toutes les nouvelles alertes depuis les sources Excel
    candidates: List[Alert] = []
    candidates += _check_macro_planning(project_id)
    candidates += _check_action_plans(project_id)
    candidates += _check_workshop_actions(project_id)
    candidates += _check_critical_actions_deploy(project_id)
    candidates += _check_cutover(project_id)
    candidates += _check_ci_delivery(project_id)

    # 3. Dédupliquer : ne pas recréer une alerte active qui a le même message
    existing_messages = {
        a.message for a in db.query(Alert).filter(
            Alert.project_id == project_id,
            Alert.alert_type == "deadline",
            Alert.resolved_at == None,  # noqa: E711
        ).all()
    }

    new_alerts: List[Alert] = []
    for a in candidates:
        if a.message not in existing_messages:
            db.add(a)
            new_alerts.append(a)
            existing_messages.add(a.message)  # éviter les doublons dans le même run

    db.flush()
    db.commit()
    log.info(
        f"Deadline alert engine: {len(new_alerts)} new deadline alerts "
        f"(from {len(candidates)} candidates) for project {project_id}"
    )
    return new_alerts


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe_str(val) -> Optional[str]:
    if val is None:
        return None
    s = str(val).strip()
    return None if s in ("nan", "None", "NaT", "") else s


def _read_sheet_safe(path: Path, sheet_name: str):
    try:
        df = pd.read_excel(path, sheet_name=sheet_name, header=0, dtype=str)
        return df.dropna(how="all")
    except Exception as e:
        log.warning(f"Cannot read {path.name}!{sheet_name}: {e}")
        return None
