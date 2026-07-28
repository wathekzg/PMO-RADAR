"""PMO Radar – FastAPI Application Entry Point"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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


@asynccontextmanager
async def lifespan(app: FastAPI):
    log.info("PMO Radar starting …")

    # Import all models so SQLAlchemy registers them before create_all
    from backend.models.base_models import (  # noqa: F401
        Project, Gouvernance, RACI, Staffing, MacroPlanning, PlanDeCharge,
        Risque, Issue, Decision, ActionPlan, IndicateurQualite,
        ValidationLivrable, Workshop, WorkshopPresence, FitGap, WRICEF,
        Deliverable, MigrationObjet, MigrationMock, Parametrage, TransportLog,
        TestCase, Anomalie, CutoverTask, GoLiveChecklist, SupportTicket,
        ContinuousImprovement, AdoptionUtilisateur, LessonLearned,
        KPISnapshot, Alert, AuditLog,
    )

    Base.metadata.create_all(bind=engine)
    log.info("Database schema ready")

    db = SessionLocal()
    try:
        from backend.models.base_models import Project
        if db.query(Project).count() == 0:
            p = Project(
                nom="SAP S/4HANA Coficab",
                client="Coficab",
                chef_projet="Nizar B.",
                date_debut="01/09/2025",
                date_fin="29/04/2026",
                type_projet="SAP Implementation",
                sap_module="MM, SD, FI/CO, PP/DS (ePPDS)",
            )
            db.add(p); db.commit(); db.refresh(p)
            log.info(f"Default project created: {p.nom} (id={p.id})")

        project = db.query(Project).first()
        log.info("Running initial Excel sync …")
        from backend.excel.parser import sync_all_phases
        from backend.kpi.engine import recalculate_all_kpis
        from backend.alerts.engine import process_alerts
        files  = sync_all_phases(db, project.id)
        kpis   = recalculate_all_kpis(db, project.id)
        alerts = process_alerts(db, kpis, project.id)
        db.commit()
        log.info(f"Initial sync: {files} files, {len(kpis)} KPIs, {len(alerts)} alerts")

        watcher = get_watcher(project.id)
        watcher.start()
    except Exception as e:
        log.error(f"Startup error: {e}", exc_info=True)
    finally:
        db.close()

    yield  # app running

    log.info("PMO Radar shutting down …")
    get_watcher().stop()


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
    return {"status": "ok", "service": "PMO Radar"}
