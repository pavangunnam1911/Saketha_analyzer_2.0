import subprocess
import os

# Define your paths
CS_PROJECT_PATH = r"C:\Users\pavan.g\source\repos\SaketaMigrator"
SENTINEL_MAIN_PATH = r"C:\Users\pavan.g\saketha_tool_analyzer_2.0\sentinel\main.py"

def run_command(command, cwd):
    result = subprocess.run(command, cwd=cwd, shell=True, capture_output=True, text=True)
    return result.stdout.strip()

def automate_sentinel():
    print("--- 🔍 Sentinel Branch Manager ---")
    
    # 1. Get Branches from C# Repo
    print(f"Fetching branches from: {CS_PROJECT_PATH}")
    run_command("git fetch --all", CS_PROJECT_PATH)
    
    # List remote branches (origin/...)
    branches_raw = run_command("git branch -r", CS_PROJECT_PATH)
    branches = [b.strip() for b in branches_raw.split('\n') if 'origin/HEAD' not in b]
    
    print("\nAvailable Branches:")
    for idx, branch in enumerate(branches):
        print(f"[{idx}] {branch}")
    
    # 2. User Input
    choice = int(input("\nEnter the number of the branch you want to audit: "))
    selected_branch = branches[choice].replace("origin/", "")
    
    # 3. Switch (Clone/Checkout) the Branch
    print(f"\n🔄 Switching C# Project to: {selected_branch}...")
    run_command(f"git checkout {selected_branch}", CS_PROJECT_PATH)
    run_command("git pull", CS_PROJECT_PATH) # Ensure it's the latest version
    
    # 4. Trigger the Python Process
    print(f"\n🚀 Launching Sentinel Analysis on {selected_branch}...")
    # We pass the C# path as an argument so main.py knows where to look
    subprocess.run(f"python \"{SENTINEL_MAIN_PATH}\" --path \"{CS_PROJECT_PATH}\"", shell=True)

if __name__ == "__main__":
    automate_sentinel()