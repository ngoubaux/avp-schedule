"""État partagé par les écrans de l'application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ..api.client import ApiCinemaClient, Quota, get_api_key
from ..config.settings import AppConfig, FilmCatalog, RegionConfig, cache_dir
from ..domain.models import WeekPlan


@dataclass
class AppState:
    config: AppConfig
    catalog: FilmCatalog
    plan: WeekPlan | None = None
    week_start: date | None = None
    last_backup: Path | None = None
    quota: Quota = field(default_factory=Quota)
    posters: dict[str, bytes] = field(default_factory=dict)
    network_problem: str | None = None  # dernier blocage réseau (certificat, proxy), pour l'accueil
    api_ok: bool | None = None  # dernier contact réussi avec le service des séances

    @classmethod
    def load(cls) -> "AppState":
        return cls(AppConfig.load(), FilmCatalog.load())

    @property
    def region(self) -> RegionConfig:
        """Région sélectionnée : son classeur et sa liste de cinémas."""
        return self.config.current()

    @property
    def workbook(self) -> Path | None:
        return self.region.workbook_path

    def save(self) -> None:
        self.config.save()
        self.catalog.save()

    def note_error(self, err: Exception) -> None:
        """Retient un blocage réseau ou une clé refusée, pour la carte « Tout est prêt ? »."""
        kind = getattr(err, "kind", None)
        if kind == "network":
            self.network_problem = getattr(err, "message", str(err))
        elif kind == "key":
            self.api_ok = False

    def note_success(self, quota: Quota | None = None) -> None:
        self.api_ok, self.network_problem = True, None
        if quota is not None and quota.remaining is not None:
            self.quota = quota

    def client(self) -> ApiCinemaClient:
        return ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
