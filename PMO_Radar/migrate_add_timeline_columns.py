"""
Migration manuelle pour SQLite — ajoute les colonnes manquantes sans toucher
aux données existantes. Idempotent : peut être relancé sans risque, il saute
les colonnes déjà présentes.

Lancer depuis la racine du projet :
    python migrate_add_timeline_columns.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend.database.engine import engine, get_db
from backend.models.base_models import Base
import sqlalchemy as sa

# Colonnes à ajouter, table par table : (nom_colonne, type SQL)
MIGRATIONS = {
    "projects": [
        ("timeline_entity", "VARCHAR(200)"),
    ],
    "macro_planning": [
        ("ordre", "INTEGER"),
        ("niveau", "INTEGER"),
        ("progression", "FLOAT"),
    ],
}


def existing_columns(conn, table: str) -> set[str]:
    result = conn.execute(sa.text(f"PRAGMA table_info({table})"))
    return {row[1] for row in result}  # row[1] = nom de la colonne


def main():
    print("── 1. Crée les tables manquantes (ex: project_plan_items) ──")
    Base.metadata.create_all(bind=engine)
    print("OK\n")

    print("── 2. Ajoute les colonnes manquantes sur les tables existantes ──")
    with engine.connect() as conn:
        for table, columns in MIGRATIONS.items():
            try:
                current = existing_columns(conn, table)
            except Exception as e:
                print(f"  ⚠️  Table '{table}' introuvable ou illisible : {e}")
                continue

            for col_name, col_type in columns:
                if col_name in current:
                    print(f"  = {table}.{col_name} déjà présente, on saute.")
                    continue
                sql = f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"
                conn.execute(sa.text(sql))
                print(f"  + {table}.{col_name} ajoutée ({col_type}).")
        conn.commit()

    print("\n── 3. Vérification finale ──────────────────────────────")
    with engine.connect() as conn:
        for table in MIGRATIONS:
            cols = existing_columns(conn, table)
            print(f"  {table}: {sorted(cols)}")

    print("\nMigration terminée. Tu peux relancer 'Sync Excel' maintenant.")


if __name__ == "__main__":
    main()
