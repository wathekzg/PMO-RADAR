"""
python diagnose_planning_adherence.py
Affiche, pour chaque tâche de macro_planning, si elle est comptée comme
"en retard" par _has_overdue_task(), pour vérifier si le Rouge est légitime.
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))

PROJECT_ID = 1

from backend.database.engine import get_db
from backend.models.base_models import MacroPlanning
from backend.kpi.engine import _parse_date, _has_overdue_task, _pct, _rag_planning_adherence

db = next(get_db())
tasks = db.query(MacroPlanning).filter(MacroPlanning.project_id == PROJECT_ID).all()

today = datetime.utcnow()
print(f"Aujourd'hui (référence) : {today.date()}\n")

done = 0
overdue_found = []
for t in tasks:
    statut = (t.statut or "").strip()
    is_done = statut == "Terminé"
    if is_done:
        done += 1
    end = _parse_date(t.date_fin)
    is_overdue = (not is_done) and end and end < today
    if is_overdue:
        overdue_found.append(t)
    flag = "⚠️ EN RETARD" if is_overdue else ("✓ terminé" if is_done else "  à venir/ok")
    print(f"  {flag:14} | statut={statut!r:15} | date_fin={t.date_fin!r:12} (parsed={end}) | {t.tache_jalon}")

pct = _pct(done, len(tasks)) if tasks else 0.0
has_overdue = bool(overdue_found)
rag = _rag_planning_adherence(pct, has_overdue)

print(f"\n{done}/{len(tasks)} tâches terminées -> {pct}%")
print(f"Tâches en retard détectées : {len(overdue_found)}")
print(f"RAG résultant : {rag}")