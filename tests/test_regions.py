from datetime import date

import pytest
import yaml

from avp_schedule import service
from avp_schedule.config.settings import AppConfig, CinemaConfig, RegionConfig


def test_old_single_region_config_is_migrated(tmp_path):
    old = {
        "region": "France", "country": "FR", "last_workbook": "/x/AVP.xlsx", "lead_minutes": 20,
        "cinemas": [{"name": "Pathé Rennes", "api_id": "c2"}],
    }
    p = tmp_path / "config.yaml"
    p.write_text(yaml.safe_dump(old), encoding="utf-8")
    cfg = AppConfig.load(p)
    reg = cfg.current()
    assert (reg.name, reg.country, reg.workbook) == ("France", "FR", "/x/AVP.xlsx")
    assert [c.name for c in reg.cinemas] == ["Pathé Rennes"]
    assert cfg.lead_minutes == 20
    cfg.save(p)
    assert "regions" in yaml.safe_load(p.read_text(encoding="utf-8"))
    assert AppConfig.load(p).current().cinemas[0].api_id == "c2"


def test_regions_crud_and_lead_resolution():
    cfg = AppConfig(lead_minutes=15)
    fr = cfg.current()
    de = cfg.add_region("Deutschland", "DE")
    with pytest.raises(ValueError):
        cfg.add_region("Deutschland")
    cfg.current_region = "Deutschland"
    assert cfg.current() is de
    cfg.current_region = "inconnue"
    assert cfg.current() is fr  # repli sur la première
    de.lead_minutes = 10
    cin = CinemaConfig(name="Kino", lead_minutes=5)
    assert cfg.lead_for(fr) == 15
    assert cfg.lead_for(de) == 10
    assert cfg.lead_for(de, cin) == 5


def test_week_plan_uses_only_the_region_cinemas_in_order():
    cfg = AppConfig(regions=[
        RegionConfig(name="France", cinemas=[CinemaConfig(name="A", api_id="a"),
                                             CinemaConfig(name="B", api_id="b")]),
        RegionConfig(name="UK", country="GB", lead_minutes=20,
                     cinemas=[CinemaConfig(name="London", api_id="l")]),
    ])
    seen = []

    def fetch(cc, week_start):
        seen.append(cc.api_id)
        return []

    uk = cfg.get_region("UK")
    plan = service.build_week_plan(cfg, uk, None, date(2026, 12, 2), fetch)
    assert seen == ["l"]
    assert plan.region == "UK" and plan.lead_minutes == 20
    assert [c.name for c in plan.cinemas] == ["London"]


def test_each_region_writes_its_own_workbook(tmp_path):
    from conftest import make_minimal_workbook
    from avp_schedule.excel import reader

    fr_wb = make_minimal_workbook(tmp_path / "fr.xlsx")
    de_wb = make_minimal_workbook(tmp_path / "de.xlsx")
    cfg = AppConfig(regions=[
        RegionConfig(name="France", workbook=str(fr_wb), cinemas=[CinemaConfig(name="Paris", api_id="p")]),
        RegionConfig(name="Deutschland", country="DE", workbook=str(de_wb),
                     cinemas=[CinemaConfig(name="Berlin", api_id="b")]),
    ])
    for reg in cfg.regions:
        plan = service.build_week_plan(cfg, reg, None, date(2026, 12, 2), lambda cc, w: [])
        service.save_week(plan, reg.workbook_path, __import__("avp_schedule.config.settings",
                                                              fromlist=["FilmCatalog"]).FilmCatalog())
    fr = reader.load(fr_wb).worksheets[0]
    de = reader.load(de_wb).worksheets[0]
    assert fr["A3"].value == "France" and fr["A4"].value == "Paris"
    assert de["A3"].value == "Deutschland" and de["A4"].value == "Berlin"
