"""Data models for home repair records and properties."""
from __future__ import annotations

import random
import string
from dataclasses import asdict, dataclass
from datetime import datetime


def _new_id(prefix: str) -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{suffix}"


REPAIR_COLUMNS = [
    "Record ID", "Date", "Property", "Category", "Description",
    "Vendor Name", "Vendor Phone", "Vendor Rating", "Cost",
    "Warranty", "Warranty Expiration", "Notes", "Receipt URL",
]

PROPERTY_COLUMNS = ["Property ID", "Nickname", "Address", "Notes"]


@dataclass
class RepairRecord:
    record_id: str
    date: str
    property_nickname: str
    category: str
    description: str
    vendor_name: str = ""
    vendor_phone: str = ""
    vendor_rating: str = ""
    cost: str = ""
    warranty: str = "No"
    warranty_expiration: str = ""
    notes: str = ""
    receipt_url: str = ""

    @classmethod
    def new(cls, **kwargs) -> RepairRecord:
        kwargs.setdefault("record_id", _new_id("REP"))
        return cls(**kwargs)

    def to_row(self) -> list[str]:
        return [
            self.record_id, self.date, self.property_nickname, self.category,
            self.description, self.vendor_name, self.vendor_phone,
            self.vendor_rating, self.cost, self.warranty,
            self.warranty_expiration, self.notes, self.receipt_url,
        ]

    @classmethod
    def from_row(cls, row: list) -> RepairRecord:
        padded = list(row) + [""] * max(0, 13 - len(row))
        return cls(
            record_id=padded[0],
            date=padded[1],
            property_nickname=padded[2],
            category=padded[3],
            description=padded[4],
            vendor_name=padded[5],
            vendor_phone=padded[6],
            vendor_rating=padded[7],
            cost=padded[8],
            warranty=padded[9],
            warranty_expiration=padded[10],
            notes=padded[11],
            receipt_url=padded[12],
        )

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Property:
    property_id: str
    nickname: str
    address: str
    notes: str = ""

    @classmethod
    def new(cls, **kwargs) -> Property:
        kwargs.setdefault("property_id", _new_id("PROP"))
        return cls(**kwargs)

    def to_row(self) -> list[str]:
        return [self.property_id, self.nickname, self.address, self.notes]

    @classmethod
    def from_row(cls, row: list) -> Property:
        padded = list(row) + [""] * max(0, 4 - len(row))
        return cls(
            property_id=padded[0],
            nickname=padded[1],
            address=padded[2],
            notes=padded[3],
        )

    def to_dict(self) -> dict:
        return asdict(self)
