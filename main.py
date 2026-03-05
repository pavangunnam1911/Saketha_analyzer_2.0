from pathlib import Path
import shutil

from core.extractor import extract_all
from aggregator.packages_sorter import run as aggregate_packages
from metadata.nuget_lookup import run as nuget_lookup
from riskengine.risk_analyzer import run as risk_engine
from ai.ai_risk_analyzer import run as ai_analysis


# ---------------------------------
# PROJECT ROOT TO SCAN
# ---------------------------------

PROJECT_ROOT = r"C:\Users\pavan.g\source\repos\SaketaMigrator"

BASE_DIR = Path(__file__).resolve().parent


# ---------------------------------
# CLEAN OLD OUTPUTS
# ---------------------------------

def clean_previous_outputs():

    folders_to_clean = [
        BASE_DIR / "found",
        BASE_DIR / "aggregated",
        BASE_DIR / "risk",
        BASE_DIR / "ai_reports"
    ]

    files_to_clean = [
        BASE_DIR / "metadata" / "packages_metadata.json"
    ]

    print("\nCleaning previous outputs...\n")

    for folder in folders_to_clean:

        if folder.exists():
            shutil.rmtree(folder)
            print(f"Deleted folder: {folder}")

    for file in files_to_clean:

        if file.exists():
            file.unlink()
            print(f"Deleted file: {file}")

    print("\nEnvironment cleaned.\n")


# ---------------------------------
# PIPELINE EXECUTION
# ---------------------------------

def run_pipeline():

    print("\n===============================")
    print("SAKETHA DLL DEPENDENCY ANALYZER")
    print("===============================\n")

    # STEP 1
    print("STEP 1 → Scanning repository...\n")
    extract_all(PROJECT_ROOT)

    # STEP 2
    print("\nSTEP 2 → Aggregating dependencies...\n")
    aggregate_packages()

    # STEP 3
    print("\nSTEP 3 → Fetching latest versions from NuGet...\n")
    nuget_lookup()

    # STEP 4
    print("\nSTEP 4 → Running risk engine...\n")
    risk_engine()

    # STEP 5 (User confirmation)
    print("\nSTEP 5 → AI Risk Analysis")

    confirm = input("\nDo you want to run AI dependency analysis? (yes/no): ")

    if confirm.lower() != "yes":
        print("\nAI analysis skipped.")
        return

    print("\nRunning AI analysis...\n")

    ai_analysis()

    print("\nPipeline Completed Successfully\n")


# ---------------------------------
# ENTRY POINT
# ---------------------------------

if __name__ == "__main__":

    clean_previous_outputs()

    run_pipeline()