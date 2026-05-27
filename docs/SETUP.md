# Setup Guide

## Prerequisites

- Python 3.11 or later
- A Google account (for the spreadsheet)
- An Anthropic API key from [console.anthropic.com](https://console.anthropic.com)

---

## Step 1 — Install dependencies

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .
```

---

## Step 2 — Create Google Cloud credentials

You need an OAuth 2.0 client so the app can read/write your Google Sheet.

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and create a new project (or use an existing one).

2. Enable the **Google Sheets API**:
   - In the left sidebar: APIs & Services → Library
   - Search for "Google Sheets API" → Enable

3. Create an OAuth 2.0 Client ID:
   - APIs & Services → Credentials → Create Credentials → OAuth 2.0 Client ID
   - Application type: **Desktop app**
   - Name: anything (e.g. "Home Repair Tracker")
   - Click Create

4. Download the credentials:
   - Click the download icon next to your new client ID
   - Save the file as **`credentials.json`** in the root of this project

5. If this is a new project, configure the OAuth consent screen:
   - APIs & Services → OAuth consent screen
   - User Type: External (or Internal if you have Google Workspace)
   - Fill in App name and your email
   - Add your email as a test user
   - Scopes: you don't need to add any manually

---

## Step 3 — Create the Google Sheet

```bash
python setup_sheet.py
```

This will:
1. Open a browser window — sign in and grant access
2. Create a spreadsheet called "Home Repair Tracker" in your Google Drive
3. Create two tabs: **Repairs** and **Properties** with headers and sample data
4. Print the spreadsheet ID

Copy the spreadsheet ID for the next step.

---

## Step 4 — Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```
GOOGLE_SPREADSHEET_ID=<paste the ID from step 3>
ANTHROPIC_API_KEY=<your key from console.anthropic.com>
```

The other variables have sensible defaults; you don't need to change them.

---

## Step 5 — Run the tracker

```bash
python cli.py
```

You should see:

```
╭─────────────────────────────────────────╮
│ Home Repair Tracker                     │
│ Claude + Google Sheets via MCP          │
│ Today: 2024-05-27                       │
│ Type exit or press Ctrl+C to quit.      │
╰─────────────────────────────────────────╯

MCP server ready — 10 tools available.

You:
```

---

## Troubleshooting

**`credentials.json` not found**
Make sure the file is in the project root (same directory as `cli.py`).

**Browser doesn't open / auth fails**
Run `python setup_sheet.py` directly; it will trigger the OAuth flow.
The token is saved to `.token.json` and reused on subsequent runs.

**`GOOGLE_SPREADSHEET_ID is not set`**
Make sure you've created a `.env` file (not just `.env.example`) and that it has the ID.

**`gspread.exceptions.SpreadsheetNotFound`**
Double-check the spreadsheet ID in `.env`. You can also open the spreadsheet URL and copy the ID from it: `https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/edit`.

**`anthropic.AuthenticationError`**
Check that `ANTHROPIC_API_KEY` in `.env` is correct and has not expired.
