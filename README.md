# Home Repair Tracker

A conversational AI agent that helps you track home repairs, maintenance, and vendor history across multiple properties. Talk to it naturally — it logs repairs, answers questions, spots patterns, and stores everything in your own Google Sheet.

## What it does

- **Log repairs** — describe work done in plain English; the agent extracts details and asks for anything missing
- **Query history** — "Who fixed the dishwasher in 2024 and were they any good?"
- **Analyze spending** — "How much did we spend on the Scottsdale house last year?"
- **Flag problems** — "Which systems have been repaired more than twice?"
- **Track vendors** — ratings, job counts, total spend per contractor
- **Always confirms before writing** — no surprise edits to your sheet

## Architecture

```
Web UI (app.py / Streamlit)
  └── Agent (agent/runner.py)          ← Anthropic SDK + conversation loop
        ├── Direct tool calls           ← Streamlit path (no subprocess)
        └── MCP Client (stdio)          ← CLI path
              └── MCP Server (mcp_server/)  ← FastMCP + 10 tools
                    └── Google Sheets API   ← gspread + OAuth2
```

Every layer is independent:
- The **Streamlit web UI** (`app.py`) is the recommended way to run the app
- The **CLI** (`cli.py`) is available if you prefer the terminal
- The **MCP server** works with Claude Desktop directly (no CLI or web UI needed)

---

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/nc3244/home_repair.git
cd home_repair
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

### 2. Get Google OAuth credentials

