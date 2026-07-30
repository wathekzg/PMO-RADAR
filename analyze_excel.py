import openpyxl
import pandas as pd
import json
import os
import sys
import argparse
from pathlib import Path


def analyze_workbook(file_path, phase):
    result = {
        "phase": phase,
        "file": os.path.basename(file_path),
        "file_path": str(file_path),
        "sheets": []
    }

    try:
        wb = openpyxl.load_workbook(file_path, data_only=True)

        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            sheet_info = {
                "name": sheet_name,
                "hidden": ws.sheet_state != 'visible',
                "columns": [],
                "sample_data": [],
                "row_count": 0
            }

            # Get all rows as values, handling merged cells gracefully
            rows = []
            for row in ws.iter_rows(values_only=True):
                rows.append(list(row))

            if not rows:
                sheet_info["row_count"] = 0
                result["sheets"].append(sheet_info)
                continue

            # Find header row (first non-empty row)
            header_row_idx = 0
            for i, row in enumerate(rows):
                if any(cell is not None for cell in row):
                    header_row_idx = i
                    break

            # Extract headers
            headers = rows[header_row_idx] if rows else []
            cleaned_headers = []
            for j, h in enumerate(headers):
                if h is None:
                    cleaned_headers.append(f"Column_{j+1}")
                else:
                    cleaned_headers.append(str(h).strip())

            # Remove trailing empty columns
            while cleaned_headers and cleaned_headers[-1].startswith("Column_"):
                col_idx = len(cleaned_headers) - 1
                has_data = False
                for row in rows[header_row_idx+1:header_row_idx+6]:
                    if col_idx < len(row) and row[col_idx] is not None:
                        has_data = True
                        break
                if not has_data:
                    cleaned_headers.pop()
                else:
                    break

            sheet_info["columns"] = cleaned_headers

            data_rows = [row for row in rows[header_row_idx+1:] if any(cell is not None for cell in row)]
            sheet_info["row_count"] = len(data_rows)

            sample_rows = data_rows[:5]
            for row in sample_rows:
                row_dict = {}
                for j, col_name in enumerate(cleaned_headers):
                    val = row[j] if j < len(row) else None
                    if val is None:
                        row_dict[col_name] = None
                    elif hasattr(val, 'isoformat'):  # datetime
                        row_dict[col_name] = val.isoformat()
                    else:
                        try:
                            row_dict[col_name] = str(val) if not isinstance(val, (int, float, bool)) else val
                        except Exception:
                            row_dict[col_name] = str(val)
                sheet_info["sample_data"].append(row_dict)

            result["sheets"].append(sheet_info)

        wb.close()
    except Exception as e:
        result["error"] = str(e)

    return result


# ============================================================
# BASE_PATH : le seul endroit du fichier ou un chemin est defini.
# Il est calcule automatiquement, jamais ecrit en dur.
#
# Ordre de priorite :
# 1. Variable d'environnement PROJECTKIRO_ROOT (si definie sur ta machine)
# 2. Argument --root passe en ligne de commande
# 3. Par defaut : le dossier qui contient ce script
#    (ce script vit directement a cote de Prepare/Explore/Realize/Deploy/Run)
# ============================================================
def resolve_base_path(cli_root: str | None) -> Path:
    if cli_root:
        return Path(cli_root).resolve()

    env_root = os.environ.get("PROJECTKIRO_ROOT")
    if env_root:
        return Path(env_root).resolve()

    return Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(
        description="Analyse les fichiers Excel des dossiers Prepare/Explore/Realize/Deploy/Run"
    )
    parser.add_argument(
        "--root",
        type=str,
        default=None,
        help="Chemin racine du projet (contient les dossiers Prepare, Explore, Realize, Deploy, Run). "
             "Si absent, on utilise la variable d'environnement PROJECTKIRO_ROOT, "
             "sinon le dossier parent de ce script."
    )
    args = parser.parse_args()

    BASE_PATH = resolve_base_path(args.root)

    directories = {
        "Prepare": BASE_PATH / "Prepare",
        "Explore": BASE_PATH / "Explore",
        "Realize": BASE_PATH / "Realize",
        "Deploy": BASE_PATH / "Deploy",
        "Run": BASE_PATH / "Run",
    }

    all_results = []

    for phase, directory in directories.items():
        if not directory.exists():
            all_results.append({"phase": phase, "error": f"Directory not found: {directory}"})
            continue

        xlsx_files = [
            f for f in os.listdir(directory)
            if f.endswith('.xlsx') and not f.startswith('~$')
        ]
        xlsx_files.sort()

        for filename in xlsx_files:
            file_path = directory / filename
            print(f"Analyzing: {file_path}", file=sys.stderr)
            result = analyze_workbook(str(file_path), phase)
            all_results.append(result)

    print(json.dumps(all_results, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()