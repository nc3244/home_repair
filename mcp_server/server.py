"""MCP server exposing home repair tracker tools over Google Sheets."""
from __future__ import annotations

import json
import os
from typing import Annotated, Optional

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from .models import Property, RepairRecord
from .sheets import SheetsClient

load_dotenv()

mcp = FastMCP(
    "Home Repair Tracker",
    instructions=(
        "Tools for logging, querying, and analyzing home repair records "
        "stored in Google Sheets. Always confirm with the user before calling "
        "any write tool (add_repair, update_repair, delete_repair, add_property)."
    ),
)

_client: Optional[SheetsClient] = None


def _get_client() -> SheetsClient:
    global _client
    if _client is None:
        spreadsheet_id = os.environ.get("GOOGLE_SPREADSHEET_ID", "")
        if not spreadsheet_id:
            raise ValueError(
                "GOOGLE_SPREADSHEET_ID is not set. "
                "Run setup_sheet.py first, then add it to your .env file."
            )
        _client = SheetsClient(
            spreadsheet_id=spreadsheet_id,
            credentials_file=os.environ.get("GOOGLE_CREDENTIALS_FILE", "credentials.json"),
            token_file=os.environ.get("GOOGLE_TOKEN_FILE", ".token.json"),
        )
    return _client


# ---------------------------------------------------------------------------
# Write tools
# ---------------------------------------------------------------------------

