"""Closed, independently specified synthetic DC fact and rule contracts."""

from dataclasses import dataclass
from types import MappingProxyType

from normalizer import C

VERSION = "bcl-mb3-fixtures-v1"
SCOPE = "synthetic DC circuits with explicit independently supplied premises"


def fact_fields(predicate, entity, value):
    return dict(kind="fact", predicate=predicate, entity=entity, value=value,
                left="", right="", op="")


@dataclass(frozen=True)
class Spec:
    id: str
    text: str
    fields: tuple
    unit: str | None
    premises: tuple = ()

    def proposal(self):
        return dict(self.fields)

    def record(self):
        expected = self.proposal()
        return {"id": self.id, "text": self.text, "source_sha256": C.sha(self.text.encode()),
                "contract_sha256": C.sha(C.canon(expected).encode()),
                "scope": SCOPE, "unit": self.unit, "premises": list(self.premises),
                "catalog_version": VERSION}


def spec(source, text, fields, unit=None, premises=()):
    return Spec(source, text, tuple(fields.items()), unit, premises)


def existing(source, unit=None, premises=()):
    source_row = C.SOURCES[source]
    return spec(source, source_row["text"], source_row["proposal"], unit, premises)


CATALOG = MappingProxyType({row.id: row for row in (
    existing("voltage-c0", "V"),
    existing("power-v1", premises=("voltage", "current")),
    spec("ohm-v1", "For a DC circuit with positive resistance, current equals voltage divided by resistance.",
         dict(kind="rule", predicate="current", left="voltage", right="resistance", op="div", entity="", value=""),
         premises=("voltage", "resistance")),
    spec("ro-voltage-fixture", "În circuitul c_lab, tensiunea continuă este de 12000 mV.",
         fact_fields("voltage", "c_lab", "12"), "V"),
    spec("en-resistance-fixture", "Circuit c_lab has a resistance of 3 ohms.",
         fact_fields("resistance", "c_lab", "3"), "Ohm"),
    spec("ro-current-fixture", "În circuitul c_aux, curentul este de 500 mA.",
         fact_fields("current", "c_aux", "1/2"), "A"),
    spec("en-power-fixture", "The DC real power of circuit c_aux is 2 W.",
         fact_fields("power", "c_aux", "2"), "W"),
)})
CATALOG_SHA256 = C.sha(C.canon([row.record() for row in CATALOG.values()]).encode())
