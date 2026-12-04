from datetime import date
from pathlib import Path

import pytest
from openpyxl import Workbook

from avp_schedule.config.settings import AppConfig, CinemaConfig, RegionConfig
from avp_schedule.domain.models import CinemaPlan, WeekPlan
from avp_schedule.domain.week import sheet_name

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples" / "AVP_Schedule_France.xlsx"


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Jamais de lecture/écriture dans la vraie configuration de l'utilisateur."""
    monkeypatch.setenv("AVP_SCHEDULE_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("AVP_API_CINEMA_KEY", raising=False)
    monkeypatch.setenv("AVP_SCHEDULE_NO_UPDATE_CHECK", "1")  # aucun appel réseau en test
    monkeypatch.setenv("AVP_SCHEDULE_NO_SYSTEM_NAME", "1")  # accueil identique sur tous les postes


@pytest.fixture
def sample_path(tmp_path):
    """Copie du vrai classeur (absent du dépôt public : test ignoré sinon)."""
    if not SAMPLE.exists():
        pytest.skip("classeur exemple absent (samples/AVP_Schedule_France.xlsx)")
    dst = tmp_path / "AVP.xlsx"
    dst.write_bytes(SAMPLE.read_bytes())
    return dst


def make_minimal_workbook(path: Path, week_start: date = date(2026, 11, 25)) -> Path:
    """Petit classeur synthétique au format AVP, produit par notre propre writer."""
    from avp_schedule.excel.writer import write_week

    wb = Workbook()
    wb.remove(wb.active)
    plan = WeekPlan("France", week_start)
    plan.cinemas = [CinemaPlan("Cinéma Test"), CinemaPlan("Sans Mur", has_wall=False)]
    write_week(wb, plan)
    assert wb.sheetnames == [sheet_name(week_start)]
    wb.save(path)
    return path


@pytest.fixture
def minimal_workbook(tmp_path):
    return make_minimal_workbook(tmp_path / "AVP.xlsx")


@pytest.fixture
def config():
    return AppConfig(
        regions=[RegionConfig(name="France", country="FR", workbook=None, cinemas=[
            CinemaConfig(name="Pathe Massy (Paris Suburb)", api_id="c1"),
            CinemaConfig(name="Pathé Rennes", api_id="c2"),
            CinemaConfig(name="Pathé Wilson", api_id=None),
            CinemaConfig(name="Pathe Palace", has_wall=False),
        ])],
        lead_minutes=15,
    )


@pytest.fixture
def region(config):
    return config.current()
