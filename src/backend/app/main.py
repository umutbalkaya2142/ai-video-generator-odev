import asyncio
import logging
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from secrets import compare_digest
from threading import Lock
from typing import Annotated
from uuid import uuid4

import requests
from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import text
from sqlalchemy.orm import Session

from .database import engine, Base, get_db, SessionLocal
from .models import GenerationAttempt, Story
from .services.llm import generate_story_and_prompts
from .services.image import download_image
from .services.tts import generate_audio_and_subs
from .services.video import create_video_with_effects
from .services.trends import get_trending_topics

load_dotenv()
logger = logging.getLogger("uvicorn.error")
media_root = Path(os.getenv("MEDIA_DIR", "media")).resolve()
media_root.mkdir(parents=True, exist_ok=True)
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app):
    with SessionLocal() as db:
        for story in db.query(Story).filter(Story.video_path.is_(None)).all():
            if story_status(story) == "processing":
                story.status_message = "Hata: Sunucu yeniden başlatıldığı için üretim kesildi."
        db.commit()
    yield


app = FastAPI(title="AI Video Generator API", lifespan=lifespan)
app.mount("/media", StaticFiles(directory=media_root), name="media")
demo_security = HTTPBearer(auto_error=False)
generation_lock = Lock()


def require_demo_access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(demo_security)]):
    expected = os.getenv("DEMO_ACCESS_TOKEN", "")
    if not expected:
        raise HTTPException(503, detail="Demo erişim kodu henüz yapılandırılmadı.")
    if credentials is None or not compare_digest(credentials.credentials.encode(), expected.encode()):
        raise HTTPException(401, detail="Geçerli bir demo erişim kodu girin.", headers={"WWW-Authenticate": "Bearer"})

Topic = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
StoryType = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class VideoRequest(BaseModel):
    topic: Topic
    story_type: StoryType = "Genel"
    image_count: int = Field(default=5, ge=1, le=10)
    include_bg_music: bool = True


