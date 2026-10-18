from pathlib import Path
from scripts import pipeline, scheduler

def test_pipeline_never_calls_upload_without_explicit_publishing_step(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(pipeline, "detect_trends", lambda: True); monkeypatch.setattr(pipeline, "pick_best_topic", lambda: {"id": 1, "query": "topic", "niche": "ai_facts"})
    monkeypatch.setattr(pipeline, "generate_script", lambda _: "script"); monkeypatch.setattr(pipeline, "generate_voice", lambda *_: "voice.mp3"); monkeypatch.setattr(pipeline, "generate_video", lambda *_: "video.mp4")
    monkeypatch.setattr(pipeline, "upload_to_youtube", lambda *_: calls.append(True)); monkeypatch.setattr(pipeline, "OUTPUT_DIR", str(tmp_path)); monkeypatch.setattr(pipeline, "LOG_FILE", str(tmp_path / "pipeline.log")); monkeypatch.setattr(pipeline.os.path, "exists", lambda _: False)
    pipeline.run_pipeline(); assert calls == []

def test_scheduler_only_starts_review_only_pipeline(monkeypatch):
    observed = []
    class Completed: returncode, stderr = 0, ""
    monkeypatch.setattr(scheduler.subprocess, "run", lambda command, **_: observed.append(command) or Completed())
    assert scheduler.run_pipeline_for_niche("ai_facts") is True
    assert observed[0][-1].endswith("scripts\\pipeline.py") or observed[0][-1].endswith("scripts/pipeline.py")

def test_safe_ci_workflow_runs_pytest_without_generation():
    content = (Path(__file__).parents[1] / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    assert "requirements-dev.txt" in content and "pytest" in content and "pipeline.py" not in content and "GEMINI_API_KEY" not in content
