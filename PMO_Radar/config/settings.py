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
SOURCE_EXCEL_ROOT = Path(r"C:\Users\wathe\Desktop\projectkiro")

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
    # ── PSH — Project Schedule Health ────────────────────────────────────────
    # SPI × 100 : ≥ 100% = dans les temps, ≥ 85% = léger retard, < 85% = retard
    "project_schedule_health":    {"green": 95, "orange": 80},
    # SPI par phase individuelle (même seuils)
    "psh_project_preparation":    {"green": 95, "orange": 80},
    "psh_fit_to_coremodel":       {"green": 95, "orange": 80},
    "psh_realize":                {"green": 95, "orange": 80},
    "psh_deploy":                 {"green": 95, "orange": 80},
    "psh_go_live":                {"green": 95, "orange": 80},
    "psh_hypercare_and_guaranty": {"green": 95, "orange": 80},
    # ── KPIs RAID par phase ───────────────────────────────────────────────────
    "risk_exposure_prepare":          {"green": 30, "orange": 60},
    "risk_exposure_explore":          {"green": 30, "orange": 60},
    "risk_exposure_realize":          {"green": 30, "orange": 60},
    "risk_exposure_deploy":           {"green": 30, "orange": 60},
    "open_critical_risks_prepare":    {"green": 0,  "orange": 2},
    "open_critical_risks_explore":    {"green": 0,  "orange": 2},
    "open_critical_risks_realize":    {"green": 0,  "orange": 2},
    "open_critical_risks_deploy":     {"green": 0,  "orange": 2},
    "issue_closure_rate_prepare":     {"green": 80, "orange": 60},
    "issue_closure_rate_explore":     {"green": 80, "orange": 60},
    "issue_closure_rate_realize":     {"green": 80, "orange": 60},
    "issue_closure_rate_deploy":      {"green": 80, "orange": 60},
    "action_closure_rate_prepare":    {"green": 80, "orange": 60},
    "action_closure_rate_explore":    {"green": 80, "orange": 60},
    "action_closure_rate_realize":    {"green": 80, "orange": 60},
    "action_closure_rate_deploy":     {"green": 80, "orange": 60},
    "decision_velocity_prepare":      {},
    "decision_velocity_explore":      {},
    "decision_velocity_realize":      {},
    "decision_velocity_deploy":       {},
}

# ── Watchdog debounce (seconds) ───────────────────────────────────────────────
WATCHDOG_DEBOUNCE = 3.0

# ── Logging ───────────────────────────────────────────────────────────────────
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = LOGS_DIR / "pmo_radar.log"