def process_video_task(request: VideoRequest, story_id: int):
    with SessionLocal() as db:
        story = db.get(Story, story_id)
        if story is None:
            return
        workspace = media_root / str(story_id)
        try:
            story.status_message = "Hikaye ve görsel taslakları oluşturuluyor..."
            db.commit()
            result = generate_story_and_prompts(request.topic, request.story_type, request.image_count)
            story_text = result["story"]
            prompts = result["prompts"]
            if (
                not isinstance(story_text, str)
                or not story_text.strip()
                or not isinstance(prompts, list)
                or len(prompts) != request.image_count
                or any(not isinstance(prompt, str) or not prompt.strip() for prompt in prompts)
            ):
                raise ValueError("Geçersiz senaryo veya sahne listesi")
            story.story_text = story_text
            story.status_message = "Görseller ve ses hazırlanıyor..."
            db.commit()

            job_id = uuid4().hex
            workspace.mkdir(parents=True, exist_ok=True)
            image_paths = [str(workspace / f"{job_id}_{i}.jpg") for i in range(len(prompts))]
            audio_path = str(workspace / f"{job_id}.mp3")
            srt_path = str(workspace / f"{job_id}.srt")
            output_name = f"{job_id}_final.mp4"

            def prepare_images():
                with ThreadPoolExecutor(max_workers=2) as executor:
                    list(executor.map(download_image, prompts, image_paths))

            async def prepare_assets():
                results = await asyncio.gather(
                    asyncio.to_thread(prepare_images),
                    generate_audio_and_subs(story_text, audio_path, srt_path),
                    return_exceptions=True,
                )
                for result in results:
                    if isinstance(result, BaseException):
                        raise result

            asyncio.run(prepare_assets())

            story.status_message = "Görseller ve altyazılar videoya gömülüyor..."
            db.commit()
            music_path = os.getenv("BACKGROUND_MUSIC_FILE") if request.include_bg_music else None
            create_video_with_effects(
                image_paths, audio_path, srt_path, str(workspace / output_name), music_path
            )
            story.video_path = f"/media/{story_id}/{output_name}"
            story.status_message = "Tamamlandı"
            db.commit()
        except Exception:
            logger.exception("Video üretimi başarısız oldu (hikaye %s)", story_id)
            db.rollback()
            story.status_message = "Hata: Video üretilemedi. Lütfen tekrar deneyin."
            db.commit()


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/api/generate", dependencies=[Depends(require_demo_access)])
def generate_video(request: VideoRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    missing = [name for name in ("GEMINI_API_KEY", "POLLINATIONS_API_KEY") if not os.getenv(name)]
    if missing:
        raise HTTPException(status_code=503, detail="Video üretim hizmeti henüz yapılandırılmadı.")

    # Bu uygulama tek Uvicorn worker ile çalışır; kontrol ve kayıt aynı kilit altındadır.
    with generation_lock:
        pending = db.query(Story).filter(
            Story.video_path.is_(None), ~Story.status_message.startswith("Hata:")
        ).count()
        if pending:
            raise HTTPException(429, detail="Bir video zaten üretiliyor. Tamamlanmasını bekleyin.",
                                headers={"Retry-After": "30"})
        since = datetime.now(timezone.utc) - timedelta(hours=1)
        recent = db.query(GenerationAttempt).filter(GenerationAttempt.created_at >= since).count()
        if recent >= int(os.getenv("MAX_JOBS_PER_HOUR", "5")):
            raise HTTPException(429, detail="Saatlik video üretim sınırına ulaşıldı.",
                                headers={"Retry-After": "3600"})
        new_story = Story(topic=f"[{request.story_type}] {request.topic}", story_text="İşleniyor...")
        db.add(new_story)
        db.add(GenerationAttempt())
        db.commit()
        db.refresh(new_story)

    background_tasks.add_task(process_video_task, request, new_story.id)
    return {"message": "Video üretimi başlatıldı", "story_id": new_story.id}


@app.get("/api/stories")
def get_stories(db: Session = Depends(get_db)):
    """
    Tüm hikaye geçmişini getirir.
    """
    stories = db.query(Story).order_by(Story.id.desc()).all()
    return stories

@app.get("/api/trends")
def get_trends(story_type: str = "Genel"):
    """
    Google Trends'ten veya Haberler'den kategoriye göre popüler konuları getirir.
    """
    trends = get_trending_topics(category=story_type)
    return {"trends": trends}

@app.get("/api/balance", dependencies=[Depends(require_demo_access)])
def get_balance():
    """
    Pollinations hesabının güncel bakiye (Pollen) bilgisini döner.
    """
    api_key = os.getenv("POLLINATIONS_API_KEY")
    if not api_key:
        return {"balance": 0}

    try:
        res = requests.get(
            "https://gen.pollinations.ai/account/balance",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5
        )
        if res.status_code == 200:
            return {"balance": res.json().get("balance", 0)}
        else:
            logger.warning("Bakiye servisi HTTP %s döndü", res.status_code)
            return {"balance": 0}
    except (requests.RequestException, ValueError):
        logger.warning("Bakiye servisine erişilemedi")
        return {"balance": 0}

@app.delete("/api/stories/{story_id}", dependencies=[Depends(require_demo_access)])
def delete_story(story_id: int, db: Session = Depends(get_db)):
    """
    Belirli bir hikayeyi siler ve ilgili tüm medya klasörünü temizler.
    """
    story = db.query(Story).filter(Story.id == story_id).first()
    if story is None:
        raise HTTPException(404, detail="Hikaye bulunamadı.")
    if story_status(story) == "processing":
        raise HTTPException(409, detail="Üretim devam ederken hikaye silinemez.")

    folder_path = media_root / str(story_id)
    if folder_path.exists():
        shutil.rmtree(folder_path)

    db.delete(story)
    db.commit()
    return {"message": "Silindi"}

def story_status(story: Story) -> str:
    if story.video_path:
        return "completed"
    if (story.status_message or "").startswith("Hata:"):
        return "failed"
    return "processing"


@app.get("/api/status/{story_id}")
def get_status(story_id: int, db: Session = Depends(get_db)):
    """
    Frontend'in videonun hazır olup olmadığını sorması için endpoint.
    """
    story = db.query(Story).filter(Story.id == story_id).first()
    if story is None:
        raise HTTPException(404, detail="Hikaye bulunamadı.")

    return {
        "id": story.id,
        "topic": story.topic,
        "story_text": story.story_text,
        "status": story_status(story),
        "status_message": story.status_message,
        "video_url": story.video_path,
        "created_at": story.created_at.replace(tzinfo=timezone.utc) if story.created_at else None
    }

frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
