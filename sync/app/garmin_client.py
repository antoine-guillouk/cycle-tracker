"""Accès en lecture seule aux données de cycle de Garmin Connect.

Seul module autorisé à importer ``garminconnect``. La librairie expose aussi
des méthodes d'écriture (journal, calendrier, réglages) : elles ne sont
volontairement pas relayées ici.
"""

from collections.abc import Callable
from datetime import date
from typing import Any

from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
    GarminConnectTooManyRequestsError,
)
from garminconnect.client import token_file_path

GarminAuthError = GarminConnectAuthenticationError
GarminRateLimitError = GarminConnectTooManyRequestsError
GarminConnectionError = GarminConnectConnectionError

# Garmin refuse les fenêtres de calendrier de plus de 90 jours inclus.
MAX_CALENDAR_DAYS = 90


def read_saved_tokens(tokenstore_path: str) -> str:
    """JSON of the tokens saved by a previous login, to move them elsewhere.

    The content is a secret: the caller must neither print nor log it.
    """
    return token_file_path(tokenstore_path).read_text(encoding="utf-8")


class GarminReader:
    def __init__(self, client: Garmin) -> None:
        self._client = client

    @classmethod
    def from_tokens(cls, tokenstore: str) -> "GarminReader":
        """Reprend une session à partir d'un chemin de tokenstore ou du JSON des jetons."""
        client = Garmin()
        client.login(tokenstore)
        return cls(client)

    @classmethod
    def from_credentials(
        cls,
        email: str,
        password: str,
        prompt_mfa: Callable[[], str],
        tokenstore_path: str,
    ) -> "GarminReader":
        """Connexion initiale. Le mot de passe n'est pas conservé, seuls les jetons le sont."""
        client = Garmin(email, password, prompt_mfa=prompt_mfa)
        client.login(tokenstore_path)
        return cls(client)

    def dump_tokens(self) -> str:
        """JSON des jetons courants (à rechiffrer après un rafraîchissement)."""
        return self._client.client.dumps()

    @property
    def has_refresh_token(self) -> bool:
        """Faux si la session ne pourra pas être prolongée sans mot de passe.

        Quand l'échange de jetons échoue, la librairie se rabat sur une session
        web par cookie, qui fonctionne sur le moment mais n'est pas enregistrée.
        """
        return bool(self._client.client.di_refresh_token)

    def tokens_saved(self, tokenstore_path: str) -> bool:
        """Vrai si le tokenstore sur disque contient bien les jetons courants.

        La librairie ignore en silence un échec d'écriture des jetons.
        """
        try:
            saved = token_file_path(tokenstore_path).read_text(encoding="utf-8")
        except (OSError, ValueError):
            return False
        return saved == self.dump_tokens()

    def day(self, day: date) -> dict[str, Any]:
        return self._client.get_menstrual_data_for_date(day.isoformat())

    def calendar(self, start: date, end: date) -> dict[str, Any]:
        if (end - start).days + 1 > MAX_CALENDAR_DAYS:
            raise ValueError(f"fenêtre de calendrier limitée à {MAX_CALENDAR_DAYS} jours")
        return self._client.get_menstrual_calendar_data(start.isoformat(), end.isoformat())

    def last_confirmed(self, day: date) -> dict[str, Any]:
        return self._client.get_menstrual_last_confirmed(day.isoformat())

    def cycle_summary(self, day: date) -> dict[str, Any]:
        return self._client.get_menstrual_cycle_summary(day.isoformat())

    def reports(self, day: date, number_of_cycles: int = 6) -> dict[str, Any]:
        return self._client.get_menstrual_reports(day.isoformat(), number_of_cycles)
