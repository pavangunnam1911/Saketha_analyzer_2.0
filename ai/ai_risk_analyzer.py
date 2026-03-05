import json
import os
from pathlib import Path
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=API_KEY)
# Using the efficient flash model for quick forensic analysis
MODEL = "gemini-2.5-flash-lite" 

BASE_DIR = Path(__file__).resolve().parent.parent
RISK_REPORT = BASE_DIR / "risk" / "packages_risk_report.json"
OUTPUT_FOLDER = BASE_DIR / "ai_reports"
OUTPUT_JSON = OUTPUT_FOLDER / "ai_dependency_report.json"
OUTPUT_TXT = OUTPUT_FOLDER / "ai_dependency_report.txt"

def load_all_risky_packages():
    """Loads packages, specifically flagging those marked as DEPRECATED."""
    if not RISK_REPORT.exists():
        return []
    
    with open(RISK_REPORT, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # We send everything except 'SAFE' to the AI for a full architectural review
    return [pkg for pkg in data if pkg["risk_level"] != "SAFE"]

def build_forensic_prompt(packages):
    return f"""
You are a Senior .NET Architectural Consultant and Security Auditor.
Analyze these dependencies for the 'Saketha' enterprise system.

### CRITICAL INSTRUCTION:
Focus heavily on packages with risk_level: 'DEPRECATED'. 
For these, you MUST:
1. Verify the deprecation check for the source "https://www.nuget.org/packages/package-name" and identify why it was deprecated and if it is not deprecated provide a reason for that .
2. Validate the 'alternate_package' provided or suggest a better modern equivalent (e.g., .NET 8/9 standard).
3. Explain the "Breaking Change" impact of moving to the alternative.

### FOR OUTDATED PACKAGES (CRITICAL/HIGH):
1. Provide a risk assessment of the version gap.
2. Mention if there are known security vulnerabilities (CVEs) in the installed version.

### DATA FOR ANALYSIS:
{json.dumps(packages, indent=2)}

### OUTPUT FORMAT:
Return a professional forensic report. 
Structure: 
- Executive Summary
- Section 1: Deprecated Packages & Migration Roadmaps
- Section 2: High/Critical Risk Updates
- Section 3: Recommended Next Steps
"""

def run():
    print("\n🤖 Initiating AI Forensic Analysis...")
    packages = load_all_risky_packages()
    
    if not packages:
        print("No risky packages found to analyze.")
        return

    print(f"Analyzing {len(packages)} packages (including Deprecated items)...")
    
    model = genai.GenerativeModel(MODEL)
    prompt = build_forensic_prompt(packages)
    
    try:
        response = model.generate_content(prompt)
        ai_text = response.text
        
        OUTPUT_FOLDER.mkdir(exist_ok=True)
        
        # Save as Text for human reading
        with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
            f.write(ai_text)
            
        # Save as JSON for system ingestion
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump({"report": ai_text, "analyzed_count": len(packages)}, f, indent=2)
            
        print(f"✅ AI Forensic Report generated at: {OUTPUT_FOLDER}")
    except Exception as e:
        print(f"❌ AI Analysis failed: {e}")

if __name__ == "__main__":
    run()