---
name: claude-mcp-coordinator
description: Spawns Claude Code to write and execute all code across the tech stack. Eliminates overhead by pre-loading credentials, routing rules, and failure patterns. MUST read before any task involving n8n, Zoho, Google Sheets, Apps Script, Secret Manager, Supabase, or PostgreSQL.
---

# Claude Code Coordinator

Claude Code writes all code. The coordinator's only job is to hand it credentials, tell it which service to hit, and verify the result.

## The 5 Overhead Killers

These are the actual patterns that waste tokens. Every rule below exists to prevent one of these:

1. **Auth guessing** — subtask tries MCP token on REST endpoint (or vice versa), gets 401, burns 3-5 retries
2. **Browser fallback** — subtask can't find credentials, opens browser, wastes 10+ minutes
3. **Wrong service** — subtask uses MCP to push JSON (slow) when REST API does it in one curl
4. **Secret Manager round-trips** — subtask spends tokens retrieving credentials it could have been handed
5. **Repeated mistakes** — subtask hits specifyBody:json crash, or forgets to strip versionId before PUT

---

## Credential Handoff (Coordinator Does This, Not Claude)

The coordinator retrieves ALL needed credentials before spawning Claude Code and injects them into the prompt. Claude Code never touches Secret Manager.

### Always Pass These

```
N8N_REST_KEY:    <from Secret Manager: n8n-rest-api-key>
N8N_INSTANCE:    https://isomer.app.n8n.cloud
N8N_MCP_TOKEN:   <from Secret Manager: n8n-mcp-token>
N8N_MCP_URL:     https://isomer.app.n8n.cloud/mcp-server/http
```

**These are two different tokens.** REST key has `aud: public-api`. MCP token has `aud: mcp-server-api`. Using the wrong one returns 401.

### Pass When Needed

| Credential | Tasks That Need It | Secret Manager ID |
|---|---|---|
| Supabase MCP URL | Supabase schema, SQL, table ops | Direct: `https://mcp.supabase.com/mcp?project_ref=lmkkwsimbsuvhqrbcnbl` |
| Zoho MCP URL | Zoho field discovery, record search | `zoho-mcp-server-url` |
| Apps Script Web App URL | Sheet writes via GAS | `apps-script-web-app-url` |
| OpenWebNinja API Key | Zillow property data | `openweb-ninja-api-key` |
| Google OAuth Access Token | CLASP push/pull, Sheets API | Refresh from `~/.clasprc.json` |
| Service Account Key | Direct Sheets API reads/writes | `sheets-service-account-key` |
| CRM Leads Sheet ID | Any sheet operation | `google-sheet-crm-leads` |

### Locked in n8n Vault (Can't Extract — Use n8n Nodes Instead)

| Credential | n8n Credential ID | What To Do |
|---|---|---|
| Supabase Postgres password | `RlutiEysnOS9EtI1` | Build as n8n Postgres node referencing this ID, or retrieve from Secret Manager: `supabase-postgres-password` (once user adds it) |
| smrtphone.io API key | `izgwh5t2LAMvG2mj` | Build as n8n HTTP Request with predefinedCredentialType |
| Gemini PaLM API key | `9tn9UFdkG7q36qPd` | Build as n8n Gemini Chat Model node |
| Zoho OAuth2 | `8YXzjygMF9dcEZus` | Build as n8n HTTP Request with oAuth2Api credential |
| Supabase API key | `fP9t5qnl6R7913SO` | Build as n8n Supabase node |

**Never try to extract these.** Build the operation as an n8n workflow node that references the credential by ID.

---

## Service Routing (One Answer Per Operation)

### n8n

| I need to... | Use | Call |
|---|---|---|
| Read workflow JSON | REST | `GET /api/v1/workflows/{id}` |
| Push updated workflow | REST | `PUT /api/v1/workflows/{id}` |
| Activate workflow | REST | `POST /api/v1/workflows/{id}/activate` |
| Check execution status | REST | `GET /api/v1/executions/{id}` |
| Inspect execution node-by-node | MCP | `get_execution` tool (has full runData) |
| Validate after changes | MCP | `validate_workflow` tool |
| Create from TypeScript | MCP | `create_workflow_from_code` tool |
| Search across workflows | MCP | `search_workflows` tool |

### Zoho CRM

| I need to... | Use | Why |
|---|---|---|
| Discover fields/modules | MCP | Schema exploration |
| Search records (fuzzy) | MCP | Better search tools |
| Read record details | MCP | Quick single lookups |
| COQL bulk query | n8n HTTP node | Uses existing OAuth2 credential `8YXzjygMF9dcEZus` |
| Create/update records | n8n HTTP node | Same OAuth2 credential |
| Add notes | n8n HTTP node | Same OAuth2 credential |

### Google Sheets

| I need to... | Use | Why |
|---|---|---|
| Insert/delete columns | Apps Script web app | Runs under user's auth |
| Read headers/status | Apps Script web app | No token management |
| Write structured data | Apps Script web app | Handles column mapping |
| Direct read (if SA has access) | Sheets API + service account | Fastest path |

### Supabase / PostgreSQL

| I need to... | Use | Why |
|---|---|---|
| Create/alter tables (DDL) | Supabase MCP | `execute_sql` tool — bypasses pooler DDL issue |
| Single table schema check | Supabase MCP | `list_tables`, `get_table_schema` tools |
| Bulk audit (multi-table schemas, row counts, data samples) | Direct SQL via psql | Faster than MCP for read-only multi-table inspection |
| Query data (SELECT) | Supabase MCP or n8n Postgres node | MCP for ad-hoc, n8n node for workflow context |
| Insert/update from workflow | n8n Postgres node (credential `RlutiEysnOS9EtI1`) | Uses existing credential |
| Manage RLS policies | Supabase MCP | `apply_migration` tool |
| Manage storage buckets | Supabase MCP | `list_storage_buckets` tool |

