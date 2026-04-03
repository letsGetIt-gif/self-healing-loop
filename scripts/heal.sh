#!/usr/bin/env bash
# Self-Healing Loop Entry Point
# Called by Manus when an error payload is received from n8n or Google Apps Script.
#
# Usage: ./scripts/heal.sh "<error_payload_json>"
#
# This script:
# 1. Ensures we are on the healing-branch
# 2. Invokes Claude Code with the error payload
# 3. Claude Code uses the n8n MCP server to diagnose and patch

set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$REPO_DIR"

ERROR_PAYLOAD="${1:-}"

if [ -z "$ERROR_PAYLOAD" ]; then
  echo "ERROR: No error payload provided."
  echo "Usage: $0 '<error_payload_json>'"
  exit 1
fi

# Ensure we are on healing-branch
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "healing-branch" ]; then
  echo "Switching to healing-branch..."
  git checkout healing-branch 2>/dev/null || git checkout -b healing-branch
fi

# Pull latest
git pull origin healing-branch --rebase 2>/dev/null || true

echo "============================================"
echo "  SELF-HEALING LOOP ACTIVATED"
echo "  $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "============================================"

# Phase 1: Diagnosis (Auto Mode — read-only)
echo "[Phase 1] Diagnosing error..."
DIAGNOSIS=$(claude -p "Analyze this error and determine the root cause. Do NOT make any changes yet, only diagnose.

Error Payload:
$ERROR_PAYLOAD

Respond with:
1. Root cause analysis
2. Affected component (n8n node name or GAS function)
3. Proposed fix
4. Confidence level (0-100%)" --allowedTools "Read,Bash(git log:*),Bash(git diff:*)" 2>&1)

echo "$DIAGNOSIS"

# Extract confidence (simple grep for percentage)
CONFIDENCE=$(echo "$DIAGNOSIS" | grep -oP '\d+%' | tail -1 | tr -d '%')
CONFIDENCE=${CONFIDENCE:-0}

echo "[Phase 1] Diagnosis complete. Confidence: ${CONFIDENCE}%"

if [ "$CONFIDENCE" -lt 80 ]; then
  echo "[ESCALATION] Confidence below 80%. Requesting human review."
  echo "Diagnosis output saved to /tmp/healing_diagnosis.txt"
  echo "$DIAGNOSIS" > /tmp/healing_diagnosis.txt
  exit 2  # Exit code 2 = escalation needed
fi

# Phase 2: Action (--dangerously-skip-permissions — write access)
echo "[Phase 2] Applying fix with write permissions..."
claude -p "Apply the fix you diagnosed. Use the n8n MCP server tools to update the workflow or use clasp to push GAS fixes.

Original Error:
$ERROR_PAYLOAD

Your Diagnosis:
$DIAGNOSIS

Steps:
1. Make the code/workflow change
2. Git commit the change to healing-branch with a descriptive message
3. Deploy the fix (update_workflow for n8n, clasp push for GAS)
4. Validate the fix (validate_workflow for n8n)" --dangerously-skip-permissions

# Phase 3: Commit and push
echo "[Phase 3] Pushing healing-branch to GitHub..."
git push origin healing-branch

echo "============================================"
echo "  SELF-HEALING COMPLETE"
echo "  $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
echo "============================================"
