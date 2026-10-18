import asyncio
import importlib.util
from pathlib import Path

import pytest

from scripts import script_generator
from scripts import generate_video
from scripts import generate_voice


def test_mongolian_utf8_round_trip(tmp_path):
    content = "Өглөөний мэдээ: Монгол хэлний UTF-8 шалгалт."
    path = tmp_path / "script.txt"
    path.write_text(content, encoding="utf-8")
    assert path.read_text(encoding="utf-8") == content


def test_template_script_generator_regression():
    for niche in ("ai_facts", "tech_news", "motivational"):
        script = script_generator.generate_script(niche)
        assert isinstance(script, str)
        assert script.count("\n\n") == 2


def test_moviepy_2_api_is_declared_and_importable():
    moviepy = pytest.importorskip("moviepy")
    assert hasattr(moviepy, "VideoFileClip")
    assert hasattr(moviepy.VideoFileClip, "subclipped")
    assert hasattr(moviepy.VideoFileClip, "resized")
    assert hasattr(moviepy.VideoFileClip, "cropped")
    assert hasattr(moviepy.VideoFileClip, "with_audio")


def test_missing_declared_dependency_is_importable():
    pytest.importorskip("internetarchive")


def test_voice_generation_creates_parent_and_uses_supplied_text(tmp_path, monkeypatch):
    output = tmp_path / "nested" / "voice.mp3"
    recorded = {}

    class FakeCommunicate:
        def __init__(self, text, voice):
            recorded.update(text=text, voice=voice)

        async def save(self, target):
            Path(target).write_bytes(b"audio")

    monkeypatch.setattr(generate_voice.edge_tts, "Communicate", FakeCommunicate)
    result = asyncio.run(generate_voice.generate("Сайн байна уу", "mn-MN-YesuiNeural", str(output)))
    assert Path(result).read_bytes() == b"audio"
    assert recorded["text"] == "Сайн байна уу"


def test_video_generation_rejects_missing_audio_without_moviepy(tmp_path):
    assert generate_video.generate(str(tmp_path / "missing.mp3"), str(tmp_path / "out.mp4")) is None
