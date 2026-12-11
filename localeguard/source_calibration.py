"""Reproduce the checked-in source calibration from its frozen artifacts."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import ModuleType

from .evaluate import Validator, calibrate
from .rules import Invoice

CATALOG = Path(__file__).with_name("source_fixtures")
RULES_PATH = Path("localeguard/rules.py")
MANIFEST_SHA256 = "9ca75964aaf380954097d57942b9fb543f14c9c548fba39c01c10447c75508aa"


class CalibrationError(Exception):
    """The shipped calibration could not be reproduced."""


def _verify_digest(data: bytes, expected: str, label: str) -> None:
    if hashlib.sha256(data).hexdigest() != expected:
        raise CalibrationError(f"SHA-256 mismatch for {label}")


def _apply_patch(source: bytes, patch: bytes, name: str) -> bytes:
    with TemporaryDirectory(prefix="localeguard-") as directory:
        workspace = Path(directory)
        path = workspace / RULES_PATH
        path.parent.mkdir()
        path.write_bytes(source)
        # Keep host Git configuration out of the replay and bound the subprocess.
        environment = {key: os.environ[key] for key in ("PATH", "SystemRoot") if key in os.environ}
        environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                           GIT_CEILING_DIRECTORIES=str(workspace.parent))
        try:
            result = subprocess.run(
                ["git", "apply", "--no-index", "--whitespace=nowarn", "-"],
                cwd=workspace, input=patch, capture_output=True, timeout=10, env=environment,
            )
        except FileNotFoundError as exc:
            raise CalibrationError("Git is required for source calibration") from exc
        except subprocess.TimeoutExpired as exc:
            raise CalibrationError(f"Git apply timed out for {name}") from exc
        if result.returncode:
            raise CalibrationError(f"Git could not apply the bundled patch for {name}")
        return path.read_bytes()


def _validator(source: bytes, name: str) -> Validator:
    """Load verified, bundled source and adapt the evaluator's Invoice record."""
    module = ModuleType(f"localeguard_fixture_{name}")
    exec(compile(source, str(RULES_PATH), "exec"), module.__dict__)

    def validate(invoice: Invoice) -> tuple[str, ...]:
        record = module.Invoice(invoice.country, invoice.currency, invoice.amount,
                                invoice.reference, invoice.customer_id)
        return module.validate(record)

    return validate


def source_benchmark() -> dict:
    manifest_bytes = (CATALOG / "manifest.json").read_bytes()
    _verify_digest(manifest_bytes, MANIFEST_SHA256, "bundled manifest")
    manifest = json.loads(manifest_bytes)
    base = (CATALOG / "rules.py.txt").read_bytes()
    _verify_digest(base, manifest["base_sha256"], "frozen validator source")
    mutants = []
    for entry in manifest["mutants"]:
        name = entry["name"]
        patch = (CATALOG / f"{name}.patch").read_bytes()
        _verify_digest(patch, entry["patch_sha256"], f"{name} patch")
        patched = _apply_patch(base, patch, name)
        _verify_digest(patched, entry["source_sha256"], f"{name} patched source")
        mutants.append((name, _validator(patched, name)))

    return {
        "schema_version": 1,
        "experiment": "curated_source_mutation",
        "ai_runs": 0,
        "provenance": manifest,
        **calibrate(_validator(base, "correct"), mutants),
    }
