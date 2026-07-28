import openpyxl
import pandas as pd
import json
import os
import sys

def analyze_workbook(file_path, phase):
    result = {
        "phase": phase,
        "file": os.path.basename(file_path),
        "file_path": file_path,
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
            # Clean headers: convert None to empty string, convert to string
            cleaned_headers = []
            for j, h in enumerate(headers):
                if h is None:
                    cleaned_headers.append(f"Column_{j+1}")
                else:
                    cleaned_headers.append(str(h).strip())
            
            # Remove trailing empty columns
            while cleaned_headers and cleaned_headers[-1].startswith("Column_"):
                # Check if truly empty (no data underneath)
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
            
            # Count data rows (non-empty rows after header)
            data_rows = [row for row in rows[header_row_idx+1:] if any(cell is not None for cell in row)]
            sheet_info["row_count"] = len(data_rows)
            
            # Sample up to 5 data rows
            sample_rows = data_rows[:5]
            for row in sample_rows:
                row_dict = {}
                for j, col_name in enumerate(cleaned_headers):
                    val = row[j] if j < len(row) else None
                    # Convert to serializable type
                    if val is None:
                        row_dict[col_name] = None
                    elif hasattr(val, 'isoformat'):  # datetime
                        row_dict[col_name] = val.isoformat()
                    else:
                        try:
                            row_dict[col_name] = str(val) if not isinstance(val, (int, float, bool)) else val
                        except:
                            row_dict[col_name] = str(val)
                sheet_info["sample_data"].append(row_dict)
            
            result["sheets"].append(sheet_info)
        
        wb.close()
    except Exception as e:
        result["error"] = str(e)
    
    return result


directories = {
    "Prepare": r"c:\Users\wathe\Desktop\projectkiro\Prepare",
    "Explore": r"c:\Users\wathe\Desktop\projectkiro\Explore",
    "Realize": r"c:\Users\wathe\Desktop\projectkiro\Realize",
    "Deploy": r"c:\Users\wathe\Desktop\projectkiro\Deploy",
    "Run": r"c:\Users\wathe\Desktop\projectkiro\Run",
}

all_results = []

for phase, directory in directories.items():
    if not os.path.exists(directory):
        all_results.append({"phase": phase, "error": f"Directory not found: {directory}"})
        continue
    
    xlsx_files = [f for f in os.listdir(directory) if f.endswith('.xlsx') and not f.startswith('~$')]
    xlsx_files.sort()
    
    for filename in xlsx_files:
        file_path = os.path.join(directory, filename)
        print(f"Analyzing: {file_path}", file=sys.stderr)
        result = analyze_workbook(file_path, phase)
        all_results.append(result)

print(json.dumps(all_results, indent=2, ensure_ascii=False, default=str))
