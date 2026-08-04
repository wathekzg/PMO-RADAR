"""
Script de diagnostic — à lancer depuis la racine du projet (PMO_Radar/) :
    python diagnose_timeline.py

Appelle parse_project_plan() directement (sans le try/except de sync_file)
pour voir la vraie erreur si le parsing échoue, et vérifie chaque étape.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

PROJECT_ID = 1  # adapte si besoin

print("── 1. Connexion DB ─────────────────────────────────────")
from backend.database.engine import get_db
db = next(get_db())
print("OK\n")

print("── 2. Projet ────────────────────────────────────────────")
from backend.models.base_models import Project
projects = db.query(Project).all()
for p in projects:
    print(f"  id={p.id}  nom={p.nom!r}  client={p.client!r}")
if not projects:
    print("  ⚠️  Aucun projet en base !")
print()

print("── 3. Table project_plan_items existe-t-elle ? ─────────")
from backend.models.base_models import ProjectPlanItem
try:
    count = db.query(ProjectPlanItem).count()
    print(f"OK — {count} lignes déjà présentes en base\n")
except Exception as e:
    print(f"❌ ERREUR : {e}")
    print("   -> la table n'existe probablement pas. Il faut la créer (migration).\n")
    sys.exit(1)

print("── 4. Localisation du fichier Excel ─────────────────────")
from config.settings import PHASE_DIRS
found = None
for phase, directory in PHASE_DIRS.items():
    if not directory.exists():
        continue
    for f in directory.glob("*.xlsx"):
        if f.stem.startswith("~$"):
            continue  # fichier verrou temporaire créé par Excel quand le fichier est ouvert
        if "02_Master_Project_Plan" in f.stem:
            found = f
            print(f"  Trouvé : {f}")
if not found:
    print("  ⚠️  Aucun fichier '02_Master_Project_Plan*.xlsx' trouvé dans PHASE_DIRS.")
    print(f"  Dossiers scannés : {list(PHASE_DIRS.values())}")
    sys.exit(1)
print()

print("── 5. Appel direct de parse_project_plan() (sans try/except) ──")
from backend.excel.parser import parse_project_plan
parse_project_plan(db, found, PROJECT_ID)
db.commit()
print("Terminé sans exception.\n")

print("── 6. Résultat en base pour project_id={} ─────────────".format(PROJECT_ID))
rows = db.query(ProjectPlanItem).filter(ProjectPlanItem.project_id == PROJECT_ID).all()
print(f"  {len(rows)} lignes")
for r in rows[:15]:
    print(f"    entity={r.entity!r} phase={r.phase!r} task={r.task!r} progression={r.progression}")

print("\n── 7. get_project_timeline_tree() ──────────────────────")
from backend.services.timeline_tree_service import (
    get_project_timeline_tree, get_available_entities, get_selected_entity,
)
available = get_available_entities(db, PROJECT_ID)
selected = get_selected_entity(db, PROJECT_ID)
print(f"  Entités disponibles : {available}")
print(f"  Entité sélectionnée : {selected!r}")
tree = get_project_timeline_tree(db, PROJECT_ID, entity=selected)
print(f"  {len(tree)} phases retournées")
for phase in tree:
    print(f"    {phase['label']} — {phase['progress']}% — {len(phase['tasks'])} tâches")