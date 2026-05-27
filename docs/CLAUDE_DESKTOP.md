# Using with Claude Desktop

The MCP server can run as a tool server inside Claude Desktop, so you can use the repair tracker directly from the Claude app without the CLI.

## Prerequisites

- Claude Desktop installed (Mac or Windows)
- The project set up per [SETUP.md](SETUP.md) (credentials, sheet, .env)
- At least one successful run of `python setup_sheet.py` so `.token.json` exists

## Configuration

Open or create the Claude Desktop config file:

**Mac:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

Add the `home-repair` entry to `mcpServers`:

```json
{
  "mcpServers": {
    "home-repair": {
      "command": "/path/to/home_repair/.venv/bin/python",
      "args": ["-m", "mcp_server"],
      "cwd": "/path/to/home_repair",
      "env": {
        "GOOGLE_SPREADSHEET_ID": "your_spreadsheet_id",
        "GOOGLE_CREDENTIALS_FILE": "/path/to/home_repair/credentials.json",
        "GOOGLE_TOKEN_FILE": "/path/to/home_repair/.token.json"
      }
    }
  }
}
```

Replace `/path/to/home_repair` with the actual path on your machine.

**Note:** Use the Python inside your virtual environment (`.venv/bin/python`) so the MCP dependencies are available. The `ANTHROPIC_API_KEY` is not needed here — Claude Desktop provides its own model.

## Restart Claude Desktop

After saving the config, restart the Claude Desktop app. You should see a hammer icon indicating tools are available. The 10 repair tracker tools will appear when you click it.

## Usage

You can now talk to Claude naturally in Claude Desktop:

- "What repairs have I logged for the Scottsdale house?"
- "Log the AC repair from yesterday — $340, done by Desert Air, 4 stars."
- "How much have I spent on plumbing this year?"
- "Show me all vendors I've used and their ratings."

Claude will call the MCP tools transparently and confirm writes before executing them.

## Tip: Seeding the system prompt

Claude Desktop doesn't have a persistent system prompt by default. You can start your conversation with:

> "You are my home repair tracking assistant. My properties are [list them]. Always confirm before writing any records."

Or create a Project in Claude Desktop and add the assistant instructions there for persistence across conversations.
