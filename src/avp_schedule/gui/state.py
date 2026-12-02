"""État partagé par les écrans de l'application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from ..api.client import ApiCinemaClient, Quota, get_api_key
from ..config.settings import AppConfig, FilmCatalog, cache_dir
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

    @classmethod
    def load(cls) -> "AppState":
        return cls(AppConfig.load(), FilmCatalog.load())

    @property
    def workbook(self) -> Path | None:
        p = self.config.last_workbook
        return Path(p) if p else None

    def save(self) -> None:
        self.config.save()
        self.catalog.save()

    def client(self) -> ApiCinemaClient:
        return ApiCinemaClient(get_api_key(), cache_dir=cache_dir())
