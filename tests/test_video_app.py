import importlib
import wave
from pathlib import Path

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
def client(application):
    with TestClient(application.app) as test_client:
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
