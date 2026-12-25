---
name: privacy-review
description: Review pending changes for health-data and credential leaks (logs, committed data, third-party calls, unencrypted storage). Use before committing anything that touches data flow, storage, logging or network, or when the user types /privacy-review.
allowed-tools: Read, Grep, Glob, Bash(git status:*), Bash(git diff:*), Bash(git ls-files:*), Bash(git check-ignore:*)
---

# Privacy review

This app handles intimate health data and live Garmin session tokens. Review the pending work and
report leaks. This skill is read-only: report findings, do not fix them unless asked.

## Scope

Staged and unstaged changes (`git diff HEAD`, `git status`) and untracked files. If nothing is pending,
review the files named by the user, or the whole repo with `git ls-files`.

## Checklist

1. **Sensitive files tracked or staged**: anything under `.local/`, `garmin_tokens*`, `*_dump.json`,
   `.env*` (except `.env.example`). Confirm with `git ls-files` and `git check-ignore -v`.
2. **Values in output**: `print`, logging, f-strings in exceptions, `repr`, tracebacks and test
   assertions that could show a date, a cycle value, a token, an email or a password. Only types and
   booleans may be printed.
3. **Real data in the repo**: fixtures, tests, docs or comments that look copied from a real Garmin
   response. Test data must be invented.
4. **Outbound network**: new HTTP clients, SDKs or hosts other than Garmin Connect. Flag analytics,
   error trackers, hosted fonts or CDNs, and any hosted LLM call that could receive health data.
   The one other destination allowed is the push of the encrypted file by `app/sftp_publisher.py`:
   flag anything else that starts `ssh` or `sftp`, anything pushed besides the encrypted file, and
   the server's real name written anywhere in the repo (`docs/pi-setup.md` uses placeholders).
5. **Storage**: health data or tokens written to disk, a database or browser storage without encryption
   at rest; world-readable file modes (tokens and dumps should be `0o600`, directories `0o700`).
6. **Credentials**: a password persisted or logged; secrets in config, code or URLs.
7. **Garmin access**: any use of `garminconnect` outside `app/garmin_client.py`, or any write method
   (journal, calendar, settings) exposed.
8. **Exposure**: endpoints without authentication, permissive CORS, health data in URLs or query strings,
   debug modes, verbose error responses.

## Report

Group findings by severity: **Blocker** (data or secret would leak), **Should fix**, **Note**. Give each
as `path:line`, what is wrong, and the smallest fix. Never quote a sensitive value in the report. End with
one line: safe to commit, or not.
