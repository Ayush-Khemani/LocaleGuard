"""Pinned KoSIT release assets and structured report parsing."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen
import os
import xml.etree.ElementTree as ET
from xml.parsers import expat


class ValidationError(ValueError):
    """A validation input, runtime artifact or report could not be used."""


@dataclass(frozen=True)
class Asset:
    repository: str
    tag: str
    filename: str
    sha256: str
    size: int

    @property
    def url(self) -> str:
        return f"https://github.com/itplr-kosit/{self.repository}/releases/download/{self.tag}/{self.filename}"

    def verify(self, data: bytes) -> bytes:
        if len(data) != self.size or sha256(data).hexdigest() != self.sha256:
            raise ValidationError(f"SHA-256 or size mismatch for {self.filename}")
        return data

    def read(self, directory: Path) -> bytes:
        with (directory / self.filename).open("rb") as source:
            return self.verify(source.read(self.size + 1))

    def install(self, directory: Path) -> None:
        destination = directory / self.filename
        if destination.exists():
            self.read(directory)
            return
        with urlopen(self.url, timeout=30) as source:
            data = self.verify(source.read(self.size + 1))
        with NamedTemporaryFile(dir=directory, delete=False) as temporary:
            try:
                temporary.write(data)
                temporary.close()
                os.replace(temporary.name, destination)
            finally:
                Path(temporary.name).unlink(missing_ok=True)


VALIDATOR = Asset(
    "validator", "v1.6.3", "validator-1.6.3-standalone.jar",
    "799e64befca97d4080e03608c80b85dd5a5ecc5f4ae4f35d1116ec2855b9a7c9", 10_648_594,
)
CONFIG = Asset(
    "validator-configuration-xrechnung", "v2026-08-31", "xrechnung-3.0.2-validator-configuration-2026-08-31.zip",
    "2530cd107c414511c5d0462ec10f886910395abfca820db82e83d70bf01221a8", 499_607,
)
FIXTURES = Asset(
    "xrechnung-testsuite", "v2026-08-31", "xrechnung-3.0.2-testsuite-2026-08-31.zip",
    "1e81ef7563e0fa04c0e0b0631318a7e0843a3c0beb57d83ef95ac0c4a095e3d7", 5_586_900,
)
MAX_INVOICE_BYTES = 4 * 1024 * 1024
MAX_REPORT_BYTES = 24 * 1024 * 1024
REPORT_NS = "{http://www.xoev.de/de/validator/varl/1}"
SCENARIO_NS = "{http://www.xoev.de/de/validator/framework/1/scenarios}"
SCENARIOS = {"EN16931 XRechnung (CII)", "EN16931 XRechnung (UBL Invoice)"}


def _reject_doctype(*_args: object) -> None:
    raise ValidationError("DOCTYPE declarations are prohibited")


def preflight_xml(data: bytes) -> None:
    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartDoctypeDeclHandler = _reject_doctype

    def reject_xinclude(name: str, _attributes: dict) -> None:
        if name.startswith("http://www.w3.org/2001/XInclude "):
            raise ValidationError("XInclude elements are prohibited")

    parser.StartElementHandler = reject_xinclude
    try:
        parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise ValidationError(f"Malformed XML at line {exc.lineno}, column {exc.offset}") from exc
    except LookupError as exc:
        raise ValidationError("Unsupported XML encoding") from exc


def parse_report(data: bytes) -> dict:
    preflight_xml(data)
    root = ET.fromstring(data)
    if root.tag != REPORT_NS + "report":
        raise ValidationError("Invalid KoSIT report root")
    if root.findtext(f"{REPORT_NS}engine/{REPORT_NS}name") != "KoSIT Validator 1.6.3":
        raise ValidationError("Unexpected KoSIT engine version")
    matched = root.find(REPORT_NS + "scenarioMatched")
    scenario = None if matched is None else matched.findtext(f"{SCENARIO_NS}scenario/{SCENARIO_NS}name")
    assessment = root.find(REPORT_NS + "assessment")
    outcomes = [] if assessment is None else [
        status for outcome, status in (("accept", "pass"), ("reject", "fail"))
        if assessment.find(REPORT_NS + outcome) is not None
    ]
    if len(outcomes) != 1:
        raise ValidationError("KoSIT report has no unambiguous acceptance decision")

    findings = []
    for step in root.findall(f"{REPORT_NS}scenarioMatched/{REPORT_NS}validationStepResult"):
        for message in step.findall(REPORT_NS + "message"):
            findings.append({
                "step": step.get("id"), "rule_id": message.get("code"), "severity": message.get("level"),
                "xpath": message.get("xpathLocation"), "message": " ".join("".join(message.itertext()).split()),
            })
    if scenario not in SCENARIOS:
        return {"status": "error", "reason": "Unsupported XRechnung profile or syntax",
                "scenario": scenario, "findings": findings}
    return {"status": outcomes[0], "scenario": scenario, "findings": findings}
