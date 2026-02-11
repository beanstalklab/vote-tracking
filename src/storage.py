import json
import os
import gspread
from datetime import datetime

STATE_FILE = "crawler_state.json"


def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=4)


def reset_state():
    if os.path.exists(STATE_FILE):
        os.remove(STATE_FILE)
        print("Growth state reset.")


def initialize_sheet(config):
    if not config.get("google_sheet", {}).get("enabled", False):
        return

    sheet_id = config["google_sheet"]["sheet_id"]
    service_acc_file = config["google_sheet"].get("service_account_file")

    if not service_acc_file or not os.path.exists(service_acc_file):
        print("Service account file not found.")
        return

    try:
        gc = gspread.service_account(filename=service_acc_file)
        sh = gc.open_by_key(sheet_id)
        worksheet = sh.sheet1

        # CLEAR SHEET
        worksheet.clear()

        print("Sheet cleared. Initializing headers requires candidate names.")
        print("Please run the crawler once to auto-populate headers based on found candidates.")

        # Row 1: Time
        worksheet.update_cell(1, 1, "Time")

        fmt = {"textFormat": {"bold": True}, "horizontalAlignment": "CENTER"}
        worksheet.format("A1:A2", fmt)

        # Freeze Panes
        worksheet.freeze(rows=2, cols=1)

        print("Sheet initialized. Run crawler to add candidates.")

    except Exception as e:
        print(f"Sheet Initialization Error: {e}")


def update_google_sheet_matrix(candidates_data, config):
    """
    candidates_data: list of dicts with {name, points, growth, gap}
    Matrix Layout:
    Row 1: Time | Name A | "" | "" | Name B | "" | ""
    Row 2: ""   | Votes  | Growth | Gap | Votes | Growth | Gap
    """
    if not config.get("google_sheet", {}).get("enabled", False):
        return

    sheet_id = config["google_sheet"]["sheet_id"]
    service_acc_file = config["google_sheet"].get("service_account_file")

    if not service_acc_file or not os.path.exists(service_acc_file):
        print("Service account file not found.")
        return

    try:
        gc = gspread.service_account(filename=service_acc_file)
        sh = gc.open_by_key(sheet_id)
        worksheet = sh.sheet1  # Default to first sheet

        # 1. Read existing headers
        existing_data = worksheet.get_all_values()

        headers_row1 = []
        if len(existing_data) > 0:
            headers_row1 = existing_data[0]

        # Map Candidate Name to Column Index (Start Index of the block of 3)
        candidate_col_map = {}  # Name -> Index (0-based)

        # Parse Row 1 to find existing candidates
        for idx, col_val in enumerate(headers_row1):
            if idx > 0 and col_val.strip():
                candidate_col_map[col_val.strip()] = idx

        # Check if we need to add new candidates
        new_candidates = []
        for c in candidates_data:
            if c["name"] not in candidate_col_map:
                new_candidates.append(c["name"])

        # If new/first run, initialize or append headers
        if not headers_row1:
            # First run ever
            worksheet.update_cell(1, 1, "Time")
            worksheet.update_cell(2, 1, "")  # Empty under Time
            current_col = 2
            candidate_col_map = {}

            for name in [c["name"] for c in candidates_data]:
                # Add Block: Name | "" | ""
                worksheet.update_cell(1, current_col, name)
                candidate_col_map[name] = current_col - 1  # 0-based index for logic

                # Row 2: Votes | Growth | Gap
                worksheet.update_cell(2, current_col, "Votes")
                worksheet.update_cell(2, current_col + 1, "Growth")
                worksheet.update_cell(2, current_col + 2, "Gap")

                current_col += 3

        elif new_candidates:
            # Append new columns
            print(f"Adding new columns for: {new_candidates}")
            last_col = len(headers_row1)
            current_col = last_col + 1

            for name in new_candidates:
                worksheet.update_cell(1, current_col, name)
                candidate_col_map[name] = current_col - 1

                worksheet.update_cell(2, current_col, "Votes")
                worksheet.update_cell(2, current_col + 1, "Growth")
                worksheet.update_cell(2, current_col + 2, "Gap")

                # Merge Header: Row 1, Col X to Col X+2
                try:
                    worksheet.merge_cells(1, current_col, 1, current_col + 2)

                    # Simple A1 conversion for formatting
                    def get_col_letter(n):
                        string = ""
                        while n > 0:
                            n, remainder = divmod(n - 1, 26)
                            string = chr(65 + remainder) + string
                        return string

                    start_letter = get_col_letter(current_col)
                    end_letter = get_col_letter(current_col + 2)

                    # Format Header (Name)
                    worksheet.format(
                        f"{start_letter}1:{end_letter}1",
                        {
                            "textFormat": {"bold": True},
                            "horizontalAlignment": "CENTER",
                            "verticalAlignment": "MIDDLE",
                        },
                    )

                    # Format Sub-headers (Votes, Growth, Gap)
                    worksheet.format(
                        f"{start_letter}2:{end_letter}2",
                        {
                            "textFormat": {"bold": True, "italic": True},
                            "horizontalAlignment": "CENTER",
                        },
                    )

                    # Format Data Columns (Number Format: "# ##0")
                    worksheet.format(
                        f"{start_letter}3:{end_letter}1000",
                        {
                            "numberFormat": {
                                "type": "NUMBER",
                                "pattern": "# ##0",
                            }
                        },
                    )

                    # Freeze Panes (Rows 1-2, Col 1)
                    worksheet.freeze(rows=2, cols=1)

                except Exception as e:
                    print(f"Formatting Error for {name}: {e}")

                current_col += 3

        # 2. Prepare Data Row
        timestamp = datetime.now().strftime("%H:%M:%S %d/%m/%Y")

        max_col_needed = 1
        if candidate_col_map:
            max_col_needed = max([idx for idx in candidate_col_map.values()]) + 3

        row_data = [""] * max_col_needed
        row_data[0] = timestamp

        for c in candidates_data:
            name = c["name"]
            if name in candidate_col_map:
                idx = candidate_col_map[name]
                # Votes
                row_data[idx] = c["points"]
                # Growth
                row_data[idx + 1] = c["growth"]
                # Gap
                row_data[idx + 2] = c["gap"]

        # Append
        worksheet.append_row(row_data)
        print(f"Exported matrix row to Google Sheet.")

    except Exception as e:
        print(f"Google Sheet Error: {e}")
