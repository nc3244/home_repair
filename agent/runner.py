"""Conversational agent: connects to the MCP server and drives Claude."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import date
from typing import Any

import anthropic
from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

load_dotenv()

console = Console()


def _server_params() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "mcp_server"],
        env=dict(os.environ),  # inherit .env variables loaded above
    )


def _to_claude_tools(mcp_tools) -> list[dict]:
    return [
        {
            "name": t.name,
            "description": t.description or "",
            "input_schema": t.inputSchema,
        }
        for t in mcp_tools
    ]


async def run_chat() -> None:
    from .prompts import SYSTEM_PROMPT

    model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")
    client = anthropic.Anthropic()
    today = date.today().isoformat()

    console.print(
        Panel.fit(
            "[bold green]Home Repair Tracker[/bold green]\n"
            "[dim]Claude + Google Sheets via MCP[/dim]\n\n"
            f"[dim]Today: {today}[/dim]\n\n"
            "Type [bold]exit[/bold] or press Ctrl+C to quit.",
            border_style="green",
        )
    )
    console.print()

    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            claude_tools = _to_claude_tools(tools_result.tools)

            console.print(
                f"[dim]MCP server ready — {len(claude_tools)} tools available.[/dim]\n"
            )

            # Inject today's date into the system prompt so relative dates work
            system = SYSTEM_PROMPT + f"\n\nToday's date: {today}"

            messages: list[dict[str, Any]] = []

            while True:
                # --- get user input ---
                try:
                    user_input = Prompt.ask("[bold cyan]You[/bold cyan]").strip()
                except (KeyboardInterrupt, EOFError):
                    console.print("\n[dim]Goodbye![/dim]")
                    break

                if not user_input or user_input.lower() in ("exit", "quit", "bye"):
                    console.print("[dim]Goodbye![/dim]")
                    break

                messages.append({"role": "user", "content": user_input})

                # --- agentic tool loop ---
                while True:
                    response = client.messages.create(
                        model=model,
                        max_tokens=4096,
                        system=system,
                        tools=claude_tools,
                        messages=messages,
                    )

                    if response.stop_reason == "end_turn":
                        text = next(
                            (b.text for b in response.content if hasattr(b, "text")),
                            "",
                        )
                        messages.append({"role": "assistant", "content": response.content})
                        console.print()
                        console.print(Markdown(f"**Assistant:** {text}"))
                        console.print()
                        break

                    elif response.stop_reason == "tool_use":
                        messages.append({"role": "assistant", "content": response.content})

                        # Show text fragments (e.g. thinking out loud before tool call)
                        for block in response.content:
                            if hasattr(block, "text") and block.text:
                                console.print(f"[italic dim]{block.text}[/italic dim]")

                        tool_results: list[dict] = []
                        for block in response.content:
                            if block.type != "tool_use":
                                continue

                            console.print(
                                f"[dim]  ↳ {block.name}("
                                f"{json.dumps(block.input, separators=(',', ':'))})[/dim]"
                            )

                            try:
                                result = await session.call_tool(block.name, block.input)
                                result_text = (
                                    result.content[0].text if result.content else "{}"
                                )
                            except Exception as exc:
                                result_text = json.dumps({"error": str(exc)})

                            tool_results.append({
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result_text,
                            })

                        messages.append({"role": "user", "content": tool_results})

                    else:
                        # Unexpected stop reason — break inner loop
                        console.print(
                            f"[yellow]Unexpected stop reason: {response.stop_reason}[/yellow]"
                        )
                        break
