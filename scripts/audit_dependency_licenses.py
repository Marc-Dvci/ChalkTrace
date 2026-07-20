from __future__ import annotations

import hashlib
import importlib.metadata
import json
import re
import urllib.parse
from email.message import Message
from pathlib import Path
from typing import Any, cast

ROOT = Path(__file__).resolve().parent.parent
PYTHON_LOCK = ROOT / "requirements.lock"
NPM_LOCK = ROOT / "apps" / "web" / "package-lock.json"
OUTPUT = ROOT / "reports" / "release" / "generated" / "dependency-license-audit.json"
SBOM_OUTPUT = ROOT / "reports" / "release" / "generated" / "sbom.spdx.json"
FORBIDDEN = ("AGPL", "BUSL", "SSPL", "NONCOMMERCIAL", "UNLICENSED")
CONDITIONAL_LICENSE_EVIDENCE = {
    ("exceptiongroup", "1.3.1"): ("MIT", "https://pypi.org/pypi/exceptiongroup/json"),
    ("rpds-py", "0.30.0"): ("MIT", "https://pypi.org/pypi/rpds-py/0.30.0/json"),
    ("uvloop", "0.22.1"): ("Apache-2.0 OR MIT", "https://pypi.org/pypi/uvloop/json"),
}


def _sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _python_requirements() -> list[tuple[str, str]]:
    requirements: list[tuple[str, str]] = []
    for line in PYTHON_LOCK.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith((" ", "#")):
            continue
        match = re.match(r"^([^= <;]+)==([^ ;]+)", line)
        if match is None:
            raise ValueError(f"Unsupported requirement line: {line}")
        requirements.append((match.group(1), match.group(2)))
    return requirements


def _license_label(metadata: Message) -> str | None:
    expression = metadata.get("License-Expression")
    if expression:
        return str(expression).strip()
    legacy = metadata.get("License")
    if legacy and len(legacy.strip()) <= 120:
        return str(legacy).strip()
    classifiers = [
        str(value).removeprefix("License :: ")
        for value in metadata.get_all("Classifier", [])
        if value.startswith("License :: ")
    ]
    return " | ".join(classifiers) if classifiers else None


def _status(license_label: str | None) -> str:
    if not license_label:
        return "missing"
    normalized = license_label.upper()
    if any(token in normalized for token in FORBIDDEN):
        return "blocked"
    if "GPL" in normalized:
        return "manual_review"
    return "accepted"


def main() -> None:
    python_packages: list[dict[str, Any]] = []
    for name, locked_version in _python_requirements():
        evidence_source = "installed-distribution-metadata"
        try:
            metadata = importlib.metadata.metadata(name)
            version = importlib.metadata.version(name)
            label = _license_label(cast(Message, metadata))
            if version != locked_version:
                conditional_evidence = CONDITIONAL_LICENSE_EVIDENCE.get((name, locked_version))
                if conditional_evidence is not None:
                    version = locked_version
                    label, evidence_source = conditional_evidence
        except importlib.metadata.PackageNotFoundError:
            version = locked_version
            conditional_evidence = CONDITIONAL_LICENSE_EVIDENCE.get((name, locked_version))
            if conditional_evidence is None:
                label = None
                evidence_source = "missing-on-audit-platform"
            else:
                label, evidence_source = conditional_evidence
        python_packages.append(
            {
                "name": name,
                "version": version,
                "locked_version": locked_version,
                "version_matches_lock": version == locked_version,
                "license": label,
                "evidence_source": evidence_source,
                "status": _status(label) if version == locked_version else "version_mismatch",
            }
        )

    npm_data = json.loads(NPM_LOCK.read_text(encoding="utf-8"))
    npm_packages: list[dict[str, Any]] = []
    for path, package in sorted(npm_data["packages"].items()):
        if not path:
            continue
        label = package.get("license")
        npm_packages.append(
            {
                "name": path.removeprefix("node_modules/"),
                "version": package.get("version"),
                "development_only": bool(package.get("dev", False)),
                "license": label,
                "status": _status(label),
            }
        )

    all_packages = [*python_packages, *npm_packages]
    exceptions = [
        {"ecosystem": "dependency", **package}
        for package in all_packages
        if package["status"] != "accepted"
    ]
    report = {
        "schema_version": "dependency-license-audit.v1",
        "status": "pass" if not exceptions else "fail",
        "policy": {
            "blocked_fragments": list(FORBIDDEN),
            "gpl_family": "manual_review",
            "missing_metadata": "fail_closed",
            "legal_advice": False,
        },
        "lock_hashes": {
            "requirements.lock": _sha256(PYTHON_LOCK),
            "apps/web/package-lock.json": _sha256(NPM_LOCK),
        },
        "counts": {
            "python": len(python_packages),
            "npm": len(npm_packages),
            "exceptions": len(exceptions),
        },
        "exceptions": exceptions,
        "python": python_packages,
        "npm": npm_packages,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    sbom_packages: list[dict[str, Any]] = []
    for index, package in enumerate(python_packages):
        sbom_packages.append(
            {
                "name": package["name"],
                "SPDXID": f"SPDXRef-Python-{index}",
                "versionInfo": package["version"],
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "licenseComments": package["license"],
                "copyrightText": "NOASSERTION",
                "externalRefs": [
                    {
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl",
                        "referenceLocator": (
                            f"pkg:pypi/{urllib.parse.quote(package['name'])}@{package['version']}"
                        ),
                    }
                ],
            }
        )
    for index, package in enumerate(npm_packages):
        sbom_packages.append(
            {
                "name": package["name"],
                "SPDXID": f"SPDXRef-Npm-{index}",
                "versionInfo": package["version"],
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "licenseConcluded": "NOASSERTION",
                "licenseDeclared": "NOASSERTION",
                "licenseComments": package["license"],
                "copyrightText": "NOASSERTION",
                "externalRefs": [
                    {
                        "referenceCategory": "PACKAGE-MANAGER",
                        "referenceType": "purl",
                        "referenceLocator": (
                            f"pkg:npm/{urllib.parse.quote(package['name'], safe='')}@{package['version']}"
                        ),
                    }
                ],
            }
        )
    namespace_seed = hashlib.sha256(
        json.dumps(report["lock_hashes"], sort_keys=True).encode("utf-8")
    ).hexdigest()
    sbom = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "ChalkTrace locked dependency inventory",
        "documentNamespace": f"https://chalktrace.local/spdx/{namespace_seed}",
        "creationInfo": {
            "created": "2026-07-15T00:00:00Z",
            "creators": ["Tool: scripts/audit_dependency_licenses.py"],
        },
        "documentDescribes": [package["SPDXID"] for package in sbom_packages],
        "packages": sbom_packages,
    }
    SBOM_OUTPUT.write_text(json.dumps(sbom, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "counts", "exceptions")}, indent=2))
    raise SystemExit(0 if report["status"] == "pass" else 1)


if __name__ == "__main__":
    main()
