"""
SQLAlchemy ORM models — derived directly from the Excel Single Source of Truth.
Every table maps 1-to-1 to a sheet of an Excel file.
Column names match Excel headers exactly (slugified).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime,
    Text, ForeignKey, Boolean, JSON,
)
from sqlalchemy.orm import relationship
from backend.database.engine import Base


# ─────────────────────────────────────────────────────────────────────────────
# PROJECT
# ─────────────────────────────────────────────────────────────────────────────
class Project(Base):
    __tablename__ = "projects"
    id            = Column(Integer, primary_key=True, index=True)
    nom           = Column(String(200), nullable=False)
    client        = Column(String(200))
    chef_projet   = Column(String(200))
    date_debut    = Column(String(20))
    date_fin      = Column(String(20))
    type_projet   = Column(String(100))
    sap_module    = Column(String(200))
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    kpi_snapshots = relationship("KPISnapshot", back_populates="project", cascade="all, delete-orphan")


# ─────────────────────────────────────────────────────────────────────────────
# PREPARE — PMP
# ─────────────────────────────────────────────────────────────────────────────
class Gouvernance(Base):
    __tablename__ = "gouvernance"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    instance          = Column(String(200))
    role              = Column(String(200))
    frequence_reunion = Column(String(100))
    participants      = Column(Text)
    objet             = Column(Text)
    source_file       = Column(String(500))
    synced_at         = Column(DateTime, default=datetime.utcnow)


class RACI(Base):
    __tablename__ = "raci"
    id                 = Column(Integer, primary_key=True, index=True)
    project_id         = Column(Integer, ForeignKey("projects.id"))
    activite_livrable  = Column(String(300))
    responsible        = Column(String(200))
    accountable        = Column(String(200))
    consulted          = Column(String(200))
    informed           = Column(String(200))
    phase              = Column(String(100))
    source_file        = Column(String(500))
    synced_at          = Column(DateTime, default=datetime.utcnow)


class Staffing(Base):
    __tablename__ = "staffing"
    id             = Column(Integer, primary_key=True, index=True)
    project_id     = Column(Integer, ForeignKey("projects.id"))
    nom            = Column(String(200))
    role           = Column(String(200))
    module         = Column(String(100))
    pct_allocation = Column(Float)
    date_debut     = Column(String(20))
    date_fin       = Column(String(20))
    source_file    = Column(String(500))
    synced_at      = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# PREPARE — Master Project Plan
# ─────────────────────────────────────────────────────────────────────────────
class MacroPlanning(Base):
    __tablename__ = "macro_planning"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    tache_jalon = Column(String(300))
    phase       = Column(String(100))
    date_debut  = Column(String(20))
    date_fin    = Column(String(20))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class PlanDeCharge(Base):
    __tablename__ = "plan_de_charge"
    id                   = Column(Integer, primary_key=True, index=True)
    project_id           = Column(Integer, ForeignKey("projects.id"))
    ressource            = Column(String(200))
    module               = Column(String(100))
    charge_planifiee_jh  = Column(Float)
    charge_reelle_jh     = Column(Float)
    source_file          = Column(String(500))
    synced_at            = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# RID LOG — Shared across Prepare / Realize / Deploy
# ─────────────────────────────────────────────────────────────────────────────
class Risque(Base):
    __tablename__ = "risques"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    phase             = Column(String(20))
    rid_id            = Column(String(20))
    description       = Column(Text)
    impact            = Column(String(50))
    probabilite       = Column(String(50))
    responsable       = Column(String(200))
    statut            = Column(String(100))
    criticite_go_live = Column(String(100))
    source_file       = Column(String(500))
    synced_at         = Column(DateTime, default=datetime.utcnow)


class Issue(Base):
    __tablename__ = "issues"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    phase             = Column(String(20))
    rid_id            = Column(String(20))
    description       = Column(Text)
    priorite          = Column(String(50))
    responsable       = Column(String(200))
    date              = Column(String(20))
    statut            = Column(String(100))
    criticite_go_live = Column(String(100))
    source_file       = Column(String(500))
    synced_at         = Column(DateTime, default=datetime.utcnow)


class Decision(Base):
    __tablename__ = "decisions"
    id             = Column(Integer, primary_key=True, index=True)
    project_id     = Column(Integer, ForeignKey("projects.id"))
    phase          = Column(String(20))
    rid_id         = Column(String(20))
    sujet          = Column(Text)
    decision_prise = Column(Text)
    decideur       = Column(String(200))
    date           = Column(String(20))
    impact         = Column(Text)
    source_file    = Column(String(500))
    synced_at      = Column(DateTime, default=datetime.utcnow)


class ActionPlan(Base):
    __tablename__ = "action_plans"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    phase       = Column(String(20))
    rid_id      = Column(String(20))
    action      = Column(Text)
    lie_a       = Column(String(50))
    responsable = Column(String(200))
    echeance    = Column(String(20))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# PAQSI
# ─────────────────────────────────────────────────────────────────────────────
class IndicateurQualite(Base):
    __tablename__ = "indicateurs_qualite"
    id              = Column(Integer, primary_key=True, index=True)
    project_id      = Column(Integer, ForeignKey("projects.id"))
    indicateur      = Column(String(300))
    cible           = Column(String(100))
    valeur_actuelle = Column(String(100))
    frequence       = Column(String(100))
    source_file     = Column(String(500))
    synced_at       = Column(DateTime, default=datetime.utcnow)


class ValidationLivrable(Base):
    __tablename__ = "validation_livrables"
    id                 = Column(Integer, primary_key=True, index=True)
    project_id         = Column(Integer, ForeignKey("projects.id"))
    phase              = Column(String(20))
    livrable           = Column(String(300))
    critere_validation = Column(Text)
    statut             = Column(String(100))
    valide_par         = Column(String(200))
    source_file        = Column(String(500))
    synced_at          = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# EXPLORE — Workshops
# ─────────────────────────────────────────────────────────────────────────────
class Workshop(Base):
    __tablename__ = "workshops"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    ws_id       = Column(String(50))
    module      = Column(String(100))
    sujet       = Column(String(300))
    date        = Column(String(20))
    animateur   = Column(String(200))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class WorkshopPresence(Base):
    __tablename__ = "workshop_presence"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    workshop_id = Column(String(50))
    participant = Column(String(200))
    societe     = Column(String(200))
    present     = Column(String(5))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# EXPLORE — Fit-Gap / WRICEF / Deliverables
# ─────────────────────────────────────────────────────────────────────────────
class FitGap(Base):
    __tablename__ = "fit_gap"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    fg_id       = Column(String(50))
    module      = Column(String(100))
    besoin      = Column(Text)
    fit_gap     = Column(String(10))
    priorite    = Column(String(50))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class WRICEF(Base):
    __tablename__ = "wricef"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    wricef_id   = Column(String(50))
    type        = Column(String(50))
    module      = Column(String(100))
    description = Column(Text)
    developpeur = Column(String(200))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class Deliverable(Base):
    __tablename__ = "deliverables"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    phase       = Column(String(20))
    doc_type    = Column(String(10))
    doc_id      = Column(String(50))
    module      = Column(String(100))
    version     = Column(String(20))
    responsable = Column(String(200))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# DATA MIGRATION — all phases
# ─────────────────────────────────────────────────────────────────────────────
class MigrationObjet(Base):
    __tablename__ = "migration_objets"
    id            = Column(Integer, primary_key=True, index=True)
    project_id    = Column(Integer, ForeignKey("projects.id"))
    phase         = Column(String(20))
    objet         = Column(String(200))
    source        = Column(String(200))
    volume_estime = Column(String(100))
    volume_charge = Column(Integer)
    taux_reussite = Column(String(20))
    priorite      = Column(String(50))
    statut        = Column(String(100))
    source_file   = Column(String(500))
    synced_at     = Column(DateTime, default=datetime.utcnow)


class MigrationMock(Base):
    __tablename__ = "migration_mocks"
    id            = Column(Integer, primary_key=True, index=True)
    project_id    = Column(Integer, ForeignKey("projects.id"))
    num_mock      = Column(String(20))
    objet         = Column(String(200))
    date          = Column(String(20))
    volume_charge = Column(Integer)
    taux_reussite = Column(String(20))
    source_file   = Column(String(500))
    synced_at     = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# REALIZE — Dev / Config Tracker
# ─────────────────────────────────────────────────────────────────────────────
class Parametrage(Base):
    __tablename__ = "parametrages"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    module      = Column(String(100))
    objet_config = Column(Text)
    responsable = Column(String(200))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class TransportLog(Base):
    __tablename__ = "transport_logs"
    id            = Column(Integer, primary_key=True, index=True)
    project_id    = Column(Integer, ForeignKey("projects.id"))
    num_transport = Column(String(50))
    objet_lie     = Column(String(300))
    date          = Column(String(20))
    statut        = Column(String(100))
    source_file   = Column(String(500))
    synced_at     = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# TESTS — Realize + Deploy
# ─────────────────────────────────────────────────────────────────────────────
class TestCase(Base):
    __tablename__ = "test_cases"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    phase             = Column(String(20))
    test_type         = Column(String(50))
    test_id           = Column(String(50))
    module            = Column(String(100))
    modules_concernes = Column(String(200))
    scenario          = Column(Text)
    testeur           = Column(String(200))
    resultat          = Column(String(20))
    signoff           = Column(String(50))
    source_file       = Column(String(500))
    synced_at         = Column(DateTime, default=datetime.utcnow)


class Anomalie(Base):
    __tablename__ = "anomalies"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    phase             = Column(String(20))
    anomalie_id       = Column(String(50))
    test_lie          = Column(String(50))
    description       = Column(Text)
    priorite          = Column(String(50))
    statut_correction = Column(String(100))
    source_file       = Column(String(500))
    synced_at         = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# DEPLOY — Cutover
# ─────────────────────────────────────────────────────────────────────────────
class CutoverTask(Base):
    __tablename__ = "cutover_tasks"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    task_id     = Column(String(20))
    etape       = Column(String(300))
    sequence    = Column(Integer)
    responsable = Column(String(200))
    date_heure  = Column(String(50))
    duree       = Column(String(20))
    statut      = Column(String(100))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class GoLiveChecklist(Base):
    __tablename__ = "golive_checklist"
    id               = Column(Integer, primary_key=True, index=True)
    project_id       = Column(Integer, ForeignKey("projects.id"))
    item             = Column(String(300))
    responsable      = Column(String(200))
    statut           = Column(String(20))
    heure_validation = Column(String(20))
    source_file      = Column(String(500))
    synced_at        = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────────────────────────────────────
class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id              = Column(Integer, primary_key=True, index=True)
    project_id      = Column(Integer, ForeignKey("projects.id"))
    ticket_id       = Column(String(50))
    module          = Column(String(100))
    priorite        = Column(String(10))
    sla             = Column(String(20))
    date_ouverture  = Column(String(50))
    statut          = Column(String(100))
    sla_respecte    = Column(String(5))
    source_file     = Column(String(500))
    synced_at       = Column(DateTime, default=datetime.utcnow)


class ContinuousImprovement(Base):
    __tablename__ = "continuous_improvements"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    evo_id      = Column(String(50))
    demandeur   = Column(String(200))
    description = Column(Text)
    module      = Column(String(100))
    priorite    = Column(String(50))
    statut      = Column(String(100))
    date_cible  = Column(String(20))
    date_livree = Column(String(20))
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class AdoptionUtilisateur(Base):
    __tablename__ = "adoption_utilisateurs"
    id                     = Column(Integer, primary_key=True, index=True)
    project_id             = Column(Integer, ForeignKey("projects.id"))
    module                 = Column(String(100))
    nb_utilisateurs_actifs = Column(Integer)
    taux_adoption          = Column(String(20))
    source_file            = Column(String(500))
    synced_at              = Column(DateTime, default=datetime.utcnow)


class LessonLearned(Base):
    __tablename__ = "lessons_learned"
    id             = Column(Integer, primary_key=True, index=True)
    project_id     = Column(Integer, ForeignKey("projects.id"))
    ll_type        = Column(String(30))
    theme          = Column(String(200))
    description    = Column(Text)
    contexte       = Column(String(200))
    auteur         = Column(String(200))
    probleme       = Column(Text)
    solution       = Column(Text)
    recommandation = Column(Text)
    source_file    = Column(String(500))
    synced_at      = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# PROJECT TIMELINE — parsed from "project plan" sheet
# ─────────────────────────────────────────────────────────────────────────────
class TimelinePhase(Base):
    """One phase row (Project Preparation, Fit to Coremodel, etc.) per site."""
    __tablename__ = "timeline_phases"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    site        = Column(String(200))          # e.g. COFICAB EGYPT
    phase       = Column(String(200))          # e.g. Project Preparation
    start_date  = Column(String(30))           # ISO or Excel raw
    end_date    = Column(String(30))
    progress    = Column(Float, nullable=True) # 0.0 – 1.0, null if not set
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


class TimelineTask(Base):
    """One task/deliverable row under a phase, per site."""
    __tablename__ = "timeline_tasks"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    site        = Column(String(200))
    phase       = Column(String(200))
    task_name   = Column(String(500))
    start_date  = Column(String(30))
    end_date    = Column(String(30))
    progress    = Column(Float, nullable=True)
    source_file = Column(String(500))
    synced_at   = Column(DateTime, default=datetime.utcnow)


# ─────────────────────────────────────────────────────────────────────────────
# KPI SNAPSHOTS — computed, never entered manually
# ─────────────────────────────────────────────────────────────────────────────
class KPISnapshot(Base):
    __tablename__ = "kpi_snapshots"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"))
    phase       = Column(String(20))
    kpi_id      = Column(String(100))
    kpi_name    = Column(String(200))
    category    = Column(String(100))
    value       = Column(Float)
    unit        = Column(String(20))
    rag         = Column(String(10))
    trend       = Column(String(10))
    computed_at = Column(DateTime, default=datetime.utcnow)
    project     = relationship("Project", back_populates="kpi_snapshots")


# ─────────────────────────────────────────────────────────────────────────────
# ALERTS
# ─────────────────────────────────────────────────────────────────────────────
class Alert(Base):
    __tablename__ = "alerts"
    id                = Column(Integer, primary_key=True, index=True)
    project_id        = Column(Integer, ForeignKey("projects.id"))
    phase             = Column(String(20))
    # KPI alerts
    kpi_id            = Column(String(100), nullable=True)
    kpi_name          = Column(String(200), nullable=True)
    severity          = Column(String(10))
    message           = Column(Text)
    corrective_action = Column(Text)
    is_read           = Column(Boolean, default=False)
    created_at        = Column(DateTime, default=datetime.utcnow)
    resolved_at       = Column(DateTime, nullable=True)
    # Deadline alert extra fields
    alert_type        = Column(String(20), default="kpi")   # "kpi" | "deadline"
    deadline_date     = Column(String(30), nullable=True)   # échéance brute du fichier Excel
    responsible       = Column(String(200), nullable=True)  # responsable de la tâche
    source_sheet      = Column(String(200), nullable=True)  # ex: "Macro-planning / 02_Master_Project_Plan.xlsx"


# ─────────────────────────────────────────────────────────────────────────────
# AUDIT LOG
# ─────────────────────────────────────────────────────────────────────────────
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id          = Column(Integer, primary_key=True, index=True)
    project_id  = Column(Integer, ForeignKey("projects.id"), nullable=True)
    table_name  = Column(String(100))
    record_id   = Column(Integer)
    action      = Column(String(20))
    changed_by  = Column(String(200), default="system")
    old_values  = Column(JSON)
    new_values  = Column(JSON)
    source_file = Column(String(500))
    changed_at  = Column(DateTime, default=datetime.utcnow)
