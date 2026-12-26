import importlib
import wave
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError


@pytest.fixture(scope="module")
def application(tmp_path_factory):
    directory = tmp_path_factory.mktemp("video-app")
    with pytest.MonkeyPatch.context() as env:
        env.setenv("DATABASE_FILE", str(directory / "stories.db"))
        env.setenv("MEDIA_DIR", str(directory / "media"))
        yield importlib.import_module("app.main")


@pytest.fixture
def client(application, monkeypatch):
    monkeypatch.setenv("DEMO_ACCESS_TOKEN", "test-demo-code")
    monkeypatch.setenv("MAX_JOBS_PER_HOUR", "5")
    with application.SessionLocal() as db:
        db.query(application.Story).delete()
        db.query(application.GenerationAttempt).delete()
        db.commit()
    with TestClient(application.app, headers={"Authorization": "Bearer test-demo-code"}) as test_client:
        yield test_client


@pytest.fixture
def provider_keys(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("POLLINATIONS_API_KEY", "test")


@pytest.mark.parametrize("count", [0, 11])
def test_scene_count_is_bounded(application, count):
    with pytest.raises(ValidationError):
        application.VideoRequest(topic="Ağaçlar", image_count=count)


def test_topic_is_trimmed(application):
    assert application.VideoRequest(topic="  Ağaçlar  ").topic == "Ağaçlar"


def test_subtitle_time_clamps_negative_values_and_carries_milliseconds():
    from app.services.tts import format_srt_time

    assert format_srt_time(-150) == "00:00:00,000"
    assert format_srt_time(59999.9) == "00:01:00,000"


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_blank_topic(client):
    response = client.post("/api/generate", json={"topic": "   "})
    assert response.status_code == 422


def test_missing_provider_keys(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("POLLINATIONS_API_KEY", "")
    response = client.post("/api/generate", json={"topic": "Ağaçlar"})
    assert response.status_code == 503


def test_unknown_story(client):
    assert client.get("/api/status/999").status_code == 404
    assert client.delete("/api/stories/999").status_code == 404


def test_video_is_rendered_served_and_deleted(application, client, provider_keys, monkeypatch, caplog):
    def images(prompt, filename):
        color = "blue" if prompt == "Forest" else "green"
        Image.new("RGB", (90, 160), color).save(filename)

    async def narration(story, audio_path, srt_path):
        with wave.open(audio_path, "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            out.writeframes(bytes(64000))
        Path(srt_path).write_text("1\n00:00:00,500 --> 00:00:01,500\nAğaçlar\n", encoding="utf-8")

    def story(topic, story_type, count):
        return {"story": topic, "prompts": ["Forest", "Leaves"]}

    monkeypatch.setattr(application, "generate_story_and_prompts", story)
    monkeypatch.setattr(application, "download_image", images)
    monkeypatch.setattr(application, "generate_audio_and_subs", narration)

    response = client.post("/api/generate", json={
        "topic": "Ağaçlar", "image_count": 2, "include_bg_music": False,
    })
    assert response.status_code == 200
    story_id = response.json()["story_id"]
    status = client.get(f"/api/status/{story_id}").json()
    assert status["status"] == "completed"
    assert status["story_text"] == "Ağaçlar"
    video = client.get(status["video_url"])
    assert video.status_code == 200
    assert video.headers["content-type"] == "video/mp4"
    assert video.content[4:8] == b"ftyp"
    assert "Altyazı gömülemedi" not in caplog.text

    assert client.delete(f"/api/stories/{story_id}").status_code == 200
    assert client.get(status["video_url"]).status_code == 404


def test_provider_failure_is_terminal(application, client, provider_keys, monkeypatch):
    def provider_failure(*args):
        raise RuntimeError("provider internals")

    monkeypatch.setattr(application, "generate_story_and_prompts", provider_failure)
    response = client.post("/api/generate", json={"topic": "Ağaçlar"})
    assert response.status_code == 200
    status = client.get(f"/api/status/{response.json()['story_id']}").json()
    assert status["status"] == "failed"
    assert "provider internals" not in status["status_message"]


def test_processing_story_cannot_be_deleted(application, client):
    with application.SessionLocal() as session:
        story = application.Story(topic="Bekleyen iş")
        session.add(story)
        session.commit()
        story_id = story.id

    assert client.delete(f"/api/stories/{story_id}").status_code == 409
    assert client.get(f"/api/status/{story_id}").json()["status"] == "processing"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong-code"}])
def test_mutations_require_access(application, client, headers):
    with TestClient(application.app) as anonymous:
        assert anonymous.post("/api/generate", json={"topic": "Ağaçlar"}, headers=headers).status_code == 401
        assert anonymous.delete("/api/stories/1", headers=headers).status_code == 401
        assert anonymous.get("/api/balance", headers=headers).status_code == 401
        assert anonymous.get("/health").status_code == 200


def test_unconfigured_demo_access_fails_closed(client, monkeypatch):
    monkeypatch.delenv("DEMO_ACCESS_TOKEN")
    assert client.post("/api/generate", json={"topic": "Ağaçlar"}).status_code == 503


def test_hourly_limit_survives_story_deletion(application, client, provider_keys, monkeypatch):
    monkeypatch.setenv("MAX_JOBS_PER_HOUR", "1")
    def fail(*args):
        raise RuntimeError("test provider failure")
    monkeypatch.setattr(application, "generate_story_and_prompts", fail)
    response = client.post("/api/generate", json={"topic": "Ağaçlar"})
    assert response.status_code == 200
    assert client.delete(f"/api/stories/{response.json()['story_id']}").status_code == 200
    response = client.post("/api/generate", json={"topic": "Deniz"})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "3600"


def test_running_job_blocks_another_generation(application, client, provider_keys):
    with application.SessionLocal() as db:
        db.add(application.Story(topic="Çalışan iş"))
        db.commit()
    response = client.post("/api/generate", json={"topic": "Yeni iş"})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "30"


def test_parallel_requests_admit_only_one_job(application, client, provider_keys, monkeypatch):
    entered, release = Event(), Event()
    def hold_job(*args):
        entered.set()
        assert release.wait(5)
    monkeypatch.setattr(application, "process_video_task", hold_job)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(client.post, "/api/generate", json={"topic": "İlk iş"})
        try:
            assert entered.wait(5)
            second = client.post("/api/generate", json={"topic": "İkinci iş"})
            assert second.status_code == 429
        finally:
            release.set()
        assert first.result(timeout=5).status_code == 200
    with application.SessionLocal() as db:
        assert db.query(application.GenerationAttempt).count() == 1


def test_hourly_limit_excludes_old_attempts(application, client, provider_keys, monkeypatch):
    monkeypatch.setenv("MAX_JOBS_PER_HOUR", "1")
    with application.SessionLocal() as db:
        db.add(application.GenerationAttempt(created_at=datetime.now(timezone.utc) - timedelta(hours=2)))
        db.commit()
    def fail(*args):
        raise RuntimeError("test provider failure")
    monkeypatch.setattr(application, "generate_story_and_prompts", fail)
    assert client.post("/api/generate", json={"topic": "Yeni iş"}).status_code == 200


def test_restart_marks_only_interrupted_jobs_failed(application, client):
    with application.SessionLocal() as db:
        jobs = [application.Story(topic="Yarım"),
                application.Story(topic="Biten", video_path="/media/example.mp4"),
                application.Story(topic="Hatalı", status_message="Hata: önceki hata")]
        db.add_all(jobs)
        db.commit()
        ids = [job.id for job in jobs]
    with TestClient(application.app) as restarted:
        interrupted = restarted.get(f"/api/status/{ids[0]}").json()
        assert interrupted["status"] == "failed"
        assert "yeniden başlatıldığı" in interrupted["status_message"]
        assert restarted.get(f"/api/status/{ids[1]}").json()["status"] == "completed"
        assert restarted.get(f"/api/status/{ids[2]}").json()["status_message"] == "Hata: önceki hata"


def test_missing_subtitles_are_rejected(tmp_path):
    from app.services.video import create_video_with_effects
    image = tmp_path / "image.jpg"
    Image.new("RGB", (90, 160), "blue").save(image)
    with pytest.raises(ValueError, match="Altyazı"):
        create_video_with_effects([str(image)], "unused.mp3", str(tmp_path / "missing.srt"), str(tmp_path / "out.mp4"))


def test_subtitle_failure_does_not_publish_video(application, client, provider_keys, monkeypatch):
    import subprocess
    from app.services import video
    real_run = subprocess.run
    def fail_subtitles(command, *args, **kwargs):
        if "-vf" in command:
            # FFmpeg başarısız olurken kısmi çıktı bırakabilir.
            (Path(kwargs["cwd"]) / command[-1]).write_bytes(b"partial")
            raise subprocess.CalledProcessError(1, command)
        return real_run(command, *args, **kwargs)
    monkeypatch.setattr(video.subprocess, "run", fail_subtitles)
    def images(prompt, filename):
        Image.new("RGB", (90, 160), "green").save(filename)
    async def narration(story, audio_path, srt_path):
        with wave.open(audio_path, "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            out.writeframes(bytes(32000))
        Path(srt_path).write_text("1\n00:00:00,000 --> 00:00:00,900\nTest\n", encoding="utf-8")
    monkeypatch.setattr(application, "download_image", images)
    monkeypatch.setattr(application, "generate_audio_and_subs", narration)
    monkeypatch.setattr(application, "generate_story_and_prompts", lambda *args: {"story": "Test", "prompts": ["Tree"]})
    response = client.post("/api/generate", json={"topic": "Ağaç", "image_count": 1, "include_bg_music": False})
    status = client.get(f"/api/status/{response.json()['story_id']}").json()
    assert status["status"] == "failed"
    assert status["video_url"] is None
    assert not list((application.media_root / str(status["id"])).glob("*.mp4"))
