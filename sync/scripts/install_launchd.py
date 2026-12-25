"""Render the launchd job for the daily sync. Run from ``sync/``:

    uv run python -m scripts.install_launchd
    uv run python -m scripts.install_launchd --push-target ALIAS

Writes ``~/Library/LaunchAgents/com.cycle-tracker.sync.plist`` and creates the log folder, then
prints the ``launchctl`` commands to load or remove the job. It does not load the job itself: loading
it runs the sync once straight away, which calls Garmin.

With ``--push-target``, the job also pushes the encrypted file after each sync. ``ALIAS`` is a host
alias of the ssh configuration; the host itself is never written here.
"""

import argparse
import shutil
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from app.sftp_publisher import is_host_alias

LABEL = "com.cycle-tracker.sync"
SYNC_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SYNC_DIR / "launchd" / f"{LABEL}.plist.template"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
LOG_DIR = Path.home() / "Library" / "Logs" / "cycle-tracker"


def render(template: str, uv: Path, sync_dir: Path, log_dir: Path, push_target: str = "") -> str:
    """Fill the template's placeholders with XML-escaped values. No push target: no push."""
    return (
        template.replace("{{UV}}", escape(str(uv)))
        .replace("{{SYNC_DIR}}", escape(str(sync_dir)))
        .replace("{{LOG_DIR}}", escape(str(log_dir)))
        .replace("{{PUSH_TARGET}}", escape(push_target))
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="install_launchd")
    parser.add_argument("--push-target", default="", metavar="ALIAS")
    push_target: str = parser.parse_args(argv).push_target
    if push_target and not is_host_alias(push_target):
        print("installed: False (the push target must be a host alias of the ssh configuration)")
        return 1

    uv = shutil.which("uv")
    if uv is None:
        print("installed: False (uv not found on PATH)")
        return 1
    LOG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_text(
        render(TEMPLATE.read_text(encoding="utf-8"), Path(uv), SYNC_DIR, LOG_DIR, push_target),
        encoding="utf-8",
    )
    print("installed: True")
    print(f"pushes after each sync:            {bool(push_target)}")
    print(f"load it (runs the sync once now):  launchctl bootstrap gui/$(id -u) {PLIST}")
    print(f"remove it:                         launchctl bootout gui/$(id -u)/{LABEL}")
    print(f"log:                               {LOG_DIR / 'sync.log'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
