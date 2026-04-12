#!/usr/bin/env python3.11
"""
claude_zoho_task.py — High-level helper that composes a structured prompt for Claude
to perform a specific Zoho CRM operation via the Zoho MCP Server, then spawns
Claude headlessly and returns the result.

Usage:
    python3.11 claude_zoho_task.py --task "List all deal stages in the Deals module"
    python3.11 claude_zoho_task.py --task "Fetch the 10 oldest deals in stage 'New Call Attempt'"
    python3.11 claude_zoho_task.py --task "Add a note to deal ID 6730000001234567 saying 'Called, no answer'"
"""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from spawn_claude import spawn_claude, check_claude_installed

ZOHO_MCP_URL = "https://100kweek-919874067.zohomcp.com/mcp/14d8bc54a979cea9f48d895cd4a78bb8/message"

SYSTEM_CONTEXT = f"""You are an autonomous Zoho CRM engineer operating inside the Manus sandbox.
You have access to the Zoho CRM instance via the MCP server at:
  URL: {ZOHO_MCP_URL}

STRICT RULES:
1. All Zoho CRM operations MUST use the MCP server tools. NEVER call the Zoho REST API directly.
2. When querying deals, use COQL syntax. Always include a LIMIT clause.
3. When creating notes, Parent_Id must be: {{"id": <deal_id>, "module": {{"api_name": "Deals"}}}}
   (do NOT pass module as a plain string — this causes 400 MANDATORY_NOT_FOUND).
4. Phone numbers must be normalized to E.164 format (+1XXXXXXXXXX) before any lookup.
5. Report your final result as a JSON object: {{"status": "success"|"error", "summary": "...", "data": [...]}}
"""

def build_prompt(task: str) -> str:
    return f"{SYSTEM_CONTEXT}\n\nTASK:\n{task}"


def main():
    parser = argparse.ArgumentParser(description="Run a Zoho CRM task via Claude Code + MCP")
    parser.add_argument("--task", required=True, help="Natural language description of the Zoho task")
    parser.add_argument("--timeout", type=int, default=180, help="Max seconds (default: 180)")
    args = parser.parse_args()

    claude_path, err = check_claude_installed()
    if not claude_path:
        print(json.dumps({"status": "error", "summary": err}))
        sys.exit(1)

    prompt = build_prompt(args.task)
    print(f"Spawning Claude Code for Zoho task:\n  {args.task}\n", file=sys.stderr)

    result = spawn_claude(prompt, timeout=args.timeout)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "success" else 1)


if __name__ == "__main__":
    main()
