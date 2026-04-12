#!/usr/bin/env python3.11
"""
spawn_claude.py — Headless Claude Code subprocess wrapper for Manus sandbox.

Usage:
    python3.11 spawn_claude.py --prompt "Your task here" [--timeout 300] [--workdir /path]
    python3.11 spawn_claude.py --prompt-file /path/to/prompt.txt [--timeout 300]

Returns JSON to stdout:
    {"status": "success", "output": "...", "exit_code": 0}
    {"status": "error",   "output": "...", "exit_code": 1, "stderr": "..."}
"""
import subprocess
import json
import sys
import os
import argparse
import shutil

def check_claude_installed():
    """Verify claude CLI is available and return its path."""
    path = shutil.which("claude")
    if not path:
        return None, "claude CLI not found. Install with: npm install -g @anthropic-ai/claude-code"
    return path, None

def spawn_claude(prompt: str, timeout: int = 300, workdir: str = None) -> dict:
    """
    Spawn Claude Code headlessly with --dangerously-skip-permissions.
    
    Args:
        prompt:   The task prompt to send to Claude.
        timeout:  Max seconds to wait for completion (default: 300).
        workdir:  Working directory for Claude to operate in (default: cwd).
    
    Returns:
        dict with keys: status, output, exit_code, stderr (on error)
    """
    claude_path, err = check_claude_installed()
    if not claude_path:
        return {"status": "error", "output": "", "exit_code": 127, "stderr": err}

    cmd = [
        claude_path,
        "--dangerously-skip-permissions",
        "-p", prompt
    ]

    env = os.environ.copy()
    # Ensure the Manus sandbox network is used (not any proxy override)
    env.pop("HTTP_PROXY", None)
    env.pop("HTTPS_PROXY", None)
    env.pop("http_proxy", None)
    env.pop("https_proxy", None)
    # Set ANTHROPIC_API_KEY if not already in environment
    if "ANTHROPIC_API_KEY" not in env:
        env["ANTHROPIC_API_KEY"] = "$ANTHROPIC_API_KEY"

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=workdir or os.getcwd(),
            env=env
        )
        if result.returncode == 0:
            return {
                "status": "success",
                "output": result.stdout.strip(),
                "exit_code": 0
            }
        else:
            return {
                "status": "error",
                "output": result.stdout.strip(),
                "exit_code": result.returncode,
                "stderr": result.stderr.strip()
            }
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "output": "",
            "exit_code": 124,
            "stderr": f"Claude process timed out after {timeout}s"
        }
    except Exception as e:
        return {
            "status": "error",
            "output": "",
            "exit_code": 1,
            "stderr": str(e)
        }


def main():
    parser = argparse.ArgumentParser(description="Spawn Claude Code headlessly from Manus sandbox")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt", type=str, help="Task prompt string")
    group.add_argument("--prompt-file", type=str, help="Path to a file containing the task prompt")
    parser.add_argument("--timeout", type=int, default=300, help="Max seconds to wait (default: 300)")
    parser.add_argument("--workdir", type=str, default=None, help="Working directory for Claude")
    args = parser.parse_args()

    if args.prompt_file:
        with open(args.prompt_file, "r") as f:
            prompt = f.read().strip()
    else:
        prompt = args.prompt

    result = spawn_claude(prompt, timeout=args.timeout, workdir=args.workdir)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "success" else 1)


if __name__ == "__main__":
    main()