@mcp.tool()
def add_repair(
    date: Annotated[str, "Date of repair in YYYY-MM-DD format"],
    property_nickname: Annotated[str, "Short property name (e.g. 'Phoenix house', 'Scottsdale')"],
    category: Annotated[str, "System/category (e.g. 'HVAC', 'Plumbing', 'Appliance - Water Heater')"],
    description: Annotated[str, "What was repaired, replaced, or maintained"],
    vendor_name: Annotated[str, "Name of contractor or vendor"] = "",
    vendor_phone: Annotated[str, "Vendor phone number"] = "",
    vendor_rating: Annotated[str, "Vendor rating 1–5 (5 = excellent)"] = "",
    cost: Annotated[str, "Total cost in dollars as a plain number, e.g. '450' or '1800.00'"] = "",
    warranty: Annotated[str, "Is there a warranty? 'Yes' or 'No'"] = "No",
    warranty_expiration: Annotated[str, "Warranty expiration date YYYY-MM-DD or plain text description"] = "",
    notes: Annotated[str, "Additional notes, follow-up info, or context"] = "",
    receipt_url: Annotated[str, "URL or file path to receipt or invoice"] = "",
) -> str:
    """Add a new repair or maintenance record to the tracker.
    Call this tool ONLY after the user has explicitly confirmed the details.
    """
    try:
        record = RepairRecord.new(
            date=date,
            property_nickname=property_nickname,
            category=category,
            description=description,
            vendor_name=vendor_name,
            vendor_phone=vendor_phone,
            vendor_rating=vendor_rating,
            cost=cost,
            warranty=warranty,
            warranty_expiration=warranty_expiration,
            notes=notes,
            receipt_url=receipt_url,
        )
        _get_client().add_repair(record)
        return json.dumps({
            "success": True,
            "record_id": record.record_id,
            "message": f"Repair logged with ID {record.record_id}.",
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": str(exc)})


@mcp.tool()
def update_repair(
    record_id: Annotated[str, "Record ID to update (e.g. REP-20240520-AB12)"],
    date: Annotated[Optional[str], "New date (YYYY-MM-DD)"] = None,
    property_nickname: Annotated[Optional[str], "New property nickname"] = None,
    category: Annotated[Optional[str], "New category"] = None,
    description: Annotated[Optional[str], "New description"] = None,
    vendor_name: Annotated[Optional[str], "New or corrected vendor name"] = None,
    vendor_phone: Annotated[Optional[str], "New vendor phone"] = None,
    vendor_rating: Annotated[Optional[str], "New vendor rating (1–5)"] = None,
    cost: Annotated[Optional[str], "New cost as plain number"] = None,
    warranty: Annotated[Optional[str], "New warranty status: 'Yes' or 'No'"] = None,
    warranty_expiration: Annotated[Optional[str], "New warranty expiration"] = None,
    notes: Annotated[Optional[str], "New notes (replaces existing notes)"] = None,
    receipt_url: Annotated[Optional[str], "New receipt URL"] = None,
) -> str:
    """Update one or more fields of an existing repair record.
    Call this tool ONLY after the user has confirmed what to change.
    """
    try:
        updates = {
            k: v for k, v in {
                "date": date,
                "property_nickname": property_nickname,
                "category": category,
                "description": description,
                "vendor_name": vendor_name,
                "vendor_phone": vendor_phone,
                "vendor_rating": vendor_rating,
                "cost": cost,
                "warranty": warranty,
                "warranty_expiration": warranty_expiration,
                "notes": notes,
                "receipt_url": receipt_url,
            }.items()
            if v is not None
        }
        if not updates:
            return json.dumps({"error": "No fields to update were provided."})
        record = _get_client().update_repair(record_id, updates)
        if record is None:
            return json.dumps({"error": f"Record {record_id} not found."})
        return json.dumps({
            "success": True,
            "updated_record": record.to_dict(),
            "fields_updated": list(updates.keys()),
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": str(exc)})


@mcp.tool()
def delete_repair(
    record_id: Annotated[str, "Record ID to permanently delete"],
) -> str:
    """Permanently delete a repair record.
    Call this tool ONLY after the user has explicitly said yes to deletion.
    """
    try:
        success = _get_client().delete_repair(record_id)
        if not success:
            return json.dumps({"success": False, "error": f"Record {record_id} not found."})
        return json.dumps({
            "success": True,
            "message": f"Record {record_id} has been permanently deleted.",
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": str(exc)})


@mcp.tool()
def add_property(
    nickname: Annotated[str, "Short name used in conversation (e.g. 'Phoenix house', 'Scottsdale')"],
    address: Annotated[str, "Full street address of the property"],
    notes: Annotated[str, "Standing notes: appliance models, HOA info, quirks, etc."] = "",
) -> str:
    """Add a new property to the tracker.
    Call this tool ONLY after the user has confirmed the details.
    """
    try:
        prop = Property.new(nickname=nickname, address=address, notes=notes)
        _get_client().add_property(prop)
        return json.dumps({
            "success": True,
            "property_id": prop.property_id,
            "message": f"Property '{nickname}' added with ID {prop.property_id}.",
        })
    except Exception as exc:
        return json.dumps({"success": False, "error": str(exc)})


# ---------------------------------------------------------------------------
# Read / query tools
# ---------------------------------------------------------------------------

@mcp.tool()
def get_properties() -> str:
    """Return all tracked properties with their nicknames and addresses.
    Call this early in a session to resolve property references.
    """
    try:
        props = _get_client().get_all_properties()
        return json.dumps({
            "count": len(props),
            "properties": [p.to_dict() for p in props],
        })
    except Exception as exc:
        return json.dumps({"error": str(exc)})


@mcp.tool()
def get_repair(
    record_id: Annotated[str, "Repair record ID to retrieve"],
) -> str:
    """Get a single repair record by its ID."""
    try:
        record = _get_client().get_repair(record_id)
        if record is None:
            return json.dumps({"error": f"Record {record_id} not found."})
        return json.dumps(record.to_dict())
    except Exception as exc:
        return json.dumps({"error": str(exc)})


@mcp.tool()
def query_repairs(
    property_nickname: Annotated[Optional[str], "Filter by property name (partial match, case-insensitive)"] = None,
    date_from: Annotated[Optional[str], "Start of date range YYYY-MM-DD (inclusive)"] = None,
    date_to: Annotated[Optional[str], "End of date range YYYY-MM-DD (inclusive)"] = None,
    vendor: Annotated[Optional[str], "Filter by vendor name (partial match)"] = None,
    category: Annotated[Optional[str], "Filter by category (partial match, e.g. 'HVAC' or 'Plumbing')"] = None,
    min_cost: Annotated[Optional[float], "Minimum cost in dollars"] = None,
    max_cost: Annotated[Optional[float], "Maximum cost in dollars"] = None,
) -> str:
    """Query repair records with optional filters. Omit a filter to match all values.
    Returns the list of matching records as JSON.
    """
    try:
        repairs = _get_client().query_repairs(
            property_nickname=property_nickname,
            date_from=date_from,
            date_to=date_to,
            vendor=vendor,
            category=category,
            min_cost=min_cost,
            max_cost=max_cost,
        )
        return json.dumps({
            "count": len(repairs),
            "repairs": [r.to_dict() for r in repairs],
        })
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ---------------------------------------------------------------------------
# Analytics tools
# ---------------------------------------------------------------------------

@mcp.tool()
def summarize_spending(
    property_nickname: Annotated[Optional[str], "Filter by property (omit for all properties)"] = None,
    year: Annotated[Optional[int], "Filter by year e.g. 2024 (omit for all time)"] = None,
) -> str:
    """Summarize total spending broken down by category and property.
    Great for answering 'how much did we spend on X last year?'
    """
    try:
        summary = _get_client().spending_summary(
            property_nickname=property_nickname,
            year=year,
        )
        return json.dumps(summary)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


@mcp.tool()
def find_recurring_issues(
    property_nickname: Annotated[Optional[str], "Filter by property (omit for all)"] = None,
    min_occurrences: Annotated[int, "Minimum number of repairs to flag as recurring (default 2)"] = 2,
) -> str:
    """Find systems or categories that have been repaired multiple times.
    Flags recurring problems like 'HVAC at Phoenix house repaired 4 times'.
    """
    try:
        issues = _get_client().find_recurring_issues(
            property_nickname=property_nickname,
            min_occurrences=min_occurrences,
        )
        return json.dumps({
            "count": len(issues),
            "recurring_issues": issues,
        })
    except Exception as exc:
        return json.dumps({"error": str(exc)})


@mcp.tool()
def list_vendors(
    property_nickname: Annotated[Optional[str], "Filter by property (omit for all)"] = None,
) -> str:
    """List all vendors/contractors used, with job counts, average ratings, and total spend."""
    try:
        vendors = _get_client().list_vendors(property_nickname=property_nickname)
        return json.dumps({
            "count": len(vendors),
            "vendors": vendors,
        })
    except Exception as exc:
        return json.dumps({"error": str(exc)})
