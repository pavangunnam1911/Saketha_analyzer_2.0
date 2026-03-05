import json
from pathlib import Path


# -------- PATHS --------

BASE_DIR = Path(__file__).resolve().parent.parent

METADATA_FILE = BASE_DIR / "metadata" / "packages_metadata.json"

OUTPUT_FOLDER = BASE_DIR / "risk"

FULL_REPORT = OUTPUT_FOLDER / "packages_risk_report.json"

SPLIT_FILES = {
    "CRITICAL": OUTPUT_FOLDER / "critical.json",
    "HIGH": OUTPUT_FOLDER / "high.json",
    "MEDIUM": OUTPUT_FOLDER / "medium.json",
    "LOW": OUTPUT_FOLDER / "low.json",
    "SAFE": OUTPUT_FOLDER / "safe.json",
    "UNKNOWN": OUTPUT_FOLDER / "unknown.json",
}

TXT_REPORT = OUTPUT_FOLDER / "risk_report.txt"


# -------- DEPRECATED PACKAGE LIST --------

DEPRECATED_PACKAGES = {
    "System.Web",
    "Microsoft.AspNet.WebApi",
    "Microsoft.Owin",
    "BinaryFormatter"
}


# -------- CLEAN OLD FILES --------

def clean_previous_outputs():

    if OUTPUT_FOLDER.exists():

        for file in OUTPUT_FOLDER.glob("*"):
            file.unlink()

        print("Previous risk reports deleted.")

    OUTPUT_FOLDER.mkdir(exist_ok=True)


# -------- RISK CALCULATION --------

def calculate_risk(package):

    name = package.get("name")
    gap = package.get("version_gap")
    latest = package.get("latest_version")

    if latest is None:
        return "UNKNOWN", "Latest version could not be determined"

    if name in DEPRECATED_PACKAGES:
        return "CRITICAL", "Package is deprecated for modern .NET versions"

    if gap >= 5:
        return "CRITICAL", "Installed version is far behind latest release"

    if gap >= 3:
        return "HIGH", "Multiple major versions behind"

    if gap == 2:
        return "MEDIUM", "Two versions behind latest"

    if gap == 1:
        return "LOW", "Slightly outdated"

    return "SAFE", "Package is up to date"


# -------- LOAD METADATA --------

def load_metadata():

    if not METADATA_FILE.exists():
        raise FileNotFoundError(f"Metadata file not found: {METADATA_FILE}")

    with open(METADATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


# -------- ANALYZE PACKAGES --------

def analyze_packages():

    packages = load_metadata()

    results = []

    for pkg in packages:

        risk_level, reason = calculate_risk(pkg)

        result = {
            "id": pkg["id"],
            "name": pkg["name"],
            "installed_version": pkg["installed_version"],
            "latest_version": pkg["latest_version"],
            "version_gap": pkg["version_gap"],
            "risk_level": risk_level,
            "reason": reason
        }

        results.append(result)

    return results


# -------- SAVE FULL JSON REPORT --------

def save_full_report(report):

    with open(FULL_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Created: {FULL_REPORT}")


# -------- SPLIT RISK FILES --------

def split_risk_levels(report):

    categorized = {key: [] for key in SPLIT_FILES.keys()}

    for pkg in report:
        categorized[pkg["risk_level"]].append(pkg)

    for level, file_path in SPLIT_FILES.items():

        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(categorized[level], f, indent=2)

        print(f"Created: {file_path}")


# -------- CREATE TEXT REPORT --------

def create_txt_report(report):

    counts = {
        "SAFE": 0,
        "LOW": 0,
        "MEDIUM": 0,
        "HIGH": 0,
        "CRITICAL": 0,
        "UNKNOWN": 0
    }

    for pkg in report:
        counts[pkg["risk_level"]] += 1

    with open(TXT_REPORT, "w", encoding="utf-8") as f:

        f.write("DLL Dependency Risk Report\n")
        f.write("================================\n\n")

        f.write("Risk Summary\n")
        f.write("----------------------\n")

        for k, v in counts.items():
            f.write(f"{k}: {v}\n")

        f.write("\n\nCritical & High Risk Packages\n")
        f.write("--------------------------------\n")

        for pkg in report:

            if pkg["risk_level"] in ["CRITICAL", "HIGH"]:

                f.write(
                    f"{pkg['name']} | "
                    f"Installed: {pkg['installed_version']} | "
                    f"Latest: {pkg['latest_version']} | "
                    f"Risk: {pkg['risk_level']} | "
                    f"{pkg['reason']}\n"
                )

    print(f"Created: {TXT_REPORT}")


# -------- SUMMARY --------

def print_summary(report):

    counts = {
        "SAFE": 0,
        "LOW": 0,
        "MEDIUM": 0,
        "HIGH": 0,
        "CRITICAL": 0,
        "UNKNOWN": 0
    }

    for pkg in report:
        counts[pkg["risk_level"]] += 1

    print("\nRisk Summary")
    print("----------------------")

    for k, v in counts.items():
        print(f"{k}: {v}")


# -------- RUNNER --------

def run():

    clean_previous_outputs()

    report = analyze_packages()

    save_full_report(report)

    split_risk_levels(report)

    create_txt_report(report)

    print_summary(report)


if __name__ == "__main__":
    run()