### Everything Else

| I need to... | Use |
|---|---|
| Push/pull Apps Script code | CLASP CLI (refresh token first) |
| Read/write secrets | Secret Manager REST API |

---

## Spawn Protocol

### One-Time Setup (per sandbox session)

```bash
bash /home/ubuntu/skills/claude-mcp-coordinator/scripts/install_claude.sh
```

### Prompt Structure

Every prompt follows this exact format. No variation.

```
CREDENTIALS:
N8N_REST_KEY: <value>
N8N_MCP_TOKEN: <value>
<any other credentials needed for this task>

ROUTING:
1. <step> → <service>
2. <step> → <service>

CONTEXT:
- Workflow ID: RxFkUWiGnAdh9gIs
- Current versionId: 519c795e
- <any other relevant state from soul.md>

TASK:
<what to do>

RULES:
- GET workflow → save backup → modify → PUT (never skip backup)
- Strip id, createdAt, updatedAt, versionId from settings before PUT
- PUT body MUST include "name" field
- After PUT → POST activate → MCP validate_workflow
- HTTP Request nodes calling Apps Script: specifyBody="string" not "json"
- Pre-compute complex payloads in Code nodes, not HTTP Request expressions

OUTPUT:
Return JSON: {"status": "success"|"error", "summary": "...", "changes": [...]}
```

### Example: Add a Wait Node to Workflow

```python
from spawn_claude import spawn_claude

result = spawn_claude(
    prompt="""
CREDENTIALS:
N8N_REST_KEY: eyJhbG...full_key_here
N8N_MCP_TOKEN: eyJhbG...full_token_here
N8N_MCP_URL: https://isomer.app.n8n.cloud/mcp-server/http

ROUTING:
1. GET workflow → REST API
2. Add Wait node in Python → local
3. PUT workflow → REST API
4. Activate → REST API
5. Validate → MCP

CONTEXT:
- Workflow: RxFkUWiGnAdh9gIs
- Insert between: "Zoho Search Deal" → "Zoho Create Note"
- Wait duration: 8 seconds

TASK:
Add a Wait node (n8n-nodes-base.wait, v1.1) with 8-second time interval
between Zoho Search Deal and Zoho Create Note.

RULES:
- GET → backup → modify → PUT
- Strip id, createdAt, updatedAt, versionId from settings
- PUT body must include "name" field
- After PUT → activate → validate

OUTPUT:
{"status": "success"|"error", "summary": "...", "changes": [...]}
""",
    timeout=300
)
```

---

## Hard-Won Rules (Prevent Repeated Failures)

### n8n
- **Two tokens exist.** REST key (`aud: public-api`) ≠ MCP token (`aud: mcp-server-api`). Wrong one = 401.
- **PUT deactivates the workflow.** Always POST activate after PUT.
- **specifyBody: "json" crashes workflows** when body has complex expressions. Always use `"string"`.
- **Respond to Webhook** must be on output[0] (main branch). Parallel branch = silent failure.
- **executeOnce: true** on final HTTP node when multiple BANT branches feed into it.
- **Backup before every PUT.** Destructive PUTs have erased connections when payloads were malformed.

### Zoho
- **Always API v8**: `https://www.zohoapis.com/crm/v8/` — never v2, v3, v5, v6.
- **Phone normalization**: `.replace(/\D/g, '').slice(-10)` — Zoho stores 10-digit US format.
- **Phone fields are on Contacts**, not Deals: `Contact_Name.Phone`, `Contact_Name.Mobile`.
- **Notes Parent_Id**: `{"id": <deal_id>, "module": {"api_name": "Deals"}}` — never a plain string.
- **COQL**: always include LIMIT clause.

### Google Sheets / Apps Script
- **CLASP token expires.** Refresh via `~/.clasprc.json` → `https://oauth2.googleapis.com/token` before every use.
- **Each `clasp deploy` creates a new deployment ID.** Old IDs remain valid. Track all IDs.
- **Sheets API 404 from sandbox**: CLASP OAuth may lack spreadsheets scope. Use Apps Script web app as bridge.
- **Apps Script doGet**: null-check `e.parameter` before accessing properties.

### Supabase / PostgreSQL
- **Two connection paths exist:**
  - **Direct**: `db.lmkkwsimbsuvhqrbcnbl.supabase.co`, port `5432`, user `postgres`
  - **Pooler**: `aws-0-us-west-2.pooler.supabase.com`, port `6543` (used by n8n credential)
- **DDL through pooler fails silently.** Use Supabase MCP `execute_sql` for CREATE TABLE / ALTER TABLE.
- **Supabase MCP** handles DDL, schema inspection, RLS, and storage — preferred over direct SQL for admin ops.
- **Project ref**: `lmkkwsimbsuvhqrbcnbl`
- **Dashboard**: `https://lmkkwsimbsuvhqrbcnbl.supabase.co`

---

## MCP Endpoints

| Service | URL | Auth |
|---|---|---|
| n8n | `https://isomer.app.n8n.cloud/mcp-server/http` | `Authorization: Bearer <N8N_MCP_TOKEN>` |
| Zoho | From Secret Manager: `zoho-mcp-server-url` | Session-based |
| Supabase | `https://mcp.supabase.com/mcp?project_ref=lmkkwsimbsuvhqrbcnbl` | OAuth flow via `claude /mcp` (one-time auth) |
