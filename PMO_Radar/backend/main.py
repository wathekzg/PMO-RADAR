"""PMO Radar – FastAPI Application Entry Point"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from config.settings import API_PREFIX, CORS_ORIGINS, LOGS_DIR, LOG_LEVEL
from backend.database.engine import engine, Base
from backend.api.routes import router
from backend.database.engine import SessionLocal
from backend.services.watcher import get_watcher

LOGS_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOGS_DIR / "pmo_radar.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Scheduler global ──────────────────────────────────────────────────────────
_scheduler: BackgroundScheduler | None = None


def _run_deadline_check(project_id: int = 1):
    """
    Tâche planifiée : vérifie toutes les échéances et génère les alertes
    J-1 / Jour J / Retard. Appelée au démarrage puis chaque jour à 08h00.
    Diffuse un événement SSE si de nouvelles alertes sont créées.
    """
    from backend.alerts.deadline_engine import process_deadline_alerts
    from backend.services.watcher import _broadcast

    db = SessionLocal()
    try:
        new_alerts = process_deadline_alerts(db, project_id)
        if new_alerts:
            _broadcast("deadline_alert", {
                "count": len(new_alerts),
                "message": f"{len(new_alerts)} rappel(s) d'échéance générés",
            })
            log.info(f"Scheduled deadline check: {len(new_alerts)} new alerts")
        else:
            log.info("Scheduled deadline check: no new alerts")
    except Exception as e:
        log.error(f"Deadline check error: {e}", exc_info=True)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _scheduler
    log.info("PMO Radar starting …")

    # ── Importer tous les modèles pour que SQLAlchemy les enregistre ──────────
    from backend.models.base_models import (  # noqa: F401
        Project, Gouvernance, RACI, Staffing, MacroPlanning, PlanDeCharge,
        Risque, Issue, Decision, ActionPlan, IndicateurQualite,
        ValidationLivrable, Workshop, WorkshopPresence, FitGap, WRICEF,
        Deliverable, MigrationObjet, MigrationMock, Parametrage, TransportLog,
        TestCase, Anomalie, CutoverTask, GoLiveChecklist, SupportTicket,
        ContinuousImprovement, AdoptionUtilisateur, LessonLearned,
        KPISnapshot, Alert, AuditLog, TimelinePhase, TimelineTask,
    )

    # ── Migration légère : ajouter les nouvelles colonnes si absentes ─────────
    _migrate_alert_columns()

    Base.metadata.create_all(bind=engine)
    log.info("Database schema ready")

    db = SessionLocal()
    try:
        from backend.models.base_models import Project
        if db.query(Project).count() == 0:
            p = Project(
                nom="SAP S/4HANA",
                client="SAP Activate Governance",
                chef_projet="Nizar B.",
                date_debut="01/09/2025",
                date_fin="29/04/2026",
                type_projet="SAP Implementation",
                sap_module="MM, SD, FI/CO, PP/DS (ePPDS)",
            )
            db.add(p); db.commit(); db.refresh(p)
            log.info(f"Default project created: {p.nom} (id={p.id})")

        project = db.query(Project).first()

        # ── Sync Excel initial ────────────────────────────────────────────────
        log.info("Running initial Excel sync …")
        from backend.excel.parser import sync_all_phases
        from backend.kpi.engine import recalculate_all_kpis
        from backend.alerts.engine import process_alerts
        files  = sync_all_phases(db, project.id)
        kpis   = recalculate_all_kpis(db, project.id)
        alerts = process_alerts(db, kpis, project.id)
        db.commit()
        log.info(f"Initial sync: {files} files, {len(kpis)} KPIs, {len(alerts)} KPI alerts")

        # ── Alertes deadline initiales ────────────────────────────────────────
        _run_deadline_check(project.id)
        log.info("Initial deadline check complete")

        # ── Démarrer le watcher filesystem ───────────────────────────────────
        watcher = get_watcher(project.id)
        watcher.start()

        # ── Démarrer APScheduler : tous les jours à 08h00 ────────────────────
        _scheduler = BackgroundScheduler(timezone="Africa/Tunis")
        _scheduler.add_job(
            func=_run_deadline_check,
            trigger=CronTrigger(hour=8, minute=0),
            kwargs={"project_id": project.id},
            id="daily_deadline_check",
            name="Vérification quotidienne des échéances",
            replace_existing=True,
            misfire_grace_time=3600,   # tolérance 1h si le serveur était arrêté
        )
        _scheduler.start()
        log.info("APScheduler started — deadline check scheduled daily at 08:00 (Africa/Tunis)")

    except Exception as e:
        log.error(f"Startup error: {e}", exc_info=True)
    finally:
        db.close()

    yield  # ── app en cours d'exécution ──────────────────────────────────────

    log.info("PMO Radar shutting down …")
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        log.info("APScheduler stopped")
    get_watcher().stop()


def _migrate_alert_columns():
    """
    Ajoute les nouvelles colonnes deadline à la table alerts si elles
    n'existent pas encore (base existante avant la mise à jour).
    SQLite ne supporte pas ALTER TABLE ADD COLUMN IF NOT EXISTS,
    donc on inspecte les colonnes en premier.
    """
    import sqlalchemy as sa
    try:
        with engine.connect() as conn:
            inspector = sa.inspect(engine)
            existing = {c["name"] for c in inspector.get_columns("alerts")}
            new_cols = {
                "alert_type":    "VARCHAR(20) DEFAULT 'kpi'",
                "deadline_date": "VARCHAR(30)",
                "responsible":   "VARCHAR(200)",
                "source_sheet":  "VARCHAR(200)",
            }
            for col_name, col_def in new_cols.items():
                if col_name not in existing:
                    conn.execute(
                        sa.text(f"ALTER TABLE alerts ADD COLUMN {col_name} {col_def}")
                    )
                    log.info(f"Migration: added column alerts.{col_name}")
            conn.commit()
    except Exception as e:
        log.warning(f"Migration check skipped: {e}")


# ── Application FastAPI ───────────────────────────────────────────────────────

app = FastAPI(
    title="PMO Radar – SAP Activate Governance Platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix=API_PREFIX)


@app.get("/health")
def health():
    next_run = None
    if _scheduler and _scheduler.running:
        job = _scheduler.get_job("daily_deadline_check")
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()
    return {
        "status": "ok",
        "service": "PMO Radar",
        "scheduler": "running" if (_scheduler and _scheduler.running) else "stopped",
        "next_deadline_check": next_run,
    }
