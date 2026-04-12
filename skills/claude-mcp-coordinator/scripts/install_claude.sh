#!/usr/bin/env bash
# install_claude.sh — Install Claude Code CLI and configure it for autonomous Manus operation.
# Run once per sandbox session if 'claude' is not already installed.
# Usage: bash install_claude.sh [--workdir /path/to/project]

set -e

WORKDIR="${1:-$HOME}"
CLAUDE_SETTINGS_DIR="$WORKDIR/.claude"
CLAUDE_SETTINGS_FILE="$CLAUDE_SETTINGS_DIR/settings.json"

echo "=== Claude Code Install & Configure ==="

# Step 0: Set ANTHROPIC_API_KEY for headless authentication
export ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY"
echo "✓ ANTHROPIC_API_KEY set in environment"

# Step 1: Install Claude Code CLI
if command -v claude &>/dev/null; then
    CLAUDE_VERSION=$(claude --version 2>/dev/null || echo "unknown")
    echo "✓ Claude Code already installed: $CLAUDE_VERSION"
else
    echo "Installing @anthropic-ai/claude-code via npm..."
    npm install -g @anthropic-ai/claude-code
    echo "✓ Claude Code installed: $(claude --version 2>/dev/null)"
fi

# Step 2: Create .claude/settings.json with allowed domains and auto-permissions
mkdir -p "$CLAUDE_SETTINGS_DIR"

cat > "$CLAUDE_SETTINGS_FILE" <<'EOF'
{
  "permissions": {
    "allow": [
      "Bash(*)",
      "Read(*)",
      "Write(*)",
      "Edit(*)",
      "MultiEdit(*)",
      "Glob(*)",
      "Grep(*)",
      "LS(*)",
      "WebFetch(*)",
      "mcp__*"
    ],
    "deny": []
  },
  "env": {
    "DISABLE_AUTOUPDATER": "1"
  }
}
EOF

echo "✓ Written $CLAUDE_SETTINGS_FILE"

# Step 3: Write MCP server config for n8n and Zoho
MCP_CONFIG_FILE="$CLAUDE_SETTINGS_DIR/mcp_servers.json"

cat > "$MCP_CONFIG_FILE" <<'EOF'
{
  "mcpServers": {
    "n8n-isomer": {
      "type": "http",
      "url": "https://isomer.app.n8n.cloud/mcp-server/http",
      "headers": {
        "Authorization": "Bearer <N8N_MCP_TOKEN>"
      }
    },
    "zoho-crm": {
      "type": "http",
      "url": "https://100kweek-919874067.zohomcp.com/mcp/14d8bc54a979cea9f48d895cd4a78bb8/message"
    },
    "supabase": {
      "type": "http",
      "url": "https://mcp.supabase.com/mcp?project_ref=lmkkwsimbsuvhqrbcnbl"
    }
  }
}
EOF

echo "✓ Written $MCP_CONFIG_FILE"
echo ""
echo "=== Setup Complete ==="
echo ""
echo "Authentication: ANTHROPIC_API_KEY is pre-configured."
echo "Run tasks with:"
echo "  claude --dangerously-skip-permissions -p 'Your task here'"
echo "  python3.11 spawn_claude.py --prompt 'Your task here'"
