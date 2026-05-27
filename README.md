# Home Repair Tracker

A conversational AI agent that helps you track home repairs, maintenance, and vendor history across multiple properties. Talk to it naturally — it logs repairs, answers questions, spots patterns, and stores everything in your own Google Sheet.

## What it does

- **Log repairs** — describe work done in plain English, the agent extracts details and asks for anything missing
- **Query history** — "Who fixed the dishwasher in 2024 and were they any good?"
- **Analyze spending** — "How much did we spend on the Scottsdale house last year?"
- **Flag problems** — "Which systems have been repaired more than twice?"
- **Track vendors** — ratings, job counts, total spend per contractor
- **Always confirms before writing** — no surprise edits to your sheet

## Architecture

```
CLI (cli.py)
  └── Agent (agent/runner.py)          ← Anthropic SDK + conversation loop
        └── MCP Client (stdio)
              └── MCP Server (mcp_server/)  ← FastMCP + 10 tools
                    └── Google Sheets API   ← gspread + OAuth2
```

Every layer is independent:
- The **MCP server** can be used with Claude Desktop directly (no CLI needed)
- The **agent runner** can be embedded in any frontend (web, desktop, Slack bot)
- The **sheets client** is a plain Python class you can use without MCP

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/nc3244/home_repair.git
cd home_repair
python -m venv .venv && source .venv/bin/activate
pip install -e .
```

### 2. Set up Google credentials

See [docs/SETUP.md](docs/SETUP.md) for the full walkthrough. Short version:

1. Create a Google Cloud project and enable the Sheets API
2. Create an OAuth 2.0 Client ID (Desktop app), download `credentials.json`
3. Place `credentials.json` in the project root

### 3. Create the Google Sheet

```bash
python setup_sheet.py
```

This opens a browser for Google auth, creates the spreadsheet, and prints the ID.

### 4. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in:
#   GOOGLE_SPREADSHEET_ID=<from step 3>
#   ANTHROPIC_API_KEY=<your key from console.anthropic.com>
```

### 5. Chat

```bash
python cli.py
```

## Example conversations

```
You: What properties are we tracking?
Assistant: You have 2 properties: the Phoenix house (123 Oak Ave) and Scottsdale (456 Desert Rd).

You: Log a repair — the HVAC at the Phoenix house was serviced yesterday by Desert Air, cost $280.
Assistant: I'll log:
  - Property: Phoenix house
  - Date: 2024-05-26
  - Category: HVAC
  - Description: HVAC serviced
  - Vendor: Desert Air
  - Cost: $280
Shall I add this?

You: Yes
Assistant: Done — logged as REP-20240526-K3P7.

You: How much have we spent on HVAC across both houses?
Assistant: Looking at all HVAC records... you've spent $2,340 total on HVAC:
  - Phoenix house: $1,580 (7 records)
  - Scottsdale: $760 (3 records)

You: Flag any recurring issues
Assistant: Found 2 recurring issues:
  - HVAC / Phoenix house — repaired 7 times, $1,580 total (2021–2024)
  - Plumbing / Scottsdale — repaired 3 times, $940 total (2022–2024)
  That HVAC system at the Phoenix house is worth watching closely.
```

## Using with Claude Desktop

Add the MCP server to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "home-repair": {
      "command": "python",
      "args": ["-m", "mcp_server"],
      "cwd": "/path/to/home_repair",
      "env": {
        "GOOGLE_SPREADSHEET_ID": "your_id_here",
        "ANTHROPIC_API_KEY": "sk-...",
        "GOOGLE_CREDENTIALS_FILE": "/path/to/home_repair/credentials.json",
        "GOOGLE_TOKEN_FILE": "/path/to/home_repair/.token.json"
      }
    }
  }
}
```

Then restart Claude Desktop — you'll see the repair tracker tools available.

See [docs/CLAUDE_DESKTOP.md](docs/CLAUDE_DESKTOP.md) for details.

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

## Project structure

```
home_repair/
├── cli.py                  # Entry point: python cli.py
├── setup_sheet.py          # One-time sheet initialization
├── pyproject.toml
├── .env.example
├── mcp_server/
│   ├── server.py           # FastMCP server with all 10 tools
│   ├── sheets.py           # Google Sheets client (CRUD + analytics)
│   ├── models.py           # RepairRecord and Property dataclasses
│   ├── __init__.py
│   └── __main__.py         # python -m mcp_server
├── agent/
│   ├── runner.py           # Conversation loop (Claude + MCP client)
│   ├── prompts.py          # System prompt
│   └── __init__.py
└── docs/
    ├── SETUP.md
    └── CLAUDE_DESKTOP.md
```

## Requirements

- Python 3.11+
- An Anthropic API key
- A Google Cloud project with the Sheets API enabled
- OAuth2 credentials (`credentials.json`)
