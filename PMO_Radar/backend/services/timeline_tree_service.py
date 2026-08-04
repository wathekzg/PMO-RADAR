"""
Timeline arborescente (Phase -> sous-tâches) construite à partir de project_plan_items,
alimenté par parse_project_plan() (onglet "Project Plan" du fichier 02_Master_Project_Plan.xlsx).
Se met à jour automatiquement à chaque Sync Excel.

Le fichier source peut contenir plusieurs entités (ex: plusieurs pays Coficab) : on ne
devine plus automatiquement laquelle afficher — l'utilisateur choisit via un sélecteur
côté dashboard, et le choix est persisté sur Project.timeline_entity.
"""
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from backend.models.base_models import Project, ProjectPlanItem


def _iso_date(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    try:
        ts = pd.to_datetime(raw, dayfirst=True, errors="coerce")
        if pd.isna(ts):
            return None
        return ts.strftime("%Y-%m-%d")
    except Exception:
        return None


def get_available_entities(db: Session, project_id: int) -> list[str]:
    """Liste des entités distinctes trouvées dans le dernier Sync Excel pour ce projet."""
    rows = (
        db.query(ProjectPlanItem.entity)
        .filter(ProjectPlanItem.project_id == project_id)
        .distinct()
        .order_by(ProjectPlanItem.entity.asc())
        .all()
    )
    return [r[0] for r in rows if r[0]]


def get_selected_entity(db: Session, project_id: int) -> Optional[str]:
    """
    Entité actuellement affichée pour ce projet :
    - le choix sauvegardé par l'utilisateur (Project.timeline_entity) s'il est toujours valide,
    - sinon, s'il n'y a qu'une seule entité disponible, on la retient automatiquement,
    - sinon None (le front doit alors afficher le sélecteur).
    """
    project = db.query(Project).filter(Project.id == project_id).first()
    available = get_available_entities(db, project_id)

    if project and project.timeline_entity and project.timeline_entity in available:
        return project.timeline_entity

    if len(available) == 1:
        return available[0]

    return None


def set_selected_entity(db: Session, project_id: int, entity: str) -> None:
    """Persiste le choix de l'utilisateur pour ce projet. Valide que l'entité existe bien."""
    available = get_available_entities(db, project_id)
    if entity not in available:
        raise ValueError(
            f"Entité '{entity}' introuvable pour ce projet. Entités disponibles : {available}"
        )
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise ValueError(f"Projet {project_id} introuvable.")
    project.timeline_entity = entity
    db.commit()


def get_project_timeline_tree(db: Session, project_id: int, entity: Optional[str] = None) -> list[dict]:
    """Retourne la timeline arborescente (Phase -> sous-tâches) pour l'entité donnée."""
    if entity is None:
        return []

    rows = (
        db.query(ProjectPlanItem)
        .filter(ProjectPlanItem.project_id == project_id, ProjectPlanItem.entity == entity)
        .order_by(ProjectPlanItem.ordre.asc())
        .all()
    )
    if not rows:
        return []

    phases: dict[str, dict] = {}
    order_of_phase: list[str] = []

    for row in rows:
        if row.phase not in phases:
            phases[row.phase] = {"label": row.phase, "start": None, "end": None,
                                  "progress": None, "tasks": []}
            order_of_phase.append(row.phase)

        if row.task is None:
            phases[row.phase]["start"] = _iso_date(row.date_debut)
            phases[row.phase]["end"] = _iso_date(row.date_fin)
            phases[row.phase]["progress"] = row.progression
        else:
            phases[row.phase]["tasks"].append({
                "label": row.task,
                "start": _iso_date(row.date_debut),
                "end": _iso_date(row.date_fin),
                "progress": row.progression,
            })

    return [phases[p] for p in order_of_phase if phases[p]["start"] and phases[p]["end"]]