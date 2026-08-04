"""Pydantic DTOs — input/output shapes for all API endpoints."""
from __future__ import annotations
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class ProjectCreate(BaseModel):
    nom: str
    client: Optional[str] = None
    chef_projet: Optional[str] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    type_projet: Optional[str] = None
    sap_module: Optional[str] = None


class ProjectOut(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class KPIOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    phase: Optional[str] = None
    kpi_id: str
    kpi_name: str
    category: str
    value: float
    unit: str
    rag: str
    computed_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    phase: Optional[str] = None
    kpi_id: str
    kpi_name: str
    severity: str
    message: str
    corrective_action: str
    is_read: bool
    created_at: datetime
    resolved_at: Optional[datetime] = None


class RisqueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    phase: Optional[str] = None
    rid_id: Optional[str] = None
    description: Optional[str] = None
    impact: Optional[str] = None
    probabilite: Optional[str] = None
    responsable: Optional[str] = None
    statut: Optional[str] = None
    criticite_go_live: Optional[str] = None


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    phase: Optional[str] = None
    rid_id: Optional[str] = None
    description: Optional[str] = None
    priorite: Optional[str] = None
    responsable: Optional[str] = None
    date: Optional[str] = None
    statut: Optional[str] = None


class WorkshopOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ws_id: Optional[str] = None
    module: Optional[str] = None
    sujet: Optional[str] = None
    date: Optional[str] = None
    animateur: Optional[str] = None
    statut: Optional[str] = None


class FitGapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    fg_id: Optional[str] = None
    module: Optional[str] = None
    besoin: Optional[str] = None
    fit_gap: Optional[str] = None
    priorite: Optional[str] = None


class WRICEFOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    wricef_id: Optional[str] = None
    type: Optional[str] = None
    module: Optional[str] = None
    description: Optional[str] = None
    developpeur: Optional[str] = None
    statut: Optional[str] = None


class TestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    phase: Optional[str] = None
    test_type: Optional[str] = None
    test_id: Optional[str] = None
    module: Optional[str] = None
    scenario: Optional[str] = None
    testeur: Optional[str] = None
    resultat: Optional[str] = None
    signoff: Optional[str] = None


class SupportTicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: Optional[str] = None
    module: Optional[str] = None
    priorite: Optional[str] = None
    sla: Optional[str] = None
    statut: Optional[str] = None
    sla_respecte: Optional[str] = None


class MacroPlanningOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    tache_jalon: Optional[str] = None
    phase: Optional[str] = None
    date_debut: Optional[str] = None
    date_fin: Optional[str] = None
    statut: Optional[str] = None


class SyncResult(BaseModel):
    files_synced: int
    kpis_computed: int
    alerts_created: int
    message: str


# ── Project Timeline (arborescence Phase -> sous-tâches, onglet "Project Plan") ──

class TimelineTaskOut(BaseModel):
    label: str
    start: Optional[str] = None
    end: Optional[str] = None
    progress: Optional[float] = None


class TimelineTreePhaseOut(BaseModel):
    label: str
    start: str
    end: str
    progress: Optional[float] = None
    tasks: List[TimelineTaskOut] = []


class DashboardSummary(BaseModel):
    project: ProjectOut
    programme_health_index: float
    kpis: List[KPIOut]
    unread_alerts: int
    critical_risks: int
    open_issues: int
    planning_adherence: Optional[float] = None
    test_pass_rate: Optional[float] = None
    migration_success_rate: Optional[float] = None
    user_adoption: Optional[float] = None
    project_timeline_tree: List[TimelineTreePhaseOut] = []
    project_timeline_entities: List[str] = []       # entités disponibles dans le fichier Excel
    project_timeline_entity: Optional[str] = None   # entité actuellement affichée (None = à choisir)


class TimelineEntitySelect(BaseModel):
    entity: str