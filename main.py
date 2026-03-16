from pathlib import Path
from watchtower.policy_monitor import analyze_announcements
import shutil

from core.extractor import extract_all
from aggregator.packages_sorter import run as aggregate_packages
from metadata.nuget_lookup import run as nuget_lookup
from riskengine.risk_analyzer import run as risk_engine
from ai.ai_risk_analyzer import run as ai_analysis
from notifier.outlook_mailer import send_forensic_report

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

    print("\n🧹 Cleaning previous outputs...")

    for folder in folders_to_clean:
        if folder.exists():
            shutil.rmtree(folder)
            print(f"   - Deleted folder: {folder.name}")

    for file in files_to_clean:
        if file.exists():
            file.unlink()
            print(f"   - Deleted file: {file.name}")

    print("✨ Environment cleaned.\n")

# ---------------------------------
# PIPELINE EXECUTION
# ---------------------------------
def run_pipeline():
    print("\n" + "="*40)
    print("🚀 SAKETHA SENTINEL: DLL FORENSIC SUITE")
    print("="*40 + "\n")

    # STEP 1: SCANNING
    print("STEP 1 → Scanning repository for XML configurations...")
    extract_all(PROJECT_ROOT)

    # ---------------------------------
    # MANUAL TESTING CHECKPOINT
    # ---------------------------------
    print("\n" + "!"*35)
    print("🛡️  MANUAL TESTING CHECKPOINT")
    print("!"*35)
    print(f"Files extracted to: {BASE_DIR / 'found'}")
    print("\nYou can now manually add/edit packages in the 'found' folder.")
    print("Example: Add a known deprecated package to test the Jina Scraper.")
    input("\n➡ Press ENTER once your edits are saved to continue...")

    # STEP 2: AGGREGATION
    print("\nSTEP 2 → Consolidating unique dependencies...")
    aggregate_packages()

    # STEP 3: HYBRID METADATA LOOKUP
    print("\nSTEP 3 → Fetching Forensics (NuGet API + Jina AI Scraper)...")
    print("ℹ️  Note: This step performs deep-web scans for deprecation banners.")
    nuget_lookup()

    # STEP 4: RISK ENGINE
    print("\nSTEP 4 → Running Forensic Risk Engine...")
    print("Categorizing results into: Deprecated, Critical, High, and Safe.")
    risk_engine()
    
    print("\nSTEP 4.5 → Watchtower: Ingesting Global Policy Changes...")
    analyze_announcements()

    # STEP 5: AI REPORTING
    print("\nSTEP 5 → AI Architectural Review")
    confirm = input("\nDo you want Gemini to generate a Migration Roadmap? (yes/no): ")

    if confirm.lower() != "yes":
        print("\nAI analysis skipped. Check 'risk' folder for raw JSON reports.")
        return

    print("\n🤖 Gemini is analyzing the technical debt...")
    ai_analysis()

    print(f"Final Report: {BASE_DIR / 'ai_reports' / 'ai_dependency_report.txt'}\n")

    print("\nSTEP 6 → Outlook Notification Service")
    send_forensic_report()

    print("\n" + "="*40)
    print("✅ PIPELINE COMPLETED SUCCESSFULLY")
    print("="*40)

# ---------------------------------
# ENTRY POINT
# ---------------------------------
if __name__ == "__main__":
    clean_previous_outputs()
    run_pipeline()