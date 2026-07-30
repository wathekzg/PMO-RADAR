"""
PMO Radar – SAP Activate Governance Platform
Global configuration settings
"""
from pathlib import Path
import os

# ── Base paths ────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = f"sqlite:///{BASE_DIR}/database/PMO.db"
UPLOAD_DIR = BASE_DIR / "uploads"
EXPORT_DIR = BASE_DIR / "exports"
LOGS_DIR = BASE_DIR / "logs"
TEMPLATES_DIR = BASE_DIR / "templates"

# Source Excel files (Single Source of Truth)
# Portable : utilise PROJECTKIRO_ROOT si defini sur cette machine,
# sinon suppose que le dossier "projectkiro" est le parent de PMO_Radar
# (meme convention que dans analyze_excel.py).
SOURCE_EXCEL_ROOT = Path(os.getenv("PROJECTKIRO_ROOT", str(BASE_DIR.parent)))

PHASE_DIRS = {
    "PREPARE":  SOURCE_EXCEL_ROOT / "Prepare",
    "EXPLORE":  SOURCE_EXCEL_ROOT / "Explore",
    "REALIZE":  SOURCE_EXCEL_ROOT / "Realize",
    "DEPLOY":   SOURCE_EXCEL_ROOT / "Deploy",
    "RUN":      SOURCE_EXCEL_ROOT / "Run",
}

# ── API ────────────────────────────────────────────────────────────────────────
API_HOST = "0.0.0.0"
API_PORT = 8000
API_PREFIX = "/api/v1"
CORS_ORIGINS = ["http://localhost:5173", "http://localhost:3000"]

# ── KPI thresholds (RAG) ──────────────────────────────────────────────────────
KPI_THRESHOLDS = {
    "planning_adherence":     {"green": 90, "orange": 75},
    "milestone_adherence":    {"green": 85, "orange": 70},
    "issue_closure_rate":     {"green": 80, "orange": 60},
    "risk_exposure":          {"green": 30, "orange": 60},
    "open_critical_risks":    {"green": 0,  "orange": 2},
    "workshop_progress":      {"green": 80, "orange": 60},
    "fit_standard_pct":       {"green": 70, "orange": 50},
    "wricef_progress":        {"green": 80, "orange": 60},
    "config_progress":        {"green": 80, "orange": 60},
    "test_pass_rate":         {"green": 90, "orange": 75},
    "defect_density":         {"green": 5,  "orange": 10},
    "migration_success_rate": {"green": 98, "orange": 95},
    "uat_signoff_rate":       {"green": 90, "orange": 75},
    "cutover_readiness":      {"green": 90, "orange": 75},
    "golive_readiness":       {"green": 90, "orange": 75},
    "sla_compliance":         {"green": 90, "orange": 75},
    "user_adoption":          {"green": 80, "orange": 60},
    "resource_utilization":   {"green": 80, "orange": 60},
    "action_closure_rate":    {"green": 80, "orange": 60},
    "deliverable_validation_rate": {"green": 80, "orange": 60},
    "ci_delivery_rate":       {"green": 70, "orange": 40},
    "programme_health_index": {"green": 75, "orange": 55},
}

# ── Watchdog debounce (seconds) ───────────────────────────────────────────────
WATCHDOG_DEBOUNCE = 3.0

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "pmo_radar.log"