# Architecture: Claude Code as Primary Code Engine

## Design Principle

Claude Code writes all code for all activities. The Manus coordinator handles credential retrieval, routing decisions, and result verification. Claude Code handles implementation.

```
Manus Coordinator
    │
    ├── 1. Retrieves credentials from Secret Manager
    ├── 2. Determines service routing (MCP vs REST vs Apps Script)
    ├── 3. Builds prompt with credentials + routing + context
    │
    └── Spawns Claude Code
            │
            ├── Writes code (Python, JavaScript, bash, n8n JSON)
            ├── Executes against target services
            ├── Returns structured JSON result
            │
            └── Manus verifies result and updates soul.md
```

## Why Claude Code Runs Inside Manus Sandbox

Claude Code's native Anthropic environment blocks all outbound network requests. The Manus Ubuntu sandbox has unrestricted internet access. By spawning Claude Code as a subprocess inside Manus, it inherits network permissions.

| Environment | Network Access | Latency to APIs |
|---|---|---|
| Manus Sandbox | Unrestricted | 60–900ms |
| Claude Native | Blocked | N/A (403 on all calls) |

## Two-Token Architecture

n8n uses two separate JWT tokens with different audiences:

| Token | Audience | Purpose | Secret Manager ID |
|---|---|---|---|
| REST API Key | `public-api` | GET/PUT/POST to `/api/v1/` endpoints | `n8n-rest-api-key` |
| MCP Token | `mcp-server-api` | MCP tool calls (validate, create, inspect) | `n8n-mcp-token` |

The `N8N_API_KEY` environment variable contains the MCP token, NOT the REST key. Always retrieve the REST key from Secret Manager separately.

## Credential Flow

```
Secret Manager ──(coordinator retrieves)──> Manus Coordinator
                                                │
                                                ├── Injects into Claude Code prompt
                                                │
                                                └── Claude Code uses credentials
                                                    to call services directly
```

Claude Code never retrieves credentials itself. The coordinator always pre-fetches and passes them in the prompt. This eliminates wasted tokens on auth debugging.
