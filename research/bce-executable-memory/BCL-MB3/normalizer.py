"""Canonical representation for the reviewed DC electrical extraction profile."""

import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "BCE-013"))
import compiler as C

VERSION = "bcl-si-v1"
MAX_RAW = 65536
UNITS = {
    "voltage": ("U", "V", {"V": 1, "mV": Fraction(1, 1000), "kV": 1000}),
    "current": ("I", "A", {"A": 1, "mA": Fraction(1, 1000), "uA": Fraction(1, 1000000)}),
    "resistance": ("R", "Ohm", {"Ohm": 1, "ohm": 1, "Ω": 1, "kOhm": 1000, "kΩ": 1000}),
    "power": ("P", "W", {"W": 1, "mW": Fraction(1, 1000), "kW": 1000}),
}
NUMBER = re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,9}|/[0-9]{1,18})?", re.ASCII)
SCHEMA = {
    **C.SCHEMA, "required": [*C.FIELDS, "unit"],
    "properties": {**C.SCHEMA["properties"], "unit": {"type": "string"}},
}


def normalize(raw, reviewed_unit=None, *, expected_raw_sha=None):
    """Return seven compiler fields and receipts. The caller verifies truth."""
    C.need(type(raw) is bytes and 0 < len(raw) <= MAX_RAW, "Proposal byte cap")
    raw_sha = C.sha(raw)
    C.need(expected_raw_sha is None or raw_sha == expected_raw_sha, "Raw digest mismatch")
    fields = C.strict(raw.decode("utf-8"), MAX_RAW)
    C.need(type(fields) is dict and set(fields) in (set(C.FIELDS), set(SCHEMA["required"])),
           "Extraction fields")
    C.need(all(type(v) is str and len(v) <= 64 and
               all(ord(ch) >= 32 and ord(ch) != 127 for ch in v) for v in fields.values()),
           "Extraction string bounds or controls")
    explicit = fields.pop("unit", "")
    meta = {"dimension": None, "unit": None, "factor": None}
    if fields["kind"] == "fact":
        spec = UNITS.get(fields["predicate"])
        C.need(spec is not None, "Unsupported quantity dimension")
        dimension, canonical, units = spec
        parts = fields["value"].strip(" ").split(" ")
        C.need(len(parts) in (1, 2) and all(parts), "Expected magnitude and at most one unit")
        embedded = parts[-1] if len(parts) == 2 else ""
        C.need(not (embedded and explicit), "Duplicate unit representations")
        unit = embedded or explicit
        if not unit:
            C.need(reviewed_unit == canonical, "Canonical unit requires a reviewed source declaration")
            unit = canonical
        C.need(unit in units, "Wrong dimension or unsupported unit")
        number = parts[0]
        C.need(NUMBER.fullmatch(number) is not None and
               len(number.lstrip("+-").replace(".", "")) <= (37 if "/" in number else 18),
               "Quantity grammar or precision")
        try:
            value = Fraction(number) * units[unit]
        except (ValueError, ZeroDivisionError) as err:
            raise C.Rejected("Invalid exact quantity") from err
        C.need(value.numerator.bit_length() <= 4096 and value.denominator.bit_length() <= 4096,
               "Native rational overflow")
        fields["value"] = str(value)
        meta = {"dimension": dimension, "unit": unit, "factor": str(units[unit])}
    else:
        C.need(explicit == "", "Rules cannot carry a quantity unit")
    body = C.compile_proposal(fields)
    return {"version": VERSION, "raw_sha256": raw_sha,
            "canonical_sha256": C.sha(C.canon(fields).encode()), "proposal": fields,
            "body": body, **meta}
