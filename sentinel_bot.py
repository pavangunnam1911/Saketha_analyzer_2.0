import pandas as pd
import time
import os
import json
import shutil
import urllib.request
from pathlib import Path

# --- MODULE IMPORTS ---
from core.extractor import extract_all
from aggregator.packages_sorter import run as aggregate_packages
from metadata.nuget_lookup import run as nuget_lookup
from riskengine.risk_analyzer import run as risk_analyzer
from watchtower.policy_monitor import analyze_announcements as run_watchtower
from ai.ai_risk_analyzer import run as ai_analysis
from notifier.outlook_mailer import send_forensic_report

# --- CONFIGURATION ---
EXCEL_PATH = r"C:\Praval\OneDrive\OneDrive - Praval\Sentinel_watcher.xlsx"
CS_PROJECT_PATH = r"C:\Users\pavan.g\source\repos\SaketaMigrator"

# Checkpoint & Report Paths
CHECKPOINT_DIR = r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel"
ROW_CHECKPOINT = os.path.join(CHECKPOINT_DIR, "row_checkpoint.txt")
TEMP_EXCEL = os.path.join(CHECKPOINT_DIR, "temp_signals.xlsx")
REPORT_FILE = Path(r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\ai_reports\Saketa_Forensic_Report.md")

# YOUR TEAMS WEBHOOK URL
TEAMS_WEBHOOK_URL = "https://default648ca8d938e944cabc2720e5a79ee8.59.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/84610d549f3c42259e2c43d002f3ecb1/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=U4b21AjPXFqUpVl5kDJvSBT6gavF4h5JvMw-3LaWurc"

# Ensure system directories exist
if not os.path.exists(CHECKPOINT_DIR):
    os.makedirs(CHECKPOINT_DIR)
    print(f"📁 Created sentinel system directory: {CHECKPOINT_DIR}")

# ------------------------------------------------------------------
# TEAMS NOTIFICATION LOGIC (Markdown Support)
# ------------------------------------------------------------------
def send_teams_notification(header_text, include_report=False):
    """
    Sends a message to Teams. 
    If include_report is True, it appends the actual Markdown report content.
    """
    final_message = header_text

    if include_report and REPORT_FILE.exists():
        try:
            with open(REPORT_FILE, "r", encoding="utf-8") as f:
                report_md = f.read()
            # Combine header with the report content for a well-formatted Teams post
            final_message = f"{header_text}\n\n---\n{report_md}"
        except Exception as e:
            print(f"⚠️ Could not read MD file for Teams: {e}")

    try:
        payload = {"text": final_message}
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(
            TEAMS_WEBHOOK_URL, 
            data=data, 
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req) as response:
            return response.getcode()
    except Exception as e:
        print(f"⚠️ Teams Notification Failed: {e}")

# ------------------------------------------------------------------
# CHECKPOINT PERSISTENCE
# ------------------------------------------------------------------
def get_last_row_count():
    if os.path.exists(ROW_CHECKPOINT):
        try:
            with open(ROW_CHECKPOINT, "r") as f:
                content = f.read().strip()
                return int(content) if content else 0
        except:
            return 0
    return 0

def save_row_count(count):
    with open(ROW_CHECKPOINT, "w") as f:
        f.write(str(count))

# ------------------------------------------------------------------
# CORE PIPELINE EXECUTION
# ------------------------------------------------------------------
def run_sentinel_pipeline(branch, sender):
    print(f"\n--- ⚡ SIGNAL RECEIVED: Branch [{branch}] from {sender} ---")
    
    try:
        print("🔍 Scanning XML configs...")
        extract_all(CS_PROJECT_PATH)
        
        print("📦 Aggregating and Fetching NuGet Metadata...")
        aggregate_packages()
        nuget_lookup()
        
        print("⚖️ Calculating Forensic Risk & Policy Sync...")
        risk_analyzer()
        run_watchtower()
        
        print("🤖 Generating Gemini Architectural Review...")
        ai_analysis() 
        
        print("📧 Dispatching Outlook Forensic Mail...")
        send_forensic_report()
        
        return True

    except Exception as e:
        print(f"❌ PIPELINE ERROR: {e}")
        send_teams_notification(f"❌ **Sentinel Error:** Pipeline failed for `{branch}`. Error: {str(e)}")
        return False

# ------------------------------------------------------------------
# MAIN WATCHDOG LOOP
# ------------------------------------------------------------------
def start_watchdog():
    print("🛡️ SAKETHA SENTINEL ACTIVE")
    print(f"📊 Monitoring: {EXCEL_PATH}")
    
    last_count = get_last_row_count()
    print(f"📝 Resuming from row: {last_count}")

    while True:
        try:
            if os.path.exists(EXCEL_PATH):
                # Bypass OneDrive locks by copying file
                shutil.copy2(EXCEL_PATH, TEMP_EXCEL)
                df = pd.read_excel(TEMP_EXCEL, engine='openpyxl')
                current_count = len(df)

                if current_count > last_count:
                    print(f"🔔 {current_count - last_count} new signal(s) detected.")
                    
                    for i in range(last_count, current_count):
                        row = df.iloc[i]
                        msg = str(row.get('Message', '')).lower().strip()
                        sender = row.get('Sender', 'Unknown User')

                        if "update" in msg:
                            branch = msg.split()[1] if len(msg.split()) > 1 else "main"
                            
                            # 1. Update Teams: Progress Started
                            send_teams_notification(f"⏳ **Sentinel 2.0:** Audit started for `{branch}` (Requested by **{sender}**)")
                            
                            # 2. Run Entire Forensic Pipeline
                            success = run_sentinel_pipeline(branch, sender)
                            
                            # 3. Update Teams: Full Markdown Report
                            if success:
                                header = f"✅ **Forensic Audit Complete**\nBranch: `{branch}`\nAuditor: `Sentinel AI`"
                                send_teams_notification(header, include_report=True)
                        
                        last_count = i + 1
                        save_row_count(last_count)
                
                if os.path.exists(TEMP_EXCEL):
                    os.remove(TEMP_EXCEL)
                        
        except PermissionError:
            pass # OneDrive busy
        except Exception as e:
            print(f"⚠️ Watchdog Heartbeat Error: {e}")
            
        time.sleep(5) 

if __name__ == "__main__":
    start_watchdog()