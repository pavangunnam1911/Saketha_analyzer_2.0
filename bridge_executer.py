import subprocess
import os
import json
import urllib.request
from pathlib import Path

# -----------------------------
# CONFIG
# -----------------------------
CS_PROJECT_PATH = r"C:\Users\pavan.g\source\repos\SaketaMigrator"
SENTINEL_MAIN_PATH = r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\main.py"

REPORT_FILE = Path(r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\ai_reports\Saketa_Forensic_Report.md")

TEAMS_WEBHOOK_URL = "https://default648ca8d938e944cabc2720e5a79ee8.59.environment.api.powerplatform.com:443/powerautomate/automations/direct/workflows/84610d549f3c42259e2c43d002f3ecb1/triggers/manual/paths/invoke?api-version=1&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=U4b21AjPXFqUpVl5kDJvSBT6gavF4h5JvMw-3LaWurc"


# -----------------------------
# HELPER: RUN COMMAND
# -----------------------------
def run_command(command, cwd):
    result = subprocess.run(command, cwd=cwd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()


# -----------------------------
# FORMAT REPORT FOR TEAMS
# -----------------------------
def format_report_for_teams():
    if not REPORT_FILE.exists():
        return "⚠️ Report not found."

    try:
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            content = f.read()

        # ⚠️ Power Automate + Teams hates very large payloads
        MAX_LEN = 25000
        if len(content) > MAX_LEN:
            content = content[:MAX_LEN] + "\n\n⚠️ (Report truncated due to size limit)"

        return content

    except Exception as e:
        return f"⚠️ Failed to read report: {e}"


# -----------------------------
# TEAMS NOTIFICATION (FIXED)
# -----------------------------
def send_teams_notification(message, include_report=False):
    final_message = message

    if include_report:
        report_text = format_report_for_teams()
        final_message = f"{message}\n\n---\n{report_text}"

    try:
        payload = {
            "text": final_message
        }

        data = json.dumps(payload).encode("utf-8")

        req = urllib.request.Request(
            TEAMS_WEBHOOK_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(req) as response:
            print(f"📣 Teams notified (status {response.getcode()})")

    except Exception as e:
        print(f"❌ Teams notification failed: {e}")


# -----------------------------
# MAIN AUTOMATION
# -----------------------------
def automate_sentinel():
    print("--- 🔍 Sentinel Branch Manager ---")
    
    # 1. Fetch branches
    print(f"Fetching branches from: {CS_PROJECT_PATH}")
    run_command("git fetch --all", CS_PROJECT_PATH)
    
    branches_raw = run_command("git branch -r", CS_PROJECT_PATH)
    branches = [b.strip() for b in branches_raw.split('\n') if 'origin/HEAD' not in b]
    
    print("\nAvailable Branches:")
    for idx, branch in enumerate(branches):
        print(f"[{idx}] {branch}")
    
    # 2. User Input
    choice = int(input("\nEnter the number of the branch you want to audit: "))
    selected_branch = branches[choice].replace("origin/", "")
    
    # 🔔 Notify Teams: Start
    send_teams_notification(
        f"⏳ Sentinel Audit Started\nBranch: {selected_branch}\nTriggered via Bridge Executor"
    )

    # 3. Checkout branch
    print(f"\n🔄 Switching C# Project to: {selected_branch}...")
    run_command(f"git checkout {selected_branch}", CS_PROJECT_PATH)
    run_command("git pull", CS_PROJECT_PATH)
    
    # 4. Run pipeline
    print(f"\n🚀 Launching Sentinel Analysis on {selected_branch}...")
    
    result = subprocess.run(
        f"python \"{SENTINEL_MAIN_PATH}\" --path \"{CS_PROJECT_PATH}\"",
        shell=True
    )

    # 5. Notify Teams: Completion
    if result.returncode == 0:
        send_teams_notification(
            f"✅ Sentinel Audit Completed\nBranch: {selected_branch}\nStatus: SUCCESS",
            include_report=True
        )
    else:
        send_teams_notification(
            f"❌ Sentinel Audit Failed\nBranch: {selected_branch}"
        )


# -----------------------------
# ENTRY
# -----------------------------
if __name__ == "__main__":
    automate_sentinel()