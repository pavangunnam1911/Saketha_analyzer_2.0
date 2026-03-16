import json
from pathlib import Path
from packaging.version import Version, InvalidVersion
from tqdm import tqdm

BASE_DIR = Path(__file__).resolve().parent.parent

METADATA_FILE = BASE_DIR / "metadata" / "packages_metadata.json"

RISK_FOLDER = BASE_DIR / "risk"
RISK_REPORT = RISK_FOLDER / "packages_risk_report.json"
DEPRECATED_FILE = RISK_FOLDER / "deprecated.json"


def ensure_json_file(path, default):

    path.parent.mkdir(parents=True, exist_ok=True)

    if not path.exists():
        with open(path, "w", encoding="utf-8") as f:
            json.dump(default, f)


def load_json(path, default):

    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default

    return default


def save_json(path, data):

    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def calculate_version_gap(installed, latest):

    try:

        if not installed or not latest:
            return 0

        v1 = Version(installed)
        v2 = Version(latest)

        return v2.major - v1.major

    except (InvalidVersion, TypeError):

        return 0


def calculate_risk(pkg):

    name = pkg.get("name")

    installed = pkg.get("installed_version")
    latest = pkg.get("latest_version")

    deprecated = pkg.get("deprecated", False)

    alternate = pkg.get("alternate_package")
    reasons = pkg.get("deprecation_reasons", [])

    gap = calculate_version_gap(installed, latest)

    if deprecated:

        risk_level = "DEPRECATED"
        forensic_reason = f"LEGACY PACKAGE: {', '.join(reasons)}"

    elif gap >= 3:

        risk_level = "CRITICAL"
        forensic_reason = f"Severe version gap: {gap} majors behind"

    elif gap >= 1:

        risk_level = "HIGH"
        forensic_reason = f"Outdated: {gap} majors behind"

    else:

        risk_level = "SAFE"
        forensic_reason = "Up to date"

    return {

        "package_id": f"{name}@{installed}",
        "name": name,
        "installed_version": installed,
        "latest_version": latest,
        "version_gap": gap,
        "deprecated": deprecated,
        "alternate_package": alternate,
        "deprecation_reasons": reasons,
        "risk_level": risk_level,
        "forensic_reason": forensic_reason,
        "sources": pkg.get("sources", [])
    }


def run():

    print("\n" + "=" * 60)
    print("🚀 SAKETHA FORENSIC RISK ANALYZER")
    print("=" * 60)

    ensure_json_file(RISK_REPORT, [])
    ensure_json_file(DEPRECATED_FILE, [])

    packages = load_json(METADATA_FILE, [])

    if not packages:
        print("❌ packages_metadata.json is empty")
        return

    results = []
    deprecated_results = []

    print(f"\n🔎 Scanning {len(packages)} packages...\n")

    for pkg in tqdm(packages, desc="Risk Scan"):

        entry = calculate_risk(pkg)

        results.append(entry)

        if entry["deprecated"]:
            deprecated_results.append(entry)

    save_json(RISK_REPORT, results)
    save_json(DEPRECATED_FILE, deprecated_results)

    print("\n🚨 DEPRECATED PACKAGES FOUND\n")

    for p in deprecated_results:
        print(p["package_id"])

    print("\n" + "=" * 60)
    print(f"Total Packages Scanned : {len(results)}")
    print(f"Deprecated Packages    : {len(deprecated_results)}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    run()