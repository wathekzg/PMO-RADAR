"""
Alert Engine — fires alerts when KPIs cross RAG thresholds.
Each KPI maps to a corrective action suggestion.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import logging
from datetime import datetime
from typing import List
from sqlalchemy.orm import Session
from backend.models.base_models import Alert, KPISnapshot

log = logging.getLogger(__name__)

CORRECTIVE_ACTIONS = {
    "planning_adherence":     "Revoir le planning avec le chef de projet et identifier les tâches bloquées.",
    "milestone_adherence":    "Organiser un COPROJ d'urgence pour analyser les retards de jalons.",
    "issue_closure_rate":     "Augmenter la fréquence des points RAID et assigner des responsables uniques.",
    "risk_exposure":          "Activer les plans d'atténuation des risques prioritaires.",
    "open_critical_risks":    "Escalader les risques critiques au COPIL immédiatement.",
    "workshop_progress":      "Replanifier les ateliers manquants et confirmer la disponibilité des Key Users.",
    "fit_standard_pct":       "Analyser les Gaps et évaluer le coût/délai des développements spécifiques.",
    "open_gaps":              "Organiser des sessions de décision Fit/Gap avec le client.",
    "wricef_progress":        "Revoir la charge de développement ABAP et envisager des ressources supplémentaires.",
    "config_progress":        "Identifier les dépendances bloquantes entre objets de configuration.",
    "test_pass_rate":         "Prioriser les corrections des scénarios KO et organiser des sessions de re-test.",
    "defect_density":         "Renforcer les revues de code et la phase de test unitaire.",
    "migration_success_rate": "Analyser les erreurs de migration et organiser un atelier de nettoyage données.",
    "uat_signoff_rate":       "Relancer les Key Users pour les signoffs en attente. Vérifier les blocages.",
    "cutover_readiness":      "Vérifier la liste des prérequis Go-Live et escalader les points bloquants.",
    "golive_readiness":       "Compléter la checklist Go-Live et confirmer les ressources hypercare.",
    "sla_compliance":         "Analyser les tickets hors-SLA et renforcer l'équipe support si nécessaire.",
    "user_adoption":          "Organiser des sessions de formation complémentaires et du support utilisateur.",
    "ci_delivery_rate":       "Prioriser le backlog d'évolutions et allouer des ressources dédiées.",
    "resource_utilization":   "Vérifier la disponibilité des ressources et les congés planifiés.",
    "action_closure_rate":    "Organiser un suivi hebdomadaire des actions ouvertes avec les responsables.",
    "programme_health_index": "Tenir une réunion COPIL de crise pour analyser les KPIs sous les seuils.",
}


def process_alerts(db: Session, snapshots: List[KPISnapshot],
                   project_id: int) -> List[Alert]:
    new_alerts: List[Alert] = []
    for snap in snapshots:
        # Resolve any prior open alert for this KPI first
        db.query(Alert).filter(
            Alert.project_id == project_id,
            Alert.kpi_id == snap.kpi_id,
            Alert.resolved_at == None,  # noqa: E711
        ).update({"resolved_at": datetime.utcnow()})

        if snap.rag in ("Orange", "Rouge"):
            corrective = CORRECTIVE_ACTIONS.get(
                snap.kpi_id,
                "Analyser la situation et prendre les mesures correctives appropriées.",
            )
            alert = Alert(
                project_id=project_id,
                phase=snap.phase,
                kpi_id=snap.kpi_id,
                kpi_name=snap.kpi_name,
                severity=snap.rag,
                message=(
                    f"{snap.kpi_name} est à {snap.value}{snap.unit} "
                    f"[{snap.rag}] — Phase: {snap.phase}"
                ),
                corrective_action=corrective,
                is_read=False,
                created_at=datetime.utcnow(),
            )
            db.add(alert)
            new_alerts.append(alert)

    db.flush()
    log.info(f"Alert engine: {len(new_alerts)} new alerts for project {project_id}")
    return new_alerts
