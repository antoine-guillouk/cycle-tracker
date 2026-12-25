#!/usr/bin/env python3
"""PreToolUse hook: block tool calls that would expose health data, Garmin tokens or SSH keys.

Second layer next to the deny rules in settings.json. Unlike them, it also catches
Bash commands (``cat sync/.local/...``) and search patterns. Exit code 2 blocks
the call and sends the message on stderr back to Claude.
"""

import json
import re
import sys

# `garmin_schema.json` holds keys and types only, so it is the one safe file in .local/.
# The whole path is removed before matching; any other path in the same value still counts.
ALLOWED = re.compile(r"""[^\s'"=]*garmin_schema\.json""")

SENSITIVE = re.compile(
    r"""
    (?:^|[/\s'"=])\.local(?:[/\s'"]|$)       # .local/ directory
    | garmin_tokens                          # session tokens
    | _dump\.json                            # full Garmin responses
    | (?:^|[/\s'"=])\.env(?!\.example)(?:\.[\w.-]+)?(?:[\s'"]|$)  # .env, .env.local, not .env.example
    | (?:^|[/\s'"=])\.ssh(?:[/\s'"]|$)       # SSH keys: one of them can change what the Pi serves
    """,
    re.VERBOSE,
)

CHECKED_FIELDS = ("file_path", "notebook_path", "path", "pattern", "glob", "command")

# Commands that reveal the data key or move the Garmin tokens: for the account owner, in a terminal.
SECRET_COMMANDS = re.compile(r"cycle_sync\s+(?:show-key|import-tokens)\b")

# Reaching the Pi: logging in, copying files, deploying the app, or making the sync push. The Pi
# serves the code that uses the key, so only the owner changes what it serves (ADR 0010). The programs
# count only where a command starts, so that a commit message or a search can still name them.
REMOTE_COMMANDS = re.compile(
    r"""
    (?:^|[;&|(`\n]|\$\(|-c\s+["'])                    # where a command starts
    \s*
    (?:(?:sudo|env|exec|command|nohup|time|xargs)\s+(?:-\S+\s+)*|\w+=\S*\s+)*  # wrappers, VAR=x
    (?:\S*/)?                                       # any path to the program
    (?:ssh|sftp|scp|rsync)
    (?=\s|$|[;&|)"'])
    | CYCLE_PUSH_TARGET\s*=                         # making the sync push
    | export\s+CYCLE_PUSH_TARGET\b
    | --push-target\b                               # making the daily job push
    """,
    re.VERBOSE,
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command")
    if isinstance(command, str) and SECRET_COMMANDS.search(command):
        print(
            "Blocked: show-key and import-tokens reveal or move secrets and are run by the "
            "account owner in a terminal. See CLAUDE.md.",
            file=sys.stderr,
        )
        return 2
    if isinstance(command, str) and REMOTE_COMMANDS.search(command):
        print(
            "Blocked: connecting to the Pi, deploying the app and pushing the data file are "
            "the owner's, in a terminal (ADR 0010). See CLAUDE.md.",
            file=sys.stderr,
        )
        return 2
    for field in CHECKED_FIELDS:
        value = tool_input.get(field)
        if not isinstance(value, str):
            continue
        if SENSITIVE.search(ALLOWED.sub("", value)):
            print(
                f"Blocked: `{field}` targets health data, Garmin tokens or SSH keys (.local/, "
                "garmin_tokens*, *_dump.json, .env*, .ssh/). Read sync/.local/garmin_schema.json "
                "for the data shape, or run /garmin-check. See CLAUDE.md.",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
