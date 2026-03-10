"""Tests for subtitle generator service."""

import pytest


def test_create_subtitles_generates_ass():
    """Creates ASS file with correct segments."""
    from app.services.subtitles import SubtitleSegment, create_subtitles

    segments = [
        SubtitleSegment(start=0.0, end=2.5, text="नमस्ते दुनिया"),
        SubtitleSegment(start=2.5, end=5.0, text="यह एक परीक्षा है"),
    ]

    ass_file = create_subtitles(segments)

    assert len(ass_file.events) == 2
    # Check timing (pysubs2 uses milliseconds)
    assert ass_file.events[0].start == 0
    assert ass_file.events[0].end == 2500
    assert ass_file.events[1].start == 2500
    assert ass_file.events[1].end == 5000
    # Check text
    assert "नमस्ते" in ass_file.events[0].text


def test_subtitle_styling():
    """Subtitles have correct Devanagari styling."""
    from app.services.subtitles import SubtitleSegment, create_subtitles

    segments = [SubtitleSegment(start=0.0, end=1.0, text="test")]
    ass_file = create_subtitles(segments)

    style = ass_file.styles["Default"]
    assert style.fontsize == 48
    assert style.bold is True
    assert style.outline == 2
    assert "Noto Sans Devanagari" in style.fontname


def test_subtitle_segment_dataclass():
    """SubtitleSegment has required fields."""
    from app.services.subtitles import SubtitleSegment

    seg = SubtitleSegment(start=1.5, end=3.0, text="हिंदी")
    assert seg.start == 1.5
    assert seg.end == 3.0
    assert seg.text == "हिंदी"