1. Go to [console.cloud.google.com](https://console.cloud.google.com) and open project **jovial-atlas-497622-u0**
2. Make sure both **Google Sheets API** and **Google Drive API** are enabled
3. APIs & Services → Credentials → download your OAuth 2.0 Client ID as **`credentials.json`**
4. Place `credentials.json` in the project root

> **One-time step for each machine.** The same `credentials.json` file works for all users.

### 3. Create the Google Sheet

Run this once (whoever owns the sheet runs it):

```bash
python setup_sheet.py
```

A browser opens for Google sign-in, creates the spreadsheet, and prints the ID. Copy it for the next step.

### 4. Configure environment

```bash
cp .env.example .env
# Fill in:
#   GOOGLE_SPREADSHEET_ID=<from step 3>
#   ANTHROPIC_API_KEY=<your key from console.anthropic.com>
```

### 5. Run the web UI

```bash
streamlit run app.py
```

Open **http://localhost:8501** in your browser.

Or use the terminal CLI instead:

```bash
python cli.py
```

---

## Sharing with another user

This app is designed for two people sharing one Google Sheet.

### One-time setup (sheet owner does this)

1. Open the spreadsheet in Google Drive
2. Share → add your friend's Google email → **Editor** access

### Your friend's setup

They clone the repo and follow the same steps 1–5 above, using:
- The same `credentials.json` you provide them
- The same `GOOGLE_SPREADSHEET_ID` in their `.env`
- Their own `ANTHROPIC_API_KEY`

On first run, a browser window opens for them to sign in with their Google account. After that, a `.token.json` is saved locally and they won't need to sign in again.

Both of you read and write the same spreadsheet, so changes are visible to both immediately.

---

## Should I publish the OAuth app?

**Yes — publish it.** Here's why:

| | Test mode (current) | Published (recommended) |
|---|---|---|
| Who can sign in | Only pre-approved test users | Any Google account |
| Token expiry | **Every 7 days** — re-auth required weekly | Indefinite refresh |
| Warning on sign-in | None | "App not verified" — click Advanced → Continue |
| Google review required | No | No (for personal/restricted use) |

The 7-day expiry in test mode is the main pain point — you and your friend will need to delete `.token.json` and re-authenticate every week. Publishing eliminates that.

**How to publish:**
1. Go to [console.cloud.google.com](https://console.cloud.google.com) → APIs & Services → **OAuth consent screen**
2. Click **Publish App** (or "Push to production")
3. Confirm — no Google review needed for a private app

On their first sign-in after publishing, users will see: *"Google hasn't verified this app."* Click **Advanced** → **Go to Home-repair (unsafe)** → Allow. That's a one-time step.

Your `credentials.json` file still controls who can run the app — so even though it's "published," it stays private as long as you don't share that file publicly.

---

## Example conversations

```
You: What properties are we tracking?
Assistant: You have 2 properties: the Phoenix house (123 Oak Ave) and Scottsdale (456 Desert Rd).

You: Log a repair — the HVAC at the Phoenix house was serviced yesterday by Desert Air, cost $280.
Assistant: I'll log:
  - Property: Phoenix house
  - Date: 2026-05-26
  - Category: HVAC
  - Description: HVAC serviced
  - Vendor: Desert Air
  - Cost: $280
Shall I add this?

You: Yes
Assistant: Done — logged as REP-20260526-K3P7.

You: How much have we spent on HVAC across both houses?
Assistant: Looking at all HVAC records... you've spent $2,340 total on HVAC:
  - Phoenix house: $1,580 (7 records)
  - Scottsdale: $760 (3 records)

You: Flag any recurring issues
Assistant: Found 2 recurring issues:
  - HVAC / Phoenix house — repaired 7 times, $1,580 total (2021–2026)
  - Plumbing / Scottsdale — repaired 3 times, $940 total (2022–2026)
  That HVAC system at the Phoenix house is worth watching closely.
```

---

## Using with Claude Desktop

Add the MCP server to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "home-repair": {
      "command": "/path/to/home_repair/.venv/bin/python",
      "args": ["-m", "mcp_server"],
      "cwd": "/path/to/home_repair",
      "env": {
        "GOOGLE_SPREADSHEET_ID": "your_id_here",
        "GOOGLE_CREDENTIALS_FILE": "/path/to/home_repair/credentials.json",
        "GOOGLE_TOKEN_FILE": "/path/to/home_repair/.token.json"
      }
    }
  }
}
```

Restart Claude Desktop — the 10 repair tracker tools will appear automatically.

See [docs/CLAUDE_DESKTOP.md](docs/CLAUDE_DESKTOP.md) for details.

---

## Data model

**Repairs sheet**

| Column | Field | Example |
|--------|-------|---------|
| A | Record ID | REP-20240519-AB12 |
| B | Date | 2024-05-19 |
| C | Property | Scottsdale |
| D | Category | Plumbing |
| E | Description | Fixed leaking kitchen faucet |
| F | Vendor Name | City Plumbing Co. |
| G | Vendor Phone | 555-0123 |
| H | Vendor Rating | 4 |
| I | Cost | 320 |
| J | Warranty | No |
| K | Warranty Expiration | |
| L | Notes | Used thread tape on valve |
| M | Receipt URL | |

**Properties sheet**

| Column | Field | Example |
|--------|-------|---------|
| A | Property ID | PROP-20240101-XY99 |
| B | Nickname | Scottsdale |
| C | Address | 456 Desert Rd, Scottsdale, AZ 85001 |
| D | Notes | HOA contact: 555-9999 |

---

## MCP tools

| Tool | Description |
|------|-------------|
| `add_repair` | Log a new repair or maintenance record |
| `update_repair` | Edit fields on an existing record |
| `delete_repair` | Permanently remove a record |
| `get_repair` | Fetch a single record by ID |
| `query_repairs` | Filter records by property, date, vendor, category, cost |
| `add_property` | Add a new property |
| `get_properties` | List all tracked properties |
| `summarize_spending` | Total and by-category spend for a property/year |
| `find_recurring_issues` | Systems repaired multiple times |
| `list_vendors` | All vendors with job counts, ratings, and spend |

---

## Project structure

```
home_repair/
├── app.py                  # Streamlit web UI (recommended)
├── cli.py                  # Terminal chat interface
├── setup_sheet.py          # One-time Google Sheet initialization
├── pyproject.toml
├── .env.example
├── mcp_server/
│   ├── server.py           # FastMCP server with all 10 tools
│   ├── sheets.py           # Google Sheets client (CRUD + analytics)
│   ├── models.py           # RepairRecord and Property dataclasses
│   ├── __init__.py
│   └── __main__.py         # python -m mcp_server
├── agent/
│   ├── runner.py           # CLI conversation loop (Claude + MCP client)
│   ├── prompts.py          # System prompt
│   └── __init__.py
└── docs/
    ├── SETUP.md
    └── CLAUDE_DESKTOP.md
```

## Requirements

- Python 3.11+
- An Anthropic API key (from [console.anthropic.com](https://console.anthropic.com))
- A Google Cloud project with Sheets API and Drive API enabled
- OAuth2 credentials (`credentials.json`)
