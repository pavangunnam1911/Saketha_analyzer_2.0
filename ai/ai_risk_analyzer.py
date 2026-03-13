import json
import os
import datetime
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

# ------------------------------------------------------------------
# CONFIGURATION & ENVIRONMENT SETUP
# ------------------------------------------------------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

MODEL_NAME = "gemini-3.1-flash-lite-preview" 

BASE_DIR = Path(__file__).resolve().parent.parent
RISK_REPORT = BASE_DIR / "risk" / "packages_risk_report.json"
ROADMAP_FILE = BASE_DIR / "risk" / "tech_roadmap.json"
OUTPUT_FOLDER = BASE_DIR / "ai_reports"
# Changed to .md for better readability
OUTPUT_MD = OUTPUT_FOLDER / "Saketha_Forensic_Report.md"

def load_data():
    packages = []
    if RISK_REPORT.exists():
        with open(RISK_REPORT, "r", encoding="utf-8") as f:
            packages = json.load(f) 
    
    threats = []
    if ROADMAP_FILE.exists():
        with open(ROADMAP_FILE, "r", encoding="utf-8") as f:
            # Loading full data from policy watcher
            threats = json.load(f)
            
    return packages, threats

def run():
    print("\n" + "🚀" * 20)
    print(" SAKETHA MIGRATION ANALYZER: AGENTIC LOOP")
    print("🚀" * 20)

    all_packages, policy_intel = load_data()
    
    model = genai.GenerativeModel(MODEL_NAME)
    chat = model.start_chat(history=[])

    # --- STAGE 1: THE FORENSIC JUDGE ---
    print("\n🕵️ [STAGE 1: AUDIT] Identifying Deprecated Packages...")
    prompt_1 = f"""
    ROLE: Enterprise Dependency Auditor.
    TASK: Identify ONLY deprecated/EOL packages from this list: {json.dumps(all_packages)}.
    Cross-reference with known NuGet deprecation patterns.
    """
    response_1 = chat.send_message(prompt_1)

    # --- STAGE 2: THE SECURITY ARCHITECT ---
    print("\n🏗️ [STAGE 2: ANALYSIS] Mapping Platform Policy Risks...")
    prompt_2 = f"""
    ROLE: Cloud Platform Risk Architect.
    TASK: Analyze these live policy updates found by the Watchtower: {json.dumps(policy_intel)}.
    Determine specific breaking changes for SharePoint, OneDrive, and Teams.
    """
    response_2 = chat.send_message(prompt_2)

    # --- STAGE 3: THE REPORTER (REWRITTEN FOR DETAILED MARKDOWN) ---
    print("\n📊 [STAGE 3: REPORTING] Synthesizing Final Markdown Report...")
    
    prompt_3 = """
    ROLE: Chief Technology Risk Officer.
    
    TASK:
    Generate a professional, high-fidelity Markdown Risk Report for the Saketa Migration Tool.
    
    COMPONENTS TO INCLUDE:
    1. **Executive Summary**: Overall risk score (CRITICAL/HIGH/MEDIUM) based on both dependencies and live policy changes.
    2. **Verified Deprecated Dependencies**: 
       - List packages found in Stage 1.
       - Add a 'Verification Status' (e.g., '✅ Confirmed via NuGet API' or '⚠️ Unmaintained - Community Flagged').
       - Include the specific source file and version.
    3. **Watchtower Policy Sync**:
       - Map the live announcements found in the 'ROADMAP_FILE' to the migration tool's features.
       - Highlight any 'March 2026' specific deadlines found by the policy watcher.
    4. **Engineering Roadmap**: Specific code changes and architectural migrations required.

    FORMATTING REQUIREMENTS:
    - Use clear headers, bold text for severity, and tables for package lists.
    - If a package is affected by a live policy change (e.g., a Microsoft API retirement), highlight the connection.
    - Ensure the tone is forensic and professional.
    """
    
    response_3 = chat.send_message(prompt_3)
    final_report = response_3.text

    # --- FINALIZATION & STORAGE ---
    OUTPUT_FOLDER.mkdir(exist_ok=True)
    with open(OUTPUT_MD, "w", encoding="utf-8") as f:
        f.write(final_report)

    print(f"\n" + "✅" * 20)
    print(f"PIPELINE COMPLETE: {OUTPUT_MD.name}")
    print("✅" * 20 + "\n")

if __name__ == "__main__":
    run()