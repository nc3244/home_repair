#!/usr/bin/env python3
"""One-time script: create and initialize the Google Sheet for home repair tracking.

Run this once after setting up your Google OAuth credentials.
It will open a browser window for authentication, then create the spreadsheet
and print the ID to add to your .env file.

Usage:
    python setup_sheet.py
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

REPAIRS_HEADERS = [
    "Record ID", "Date", "Property", "Category", "Description",
    "Vendor Name", "Vendor Phone", "Vendor Rating", "Cost",
    "Warranty", "Warranty Expiration", "Notes", "Receipt URL",
]

PROPERTIES_HEADERS = ["Property ID", "Nickname", "Address", "Notes"]

SAMPLE_PROPERTIES = [
    ["PROP-SAMPLE-0001", "My House", "123 Main St, Anytown, USA", "Primary residence"],
]

SAMPLE_REPAIRS = [
    [
        "REP-SAMPLE-0001", "2024-01-15", "My House", "HVAC",
        "Annual HVAC tune-up and filter replacement", "ABC Heating & Cooling",
        "555-0100", "5", "150", "No", "", "System running well", "",
    ],
]


def setup_sheet(credentials_file: str, token_file: str) -> str:
    try:
        import gspread
    except ImportError:
        print("Error: gspread is not installed. Run: pip install -e .")
        sys.exit(1)

    print("Authenticating with Google (a browser window will open)...")
    gc = gspread.oauth(
        credentials_filename=credentials_file,
        authorized_user_filename=token_file,
    )

    print("Creating 'Home Repair Tracker' spreadsheet...")
    sh = gc.create("Home Repair Tracker")

    # --- Repairs tab ---
    ws_repairs = sh.sheet1
    ws_repairs.update_title("Repairs")
    ws_repairs.append_row(REPAIRS_HEADERS)
    for row in SAMPLE_REPAIRS:
        ws_repairs.append_row(row)
    ws_repairs.format(
        "A1:M1",
        {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.18, "green": 0.46, "blue": 0.80},
        },
    )
    ws_repairs.freeze(rows=1)
    ws_repairs.set_basic_filter()

    # --- Properties tab ---
    ws_props = sh.add_worksheet(title="Properties", rows=100, cols=10)
    ws_props.append_row(PROPERTIES_HEADERS)
    for row in SAMPLE_PROPERTIES:
        ws_props.append_row(row)
    ws_props.format(
        "A1:D1",
        {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.18, "green": 0.65, "blue": 0.35},
        },
    )
    ws_props.freeze(rows=1)

    print(f"\nSpreadsheet created successfully!")
    print(f"  URL: {sh.url}")
    print(f"  ID:  {sh.id}")
    print()
    print("Add this to your .env file:")
    print(f"  GOOGLE_SPREADSHEET_ID={sh.id}")
    print()
    print("Sample data has been added so you can try queries right away.")
    print("Delete the SAMPLE rows when you're ready to use it for real.")

    return sh.id


def main() -> None:
    credentials_file = os.environ.get("GOOGLE_CREDENTIALS_FILE", "credentials.json")
    token_file = os.environ.get("GOOGLE_TOKEN_FILE", ".token.json")

    if not os.path.exists(credentials_file):
        print(f"Error: '{credentials_file}' not found.")
        print()
        print("You need to download OAuth2 credentials from Google Cloud Console.")
        print("See docs/SETUP.md for step-by-step instructions.")
        sys.exit(1)

    setup_sheet(credentials_file, token_file)


if __name__ == "__main__":
    main()
