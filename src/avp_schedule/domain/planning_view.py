"""Vue « planning » d'une semaine : ce que le mur d'images diffuse, cinéma par cinéma.

Construite indifféremment depuis une feuille déjà écrite dans le classeur
(``from_sheet``) ou depuis un planning en préparation (``from_plan``), pour
l'afficher sous forme de frise horaire.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time

from .models import ALL_DAY, EOD, TO_CHECK, WeekPlan

DAY_END_MINUTES = 24 * 60  # « eod » : fin de journée


@dataclass
class Block:
    """Une plage du mur : un film, sa vidéo, de ``start`` à ``end`` (minutes depuis minuit)."""

    film: str
    content: str | None
    start: int  # minutes
    end: int  # minutes ; peut dépasser 24 h (séance après minuit)
    all_day: bool = False
    open_end: bool = False  # « eod » : jusqu'à la fin de journée

    @property
    def to_check(self) -> bool:
        return not self.content or self.content == TO_CHECK

    def label_time(self, english: bool = False) -> str:
        if self.all_day:
            return "all day" if english else "toute la journée"
        end = ("end of day" if english else "fin de journée") if self.open_end else _fmt(self.end)
        return f"{_fmt(self.start)} → {end}"


@dataclass
class CinemaView:
    name: str
    section: str = ""
    url: str | None = None
    has_wall: bool = True
    manual: bool = False
    days: dict[int, list[Block]] = field(default_factory=dict)  # 0 = premier jour de la semaine
    notes: list[str] = field(default_factory=list)
    films: list[tuple[str, str | None]] = field(default_factory=list)  # (titre, vidéo) sans horaires
    remarks: list[str] = field(default_factory=list)  # notes écrites dans la feuille

    @property
    def empty(self) -> bool:
        return not any(self.days.values())

    def matches(self, text: str) -> bool:
        t = text.casefold().strip()
        if not t:
            return True
        if t in self.name.casefold():
            return True
        return any(t in b.film.casefold() for blocks in self.days.values() for b in blocks) or any(
            t in f.casefold() for f, _ in self.films)


@dataclass
class WeekView:
    region: str
    week_start: date
    sections: list[tuple[str, list[CinemaView]]] = field(default_factory=list)
    draft: bool = False  # planning en préparation, pas encore enregistré

    @property
    def cinemas(self) -> list[CinemaView]:
        return [c for _, cins in self.sections for c in cins]

    def stats(self) -> dict[str, int]:
        walls = [c for c in self.cinemas if c.has_wall]
        blocks = [b for c in walls for bl in c.days.values() for b in bl]
        return {
            "cinemas": len(walls),
            "auto": sum(not c.empty for c in walls),  # cinémas programmés (avec horaires)
            "manual_todo": sum(c.manual and c.empty for c in walls),
            "films": len({b.film for b in blocks}),
            "blocks": len(blocks),
            "to_check": sum(b.to_check for b in blocks) + sum(len(c.notes) for c in walls),
        }

    def contents(self) -> list[str]:
        """Vidéos utilisées cette semaine (pour la légende)."""
        seen: list[str] = []
        for c in self.cinemas:
            for bl in c.days.values():
                for b in bl:
                    if b.content and not b.to_check and b.content not in seen:
                        seen.append(b.content)
        return seen

    def hour_range(self) -> tuple[int, int]:
        """Plage horaire à afficher (heures entières), resserrée sur les données."""
        starts = [b.start for c in self.cinemas for bl in c.days.values() for b in bl if not b.all_day]
        ends = [b.end for c in self.cinemas for bl in c.days.values() for b in bl
                if not b.all_day and not b.open_end]
        lo = min(starts, default=9 * 60) // 60
        hi = max(ends + [max(starts, default=22 * 60) + 120], default=24 * 60)
        hi = max(24, -(-hi // 60))
        return max(0, min(lo, 10)), min(hi, 27)


def _fmt(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    return f"{h % 24:d}:{m:02d}"


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute


def _block(film: str, content: str | None, start, end) -> Block | None:
    if start == ALL_DAY:
        return Block(film, content, 0, DAY_END_MINUTES, all_day=True)
    if not isinstance(start, time):
        return None
    s = _minutes(start)
    if s < 4 * 60:
        s += DAY_END_MINUTES  # séance de nuit, rattachée à la veille
    if isinstance(end, time):
        e = _minutes(end)
        while e <= s:
            e += DAY_END_MINUTES
        return Block(film, content, s, e)
    return Block(film, content, s, max(DAY_END_MINUTES, s + 60), open_end=(end in (EOD, None)))


def from_sheet(parsed, region: str | None = None) -> WeekView:
    """Vue d'une feuille déjà écrite (``reader.ParsedSheet``)."""
    view = WeekView(region or parsed.region or "", parsed.week_start)
    order: list[str] = [s for s, _ in parsed.sections] or [parsed.region or ""]
    by_section: dict[str, list[CinemaView]] = {s: [] for s in order}
    for pc in parsed.cinemas:
        cv = CinemaView(pc.name, pc.section, pc.url, pc.has_wall, notes=[])
        cv.remarks = list(pc.notes)  # notes de la feuille (« No screening »…)
        for r in pc.rows:
            any_time = False
            for d, (s, e) in r.slots.items():
                b = _block(r.title, r.content, s, e)
                if b:
                    cv.days.setdefault(d, []).append(b)
                    any_time = True
            if not any_time:
                cv.films.append((r.title, r.content))
        for bl in cv.days.values():
            bl.sort(key=lambda b: b.start)
        cv.manual = cv.has_wall and cv.empty and bool(cv.films)
        by_section.setdefault(pc.section or order[0], []).append(cv)
    view.sections = [(s, by_section[s]) for s in by_section if by_section[s]]
    return view


def from_plan(plan: WeekPlan) -> WeekView:
    """Vue d'un planning en préparation (avant enregistrement)."""
    view = WeekView(plan.region, plan.week_start, draft=True)
    for section, cinemas in plan.by_section():
        cvs = []
        for cp in cinemas:
            cv = CinemaView(cp.name, section, cp.url, cp.has_wall, manual=cp.manual,
                            notes=list(cp.warnings) + ([cp.error] if cp.error else []))
            if cp.manual:
                for mr in cp.manual_rows:
                    placed = False
                    for d, (s, e) in mr.times.items():
                        b = _block(mr.title, mr.content, s, e)
                        if b:
                            cv.days.setdefault(d, []).append(b)
                            placed = True
                    if not placed:
                        cv.films.append((mr.title, mr.content))
            for row in cp.rows:
                film = plan.films.get(row.film_key)
                title = film.sheet_title if film else row.film_key
                content = film.content if film else None
                for d, seg in row.slots.items():
                    b = _block(title, content, ALL_DAY if seg.all_day else seg.start,
                               EOD if seg.end is None else seg.end)
                    if b:
                        cv.days.setdefault(d, []).append(b)
            for bl in cv.days.values():
                bl.sort(key=lambda b: b.start)
            cvs.append(cv)
        view.sections.append((section, cvs))
    return view
