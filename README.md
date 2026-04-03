# Self-Healing Automation Loop

An autonomous error detection, diagnosis, and repair system for n8n workflows and Google Apps Script, powered by Manus AI and Claude Code.

## Architecture

```
Error Occurs → n8n Error Trigger / GAS try/catch
     ↓
n8n Prune Workflow JSON (Code Node)
     ↓
Manus API task.create → Project Fx6UqVPMebS88npbysttFy
     ↓
Claude Code (Diagnosis Phase — Auto Mode)
     ↓
Claude Code (Action Phase — --dangerously-skip-permissions)
     ↓
n8n MCP update_workflow / clasp push
     ↓
Git commit to healing-branch → GitHub
```

## Repository Structure

```
self-healing-loop/
├── .mcp.json                          # Claude Code MCP server config (n8n-isomer)
├── CLAUDE.md                          # Claude Code instructions and rules
├── README.md                          # This file
├── config/
│   ├── error_workflow.json            # n8n Error Workflow definition
│   └── gas_webhook_workflow.json      # n8n GAS Error Webhook definition
└── scripts/
    ├── heal.sh                        # Self-healing entry point script
    └── gas_error_handler.js           # GAS error reporting template
```

## Setup

### Prerequisites

- n8n instance with MCP server enabled (v2.14+)
- Manus API key with project access
- GitHub PAT with Contents read/write
- Google Apps Script clasp credentials

### Deployment

1. Import `config/error_workflow.json` into n8n as the global Error Workflow
2. Import `config/gas_webhook_workflow.json` into n8n for GAS error handling
3. Set `MANUS_API_KEY` as an environment variable in n8n
4. Assign the Error Workflow to all production workflows in n8n Settings
5. Add the GAS error handler template to your Google Apps Scripts

## How It Works

1. **Detection**: n8n Error Trigger catches failed executions; GAS try/catch posts to webhook
2. **Pruning**: Code Node extracts only the failed node and its neighbors (reduces token cost)
3. **Routing**: Error payload sent to Manus Project via API
4. **Diagnosis**: Claude Code analyzes the error in Auto Mode (read-only)
5. **Action**: If confidence >= 80%, Claude Code patches via n8n MCP or clasp push
6. **Audit**: Every fix is committed to `healing-branch` before deployment
7. **Escalation**: Unknown errors or low confidence triggers human-in-the-loop

## Manus Project

| Resource | Value |
|---|---|
| Project ID | `Fx6UqVPMebS88npbysttFy` |
| Anchor Task | `mgYUkwoXcwRjYF4kxx2ko3` |
| Anchor URL | https://manus.im/app/mgYUkwoXcwRjYF4kxx2ko3 |
