"""Google Sheets backend for the home repair tracker."""
from __future__ import annotations

from typing import Optional

import gspread

from .models import Property, RepairRecord


def _parse_cost(cost_str: str) -> Optional[float]:
    if not cost_str:
        return None
    cleaned = cost_str.replace("$", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


class SheetsClient:
    REPAIRS_TAB = "Repairs"
    PROPERTIES_TAB = "Properties"

    def __init__(
        self,
        spreadsheet_id: str,
        credentials_file: str = "credentials.json",
        token_file: str = ".token.json",
    ):
        self.spreadsheet_id = spreadsheet_id
        self.credentials_file = credentials_file
        self.token_file = token_file
        self._gc: Optional[gspread.Client] = None
        self._spreadsheet: Optional[gspread.Spreadsheet] = None

    def _client(self) -> gspread.Client:
        if self._gc is None:
            self._gc = gspread.oauth(
                credentials_filename=self.credentials_file,
                authorized_user_filename=self.token_file,
            )
        return self._gc

    def _spreadsheet_obj(self) -> gspread.Spreadsheet:
        if self._spreadsheet is None:
            self._spreadsheet = self._client().open_by_key(self.spreadsheet_id)
        return self._spreadsheet

    def _ws(self, tab: str) -> gspread.Worksheet:
        return self._spreadsheet_obj().worksheet(tab)

    # ---- Repairs -------------------------------------------------------

    def add_repair(self, record: RepairRecord) -> RepairRecord:
        self._ws(self.REPAIRS_TAB).append_row(
            record.to_row(), value_input_option="USER_ENTERED"
        )
        return record

    def get_all_repairs(self) -> list[RepairRecord]:
        rows = self._ws(self.REPAIRS_TAB).get_all_values()
        return [RepairRecord.from_row(r) for r in rows[1:] if r and r[0]]

    def find_repair_row(self, record_id: str) -> Optional[int]:
        cell = self._ws(self.REPAIRS_TAB).find(record_id, in_column=1)
        return cell.row if cell else None

    def get_repair(self, record_id: str) -> Optional[RepairRecord]:
        row_num = self.find_repair_row(record_id)
        if row_num is None:
            return None
        row = self._ws(self.REPAIRS_TAB).row_values(row_num)
        return RepairRecord.from_row(row)

    def update_repair(self, record_id: str, updates: dict) -> Optional[RepairRecord]:
        row_num = self.find_repair_row(record_id)
        if row_num is None:
            return None
        ws = self._ws(self.REPAIRS_TAB)
        # 1-based column index for each updatable field (col A = record_id, skip it)
        col_map = {
            "date": 2, "property_nickname": 3, "category": 4,
            "description": 5, "vendor_name": 6, "vendor_phone": 7,
            "vendor_rating": 8, "cost": 9, "warranty": 10,
            "warranty_expiration": 11, "notes": 12, "receipt_url": 13,
        }
        for field, value in updates.items():
            col = col_map.get(field)
            if col is not None:
                ws.update_cell(row_num, col, str(value))
        return self.get_repair(record_id)

    def delete_repair(self, record_id: str) -> bool:
        row_num = self.find_repair_row(record_id)
        if row_num is None:
            return False
        self._ws(self.REPAIRS_TAB).delete_rows(row_num)
        return True

    def query_repairs(
        self,
        property_nickname: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        vendor: Optional[str] = None,
        category: Optional[str] = None,
        min_cost: Optional[float] = None,
        max_cost: Optional[float] = None,
    ) -> list[RepairRecord]:
        repairs = self.get_all_repairs()

        def matches(r: RepairRecord) -> bool:
            if property_nickname and property_nickname.lower() not in r.property_nickname.lower():
                return False
            if vendor and vendor.lower() not in r.vendor_name.lower():
                return False
            if category and category.lower() not in r.category.lower():
                return False
            if date_from and r.date and r.date < date_from:
                return False
            if date_to and r.date and r.date > date_to:
                return False
            cost = _parse_cost(r.cost)
            if min_cost is not None and (cost is None or cost < min_cost):
                return False
            if max_cost is not None and (cost is None or cost > max_cost):
                return False
            return True

        return [r for r in repairs if matches(r)]

    # ---- Properties ----------------------------------------------------

    def get_all_properties(self) -> list[Property]:
        rows = self._ws(self.PROPERTIES_TAB).get_all_values()
        return [Property.from_row(r) for r in rows[1:] if r and r[0]]

    def add_property(self, prop: Property) -> Property:
        self._ws(self.PROPERTIES_TAB).append_row(
            prop.to_row(), value_input_option="USER_ENTERED"
        )
        return prop

    def find_property_by_nickname(self, nickname: str) -> Optional[Property]:
        for p in self.get_all_properties():
            if nickname.lower() in p.nickname.lower():
                return p
        return None

    # ---- Analytics -----------------------------------------------------

    def spending_summary(
        self,
        property_nickname: Optional[str] = None,
        year: Optional[int] = None,
    ) -> dict:
        repairs = self.query_repairs(property_nickname=property_nickname)
        if year:
            repairs = [r for r in repairs if r.date.startswith(str(year))]

        total = 0.0
        by_category: dict[str, float] = {}
        by_property: dict[str, float] = {}
        count_with_cost = 0

        for r in repairs:
            cost = _parse_cost(r.cost)
            if cost is None:
                continue
            count_with_cost += 1
            total += cost
            cat = r.category or "Uncategorized"
            prop = r.property_nickname or "Unknown"
            by_category[cat] = by_category.get(cat, 0.0) + cost
            by_property[prop] = by_property.get(prop, 0.0) + cost

        return {
            "total": round(total, 2),
            "by_category": dict(sorted(by_category.items(), key=lambda x: -x[1])),
            "by_property": dict(sorted(by_property.items(), key=lambda x: -x[1])),
            "record_count": len(repairs),
            "records_with_cost": count_with_cost,
            "period": str(year) if year else "all time",
            "filter": property_nickname or "all properties",
        }

    def find_recurring_issues(
        self,
        property_nickname: Optional[str] = None,
        min_occurrences: int = 2,
    ) -> list[dict]:
        repairs = self.query_repairs(property_nickname=property_nickname)
        groups: dict[tuple, list[RepairRecord]] = {}
        for r in repairs:
            key = (r.property_nickname, r.category)
            groups.setdefault(key, []).append(r)

        results = []
        for (prop, cat), records in groups.items():
            if len(records) >= min_occurrences:
                costs = [_parse_cost(r.cost) for r in records]
                total_cost = round(sum(c for c in costs if c is not None), 2)
                results.append({
                    "property": prop,
                    "category": cat,
                    "occurrences": len(records),
                    "total_cost": total_cost,
                    "dates": sorted(r.date for r in records),
                    "vendors": sorted({r.vendor_name for r in records if r.vendor_name}),
                })

        return sorted(results, key=lambda x: x["occurrences"], reverse=True)

    def list_vendors(self, property_nickname: Optional[str] = None) -> list[dict]:
        repairs = self.query_repairs(property_nickname=property_nickname)
        vendor_data: dict[str, dict] = {}

        for r in repairs:
            if not r.vendor_name:
                continue
            v = vendor_data.setdefault(r.vendor_name, {
                "name": r.vendor_name,
                "phone": "",
                "jobs": 0,
                "ratings": [],
                "total_cost": 0.0,
                "categories": set(),
            })
            v["jobs"] += 1
            if r.vendor_phone:
                v["phone"] = r.vendor_phone
            cost = _parse_cost(r.cost)
            if cost is not None:
                v["total_cost"] += cost
            if r.vendor_rating:
                try:
                    v["ratings"].append(int(r.vendor_rating))
                except ValueError:
                    pass
            if r.category:
                v["categories"].add(r.category)

        result = []
        for v in vendor_data.values():
            avg = round(sum(v["ratings"]) / len(v["ratings"]), 1) if v["ratings"] else None
            result.append({
                "name": v["name"],
                "phone": v["phone"],
                "jobs": v["jobs"],
                "avg_rating": avg,
                "total_cost": round(v["total_cost"], 2),
                "categories": sorted(v["categories"]),
            })

        return sorted(result, key=lambda x: x["jobs"], reverse=True)
