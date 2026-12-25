"""Jalon 1 : vérifie ce que Garmin Connect renvoie sur le cycle.

À lancer depuis ``sync/`` dans un vrai terminal, avec la personne titulaire du compte :

    uv run python -m scripts.garmin_spike

Écrit dans ``sync/.local/`` (ignoré par git) :
- ``garmin_tokens/``      jetons de session, réutilisés aux lancements suivants
- ``garmin_dump.json``    réponses complètes (données de santé, à ne pas partager)
- ``garmin_schema.json``  structure seule (clés et types, aucune valeur)
"""

import json
import os
from datetime import date, timedelta
from getpass import getpass
from pathlib import Path
from typing import Any

from app.garmin_client import MAX_CALENDAR_DAYS, GarminAuthError, GarminReader

LOCAL_DIR = Path(__file__).resolve().parent.parent / ".local"
TOKEN_DIR = LOCAL_DIR / "garmin_tokens"
DUMP_FILE = LOCAL_DIR / "garmin_dump.json"
SCHEMA_FILE = LOCAL_DIR / "garmin_schema.json"


def connect() -> GarminReader:
    if TOKEN_DIR.exists():
        try:
            reader = GarminReader.from_tokens(str(TOKEN_DIR))
            print("Session reprise depuis les jetons enregistrés.")
            return reader
        except GarminAuthError:
            # Se reconnecter à l'aveugle aggrave un blocage temporaire de Garmin (429).
            print("Les jetons enregistrés n'ont pas permis de reprendre la session")
            print("(expirés, refusés, ou Garmin injoignable). Ctrl+C pour réessayer plus tard.")
    print("Connexion à Garmin Connect (le mot de passe n'est pas enregistré).")
    email = input("Email Garmin : ").strip()
    password = getpass("Mot de passe Garmin : ")
    return GarminReader.from_credentials(
        email, password, lambda: input("Code de vérification (MFA) : ").strip(), str(TOKEN_DIR)
    )


def report_tokens(reader: GarminReader) -> None:
    if not reader.has_refresh_token:
        print("ATTENTION : Garmin n'a pas délivré de jeton de rafraîchissement,")
        print("la session ne pourra pas être reprise sans mot de passe.")
    elif not reader.tokens_saved(str(TOKEN_DIR)):
        print(f"ATTENTION : les jetons n'ont pas pu être enregistrés dans {TOKEN_DIR}.")
    else:
        print(f"Jetons enregistrés dans {TOKEN_DIR}.")


def schema(value: Any) -> Any:
    """Structure d'une réponse : clés et types, sans aucune valeur."""
    if isinstance(value, dict):
        return {key: schema(item) for key, item in value.items()}
    if isinstance(value, list):
        return [schema(value[0]), f"... {len(value)} élément(s)"] if value else []
    return type(value).__name__


def write_private(path: Path, data: Any) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main() -> None:
    LOCAL_DIR.mkdir(mode=0o700, exist_ok=True)
    reader = connect()
    report_tokens(reader)

    today = date.today()
    start = today - timedelta(days=MAX_CALENDAR_DAYS // 2)
    end = start + timedelta(days=MAX_CALENDAR_DAYS - 1)
    calls = {
        "day": lambda: reader.day(today),
        "calendar": lambda: reader.calendar(start, end),
        "last_confirmed": lambda: reader.last_confirmed(today),
        "cycle_summary": lambda: reader.cycle_summary(today),
        "reports": lambda: reader.reports(today),
    }

    dump: dict[str, Any] = {}
    for name, call in calls.items():
        try:
            dump[name] = call()
            print(f"  ok      {name}")
        except Exception as err:
            dump[name] = {"_error": type(err).__name__}
            print(f"  échec   {name} ({type(err).__name__})")

    write_private(DUMP_FILE, dump)
    write_private(SCHEMA_FILE, schema(dump))
    print(f"\nRéponses complètes : {DUMP_FILE}")
    print(f"Structure seule    : {SCHEMA_FILE}")


if __name__ == "__main__":
    main()
