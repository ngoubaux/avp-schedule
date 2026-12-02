from datetime import date, datetime, time

from avp_schedule.domain.models import Segment, Showtime
from avp_schedule.domain.segments import compute_day_segments, layout_rows, plan_cinema_rows

WED = date(2026, 12, 2)


def st(h, m, film, d=WED):
    return Showtime(datetime(d.year, d.month, d.day, h, m), film)


def test_rule_nominal_example_from_spec():
    # X = 15 min ; séances 14:00 A, 17:00 B, 20:00 A
    segs, warns = compute_day_segments([st(14, 0, "A"), st(17, 0, "B"), st(20, 0, "A")], 15, WED)
    assert segs == [
        Segment("A", time(13, 45), time(16, 45)),
        Segment("B", time(16, 45), time(19, 45)),
        Segment("A", time(19, 45), None),
    ]
    assert warns == []


def test_unsorted_input_is_sorted():
    segs, _ = compute_day_segments([st(20, 0, "A"), st(14, 0, "B")], 10, WED)
    assert [s.film_key for s in segs] == ["B", "A"]
    assert segs[0] == Segment("B", time(13, 50), time(19, 50))


def test_consecutive_same_film_are_merged():
    segs, _ = compute_day_segments([st(10, 0, "A"), st(13, 0, "A"), st(16, 0, "B")], 15, WED)
    assert segs == [Segment("A", time(9, 45), time(15, 45)), Segment("B", time(15, 45), None)]


def test_single_film_is_start_to_eod():
    segs, _ = compute_day_segments([st(11, 0, "A"), st(20, 0, "A")], 30, WED)
    assert segs == [Segment("A", time(10, 30), None)]


def test_all_day_option():
    segs, _ = compute_day_segments([st(11, 0, "A"), st(20, 0, "A")], 30, WED, all_day=True)
    assert segs == [Segment("A", None, None, all_day=True)]
    # Plusieurs films : l'option n'a pas d'effet.
    segs, _ = compute_day_segments([st(11, 0, "A"), st(20, 0, "B")], 30, WED, all_day=True)
    assert not any(s.all_day for s in segs)


def test_no_showtimes():
    assert compute_day_segments([], 15, WED) == ([], [])


def test_same_start_time_drops_empty_segment_and_warns():
    segs, warns = compute_day_segments([st(14, 0, "A"), st(14, 0, "B"), st(17, 0, "C")], 15, WED)
    assert [s.film_key for s in segs] == ["B", "C"]
    assert len(warns) == 1 and "rapprochées" in warns[0]


def test_dropped_segment_merges_neighbours_of_same_film():
    segs, _ = compute_day_segments(
        [st(14, 0, "A"), st(17, 0, "B"), st(17, 0, "A"), st(20, 0, "C")], 15, WED
    )
    # B est supprimée (durée nulle), les deux plages A se rejoignent.
    assert segs[0] == Segment("A", time(13, 45), time(19, 45))
    assert segs[1].film_key == "C"


def test_lead_never_before_midnight():
    segs, _ = compute_day_segments([st(0, 10, "A")], 30, WED)
    assert segs[0].start == time(0, 0)


def test_after_midnight_show_belongs_to_previous_day():
    thu = date(2026, 12, 3)
    rows, _ = plan_cinema_rows([st(21, 0, "A"), st(0, 30, "B", thu)], WED, 15)
    assert len(rows) == 2
    assert rows[0].slots[0] == Segment("A", time(20, 45), time(0, 15))
    assert rows[1].slots[0] == Segment("B", time(0, 15), None)


def test_layout_reuses_rows_like_the_handmade_sheet():
    # Mercredi : A, B, A ; jeudi : A, B ; vendredi : B seul.
    s = {
        0: [Segment("A", time(10), time(15)), Segment("B", time(15), time(17)), Segment("A", time(17), None)],
        1: [Segment("A", time(11), time(16)), Segment("B", time(16), None)],
        2: [Segment("B", time(12), None)],
    }
    rows = layout_rows(s)
    assert [r.film_key for r in rows] == ["A", "B", "A"]
    assert set(rows[0].slots) == {0, 1}
    assert set(rows[1].slots) == {0, 1, 2}
    assert set(rows[2].slots) == {0}


def test_layout_adds_row_when_order_requires_it():
    s = {
        0: [Segment("A", time(10), time(15)), Segment("B", time(15), None)],
        1: [Segment("B", time(10), time(15)), Segment("A", time(15), None)],
    }
    rows = layout_rows(s)
    # Jeudi, A vient après B : on ne remonte pas, une ligne A est ajoutée.
    assert [r.film_key for r in rows] == ["A", "B", "A"]
    assert set(rows[2].slots) == {1}


def test_week_outside_showtimes_are_ignored():
    rows, _ = plan_cinema_rows([st(14, 0, "A", date(2026, 12, 9))], WED, 15)
    assert rows == []
