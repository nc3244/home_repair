"""Streamlit web UI for the Home Repair Tracker."""
from __future__ import annotations

import json
import os
from datetime import date

import anthropic
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from agent.prompts import SYSTEM_PROMPT
from mcp_server.models import Property, RepairRecord
from mcp_server.sheets import SheetsClient

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Home Repair Tracker",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
/* Tighten up chat bubbles */
.stChatMessage { border-radius: 12px; margin-bottom: 4px; }
/* Smaller tool-call labels */
[data-testid="stStatusWidget"] { font-size: 0.82rem; }
</style>
""", unsafe_allow_html=True)


# ── Google Sheets client (one per app lifetime) ───────────────────────────────
@st.cache_resource
def _client() -> SheetsClient:
    return SheetsClient(
        spreadsheet_id=os.environ.get("GOOGLE_SPREADSHEET_ID", ""),
        credentials_file=os.environ.get("GOOGLE_CREDENTIALS_FILE", "credentials.json"),
        token_file=os.environ.get("GOOGLE_TOKEN_FILE", ".token.json"),
    )


# ── Tool schemas for Claude ───────────────────────────────────────────────────
TOOLS: list[dict] = [
    {
        "name": "add_repair",
        "description": "Add a new repair or maintenance record. Call ONLY after user confirms.",
        "input_schema": {
            "type": "object",
            "required": ["date", "property_nickname", "category", "description"],
            "properties": {
                "date": {"type": "string", "description": "Date YYYY-MM-DD"},
                "property_nickname": {"type": "string"},
                "category": {"type": "string"},
                "description": {"type": "string"},
                "vendor_name": {"type": "string"},
                "vendor_phone": {"type": "string"},
                "vendor_rating": {"type": "string", "description": "1-5"},
                "cost": {"type": "string", "description": "Plain number e.g. '450'"},
                "warranty": {"type": "string", "description": "Yes or No"},
                "warranty_expiration": {"type": "string"},
                "notes": {"type": "string"},
                "receipt_url": {"type": "string"},
            },
        },
    },
    {
        "name": "update_repair",
        "description": "Update fields on an existing repair. Call ONLY after user confirms.",
        "input_schema": {
            "type": "object",
            "required": ["record_id"],
            "properties": {
                "record_id": {"type": "string"},
                "date": {"type": "string"},
                "property_nickname": {"type": "string"},
                "category": {"type": "string"},
                "description": {"type": "string"},
                "vendor_name": {"type": "string"},
                "vendor_phone": {"type": "string"},
                "vendor_rating": {"type": "string"},
                "cost": {"type": "string"},
                "warranty": {"type": "string"},
                "warranty_expiration": {"type": "string"},
                "notes": {"type": "string"},
                "receipt_url": {"type": "string"},
            },
        },
    },
    {
        "name": "delete_repair",
        "description": "Permanently delete a repair. Call ONLY after explicit user confirmation.",
        "input_schema": {
            "type": "object",
            "required": ["record_id"],
            "properties": {"record_id": {"type": "string"}},
        },
    },
    {
        "name": "get_repair",
        "description": "Retrieve a single repair record by its ID.",
        "input_schema": {
            "type": "object",
            "required": ["record_id"],
            "properties": {"record_id": {"type": "string"}},
        },
    },
    {
        "name": "query_repairs",
        "description": "Query repairs with optional filters. Omit a filter to match all.",
        "input_schema": {
            "type": "object",
            "properties": {
                "property_nickname": {"type": "string"},
                "date_from": {"type": "string"},
                "date_to": {"type": "string"},
                "vendor": {"type": "string"},
                "category": {"type": "string"},
                "min_cost": {"type": "number"},
                "max_cost": {"type": "number"},
            },
        },
    },
    {
        "name": "add_property",
        "description": "Add a new property. Call ONLY after user confirms.",
        "input_schema": {
            "type": "object",
            "required": ["nickname", "address"],
            "properties": {
                "nickname": {"type": "string"},
                "address": {"type": "string"},
                "notes": {"type": "string"},
            },
        },
    },
    {
        "name": "get_properties",
        "description": "Get all tracked properties.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "summarize_spending",
        "description": "Summarize total spending broken down by category and property.",
        "input_schema": {
            "type": "object",
            "properties": {
                "property_nickname": {"type": "string"},
                "year": {"type": "integer"},
            },
        },
    },
    {
        "name": "find_recurring_issues",
        "description": "Find systems or categories repaired multiple times.",
        "input_schema": {
            "type": "object",
            "properties": {
                "property_nickname": {"type": "string"},
                "min_occurrences": {"type": "integer"},
            },
        },
    },
    {
        "name": "list_vendors",
        "description": "List all vendors with job counts, ratings, and total spend.",
        "input_schema": {
            "type": "object",
            "properties": {"property_nickname": {"type": "string"}},
        },
    },
]


# ── Tool execution ────────────────────────────────────────────────────────────
def _run_tool(name: str, inputs: dict) -> str:
    sc = _client()
    try:
        if name == "add_repair":
            rec = RepairRecord.new(**inputs)
            sc.add_repair(rec)
            return json.dumps({"success": True, "record_id": rec.record_id,
                               "message": f"Logged as {rec.record_id}"})

        elif name == "update_repair":
            rid = inputs.get("record_id", "")
            updates = {k: v for k, v in inputs.items() if k != "record_id" and v is not None}
            rec = sc.update_repair(rid, updates)
            if rec is None:
                return json.dumps({"error": f"{rid} not found"})
            return json.dumps({"success": True, "updated": rec.to_dict()})

        elif name == "delete_repair":
            ok = sc.delete_repair(inputs["record_id"])
            return json.dumps({"success": ok,
                               "message": f"Deleted {inputs['record_id']}" if ok else "Not found"})

        elif name == "get_repair":
            rec = sc.get_repair(inputs["record_id"])
            return json.dumps(rec.to_dict() if rec else {"error": "not found"})

        elif name == "query_repairs":
            repairs = sc.query_repairs(**inputs)
            return json.dumps({"count": len(repairs),
                               "repairs": [r.to_dict() for r in repairs]})

        elif name == "add_property":
            prop = Property.new(**inputs)
            sc.add_property(prop)
            return json.dumps({"success": True, "property_id": prop.property_id})

        elif name == "get_properties":
            props = sc.get_all_properties()
            return json.dumps({"count": len(props),
                               "properties": [p.to_dict() for p in props]})

        elif name == "summarize_spending":
            return json.dumps(sc.spending_summary(**inputs))

        elif name == "find_recurring_issues":
            issues = sc.find_recurring_issues(**inputs)
            return json.dumps({"count": len(issues), "recurring_issues": issues})

        elif name == "list_vendors":
            vendors = sc.list_vendors(**inputs)
            return json.dumps({"count": len(vendors), "vendors": vendors})

        else:
            return json.dumps({"error": f"Unknown tool: {name}"})

    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ── Session state ─────────────────────────────────────────────────────────────
if "display_msgs" not in st.session_state:
    # Simple list of {"role": str, "content": str} for rendering history
    st.session_state.display_msgs: list[dict] = []

if "api_msgs" not in st.session_state:
    # Full API-format messages (includes tool call/result blocks)
    st.session_state.api_msgs: list[dict] = []

if "claude" not in st.session_state:
    st.session_state.claude = anthropic.Anthropic()


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("Home Repair Tracker")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Refresh", use_container_width=True):
            st.cache_resource.clear()
            st.rerun()
    with col2:
        if st.button("Clear chat", use_container_width=True):
            st.session_state.display_msgs = []
            st.session_state.api_msgs = []
            st.rerun()

    st.divider()

    try:
        sc = _client()
        props = sc.get_all_properties()

        st.subheader(f"Properties ({len(props)})")
        for p in props:
            st.write(f"**{p.nickname}**")
            st.caption(p.address)
        if not props:
            st.caption("No properties yet — ask me to add one.")

        st.divider()

        all_repairs = sc.get_all_repairs()
        summary = sc.spending_summary()

        st.subheader("Overview")
        m1, m2 = st.columns(2)
        m1.metric("Repairs", len(all_repairs))
        m2.metric("Total spend", f"${summary['total']:,.0f}")

    except Exception as err:
        st.warning(f"Could not load data: {err}")

    st.divider()
    st.caption("Data stored in Google Sheets")


# ── Main chat area ─────────────────────────────────────────────────────────────
st.header("Home Repair Assistant")

# Welcome message shown when conversation is empty
if not st.session_state.display_msgs:
    with st.chat_message("assistant"):
        st.markdown(
            "Hello! I can help you **log repairs**, **look up history**, "
            "**analyze spending**, and **spot recurring issues** across your properties.\n\n"
            "Try asking:\n"
            "- *\"What properties am I tracking?\"*\n"
            "- *\"Log a repair — HVAC at the Phoenix house, cost \\$280, done today\"*\n"
            "- *\"How much did I spend last year?\"*"
        )

# Render conversation history
for msg in st.session_state.display_msgs:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# ── Chat input ────────────────────────────────────────────────────────────────
if user_input := st.chat_input("Ask about repairs, log work, or analyze spending…"):
    with st.chat_message("user"):
        st.markdown(user_input)

    st.session_state.display_msgs.append({"role": "user", "content": user_input})
    st.session_state.api_msgs.append({"role": "user", "content": user_input})

    today = date.today().isoformat()
    system = SYSTEM_PROMPT + f"\n\nToday's date: {today}"
    model = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-6")

    with st.chat_message("assistant"):
        # Agentic tool loop — runs until Claude stops calling tools
        while True:
            response = st.session_state.claude.messages.create(
                model=model,
                max_tokens=4096,
                system=system,
                tools=TOOLS,
                messages=st.session_state.api_msgs,
            )

            if response.stop_reason == "end_turn":
                text = next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )
                st.session_state.api_msgs.append(
                    {"role": "assistant", "content": response.content}
                )
                st.session_state.display_msgs.append(
                    {"role": "assistant", "content": text}
                )
                st.markdown(text)
                break

            elif response.stop_reason == "tool_use":
                # Show any text Claude emitted before the tool call
                for block in response.content:
                    if hasattr(block, "text") and block.text:
                        st.markdown(block.text)

                st.session_state.api_msgs.append(
                    {"role": "assistant", "content": response.content}
                )

                # Execute each tool and collect results
                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    with st.status(f"Using tool: **{block.name}**", expanded=False):
                        st.caption("Input")
                        st.json(block.input)
                        result_str = _run_tool(block.name, block.input)
                        result_data = json.loads(result_str)
                        st.caption("Result")
                        st.json(result_data)

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    })

                st.session_state.api_msgs.append(
                    {"role": "user", "content": tool_results}
                )

            else:
                break
