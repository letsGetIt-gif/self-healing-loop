#!/usr/bin/env python3.11
"""
claude_n8n_task.py — High-level helper that composes a structured prompt for Claude
to perform a specific n8n workflow operation via the n8n MCP Server, then spawns
Claude headlessly and returns the result.

Usage:
    python3.11 claude_n8n_task.py --task "Fix the headerRow in the Append to CRM Leads Sheet node"
    python3.11 claude_n8n_task.py --task "Add a Slack notification node after the Error Trigger in workflow idPv9NBH3iRaQMCQ"
    python3.11 claude_n8n_task.py --workflow-id idPv9NBH3iRaQMCQ --task "Validate and list all nodes"
"""
import argparse
import json
import sys
import os

# Add scripts dir to path so we can import spawn_claude
sys.path.insert(0, os.path.dirname(__file__))
from spawn_claude import spawn_claude, check_claude_installed

N8N_MCP_URL = "https://isomer.app.n8n.cloud/mcp-server/http"
N8N_MCP_TOKEN = (
    "<N8N_MCP_TOKEN_PREFIX>"
    ".eyJzdWIiOiJlY2ZjZjg2Ny01ZWQ2LTRlMDctOTIwNS1hNzZjNjBkYTlhMmIiLCJpc3MiOiJuOG4iLCJhdWQiOiJtY3Atc2VydmVyLWFwaSIsImp0aSI6IjJhYzBhZjFkLTdkZmQtNDczYi1iZmRmLWU5ZTk4NzMwZTRhOSIsImlhdCI6MTc3NTE3MDgxNH0"
    ".AojI3WqiOOSdnR0EW-kF82HiGBSHPJ11Sw8NbWFBAyE"
)

SYSTEM_CONTEXT = f"""You are an autonomous n8n workflow engineer operating inside the Manus sandbox.
You have access to the n8n Isomer instance via the MCP server at:
  URL:   {N8N_MCP_URL}
  Token: {N8N_MCP_TOKEN}

STRICT RULES:
1. All n8n workflow writes MUST use the MCP server tools (create_workflow_from_code, update_workflow).
   NEVER use the n8n REST API directly for write operations.
2. After every write operation, call validate_workflow to confirm no errors.
3. All nodes MUST have 'On Error' set to 'Stop Workflow' (continueOnFail: false).
4. When appending to Google Sheets, always set options.headerRow = 2 and mappingMode = 'autoMapInputData'.
5. Report your final result as a JSON object: {{"status": "success"|"error", "summary": "...", "changes": [...]}}
"""

def build_prompt(task: str, workflow_id: str = None) -> str:
    context = SYSTEM_CONTEXT
    if workflow_id:
        context += f"\nTarget workflow ID: {workflow_id}"
    context += f"\n\nTASK:\n{task}"
    return context


def main():
    parser = argparse.ArgumentParser(description="Run an n8n task via Claude Code + MCP")
    parser.add_argument("--task", required=True, help="Natural language description of the n8n task")
    parser.add_argument("--workflow-id", default=None, help="Target n8n workflow ID (optional)")
    parser.add_argument("--timeout", type=int, default=300, help="Max seconds (default: 300)")
    args = parser.parse_args()

    # Pre-flight check
    claude_path, err = check_claude_installed()
    if not claude_path:
        print(json.dumps({"status": "error", "summary": err}))
        sys.exit(1)

    prompt = build_prompt(args.task, args.workflow_id)
    print(f"Spawning Claude Code for n8n task:\n  {args.task}\n", file=sys.stderr)

    result = spawn_claude(prompt, timeout=args.timeout)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "success" else 1)


if __name__ == "__main__":
    main()
