import pytest

from vixo import scenes
from vixo.narration import Segment

SEGS = [Segment("а", 0.0, 1.5), Segment("б", 1.75, 3.0), Segment("в", 3.25, 5.0)]


def test_scenes_tile_the_whole_track_without_gaps():
    """Ловит: паузы между фразами без картинки и обрезанный конец ролика."""
    plan = scenes.plan_scenes(SEGS, ["a", "b", "c"], total=5.4)
    assert [(s.start, s.end) for s in plan] == [(0.0, 1.75), (1.75, 3.25), (3.25, 5.4)]
    assert [s.text for s in plan] == ["а", "б", "в"]


def test_missing_queries_inherit_the_previous_one_or_the_default():
    plan = scenes.plan_scenes(SEGS, ["", "x", ""], total=5.4, default_query="dark mystery")
    assert [s.query for s in plan] == ["dark mystery", "x", "x"]


def test_short_query_list_is_padded():
    plan = scenes.plan_scenes(SEGS, ["a"], total=5.4)
    assert [s.query for s in plan] == ["a", "a", "a"]


def test_frame_counts_follow_cumulative_boundaries_so_video_stays_in_sync_with_audio():
    """Ловит: накопление ошибки округления - к концу ролика картинка уезжает от звука."""
    segs = [Segment("а", 0.0, 2.0), Segment("б", 2.04, 5.0), Segment("в", 5.0, 8.0)]
    plan = scenes.plan_scenes(segs, ["a", "b", "c"], total=8.1)
    assert scenes.frame_counts(plan, 10) == [20, 30, 31]


def test_every_scene_gets_at_least_one_frame():
    segs = [Segment("а", 0.0, 1.0), Segment("б", 1.01, 2.0), Segment("в", 2.0, 3.0)]
    plan = scenes.plan_scenes(segs, ["a", "b", "c"], total=3.0)
    counts = scenes.frame_counts(plan, 10)
    assert min(counts) >= 1


def test_total_frames_match_the_total_duration_even_when_every_scene_ends_on_a_half_frame():
    """Ловит: округление каждой сцены отдельно - к концу ролика теряются кадры и картинка отстаёт от звука."""
    segs = [Segment("а", 0.0, 1.2), Segment("б", 1.25, 2.4), Segment("в", 2.5, 3.7)]
    plan = scenes.plan_scenes(segs, ["a", "b", "c"], total=3.75)  # сцены по 1.25 секунды при 10 к/с
    counts = scenes.frame_counts(plan, 10)
    assert counts == [12, 13, 13]
    assert sum(counts) == round(3.75 * 10)
