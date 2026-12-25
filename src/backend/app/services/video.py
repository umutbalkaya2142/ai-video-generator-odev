import logging
import shutil
import subprocess
from contextlib import ExitStack
from datetime import datetime, timedelta
from pathlib import Path

import imageio_ffmpeg
import moviepy.audio.fx.all as afx
from moviepy.editor import AudioFileClip, CompositeAudioClip, ImageClip, concatenate_videoclips

logger = logging.getLogger("uvicorn.error")


def shift_srt_time(srt_file, out_file, shift_ms=-250):
    """
    Srt dosyasındaki zaman damgalarını (timestamps) kaydırır.
    edge-tts kaynaklı hafif gecikmeyi (delay) çözmek için kullanılır.
    """
    try:
        with open(srt_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        with open(out_file, 'w', encoding='utf-8') as f:
            for line in lines:
                if '-->' in line:
                    parts = line.strip().split(' --> ')
                    new_parts = []
                    for p in parts:
                        t = datetime.strptime(p, '%H:%M:%S,%f')
                        t_shifted = t + timedelta(milliseconds=shift_ms)
                        # Negatif zamana düşerse 0'a sabitle
                        if t_shifted < datetime(1900, 1, 1):
                            t_shifted = datetime(1900, 1, 1)
                        new_parts.append(t_shifted.strftime('%H:%M:%S,%f')[:-3])
                    f.write(f"{new_parts[0]} --> {new_parts[1]}\n")
                else:
                    f.write(line)
    except Exception as e:
        print(f"SRT kaydırma hatası: {e}")
        shutil.copy2(srt_file, out_file)

def create_video_with_effects(image_paths, audio_path, srt_path, output_mp4, music_path=None):
    if not image_paths or any(not Path(path).is_file() for path in image_paths):
        raise ValueError("Sahne görselleri eksik")

    output = Path(output_mp4).resolve()
    temp_video = output.with_suffix(".temp.mp4")
    temp_audio = output.with_suffix(".temp.m4a")
    temp_subs = output.with_suffix(".temp.srt") if Path(srt_path).is_file() else None

    try:
        with ExitStack() as clips:
            narration = clips.enter_context(AudioFileClip(audio_path))
            duration = narration.duration
            final_audio = narration
            if music_path and Path(music_path).is_file():
                music = clips.enter_context(AudioFileClip(music_path))
                background = afx.audio_loop(music.volumex(0.1), duration=duration)
                final_audio = clips.enter_context(CompositeAudioClip([narration, background]))
            elif music_path:
                logger.warning("Yapılandırılmış fon müziği dosyası bulunamadı")

            scene_count = len(image_paths)
            overlap = min(1.0, duration / (2 * scene_count)) if scene_count > 1 else 0.0
            scene_duration = (duration + (scene_count - 1) * overlap) / scene_count
            scenes = []
            for index, path in enumerate(image_paths):
                scene = clips.enter_context(ImageClip(path)).set_duration(scene_duration)
                scenes.append(scene.crossfadein(overlap) if index else scene)

            montage = clips.enter_context(concatenate_videoclips(scenes, method="compose", padding=-overlap))
            montage.set_duration(duration).set_audio(final_audio).write_videofile(
                str(temp_video),
                fps=24,
                codec="libx264",
                audio_codec="aac",
                temp_audiofile=str(temp_audio),
                ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
                threads=2,
                logger=None,
            )

        if temp_subs is None:
            temp_video.replace(output)
            return

        shift_srt_time(srt_path, temp_subs, shift_ms=-250)
        style = "FontName=DejaVu Sans,FontSize=16,Bold=1,BorderStyle=4,Alignment=2,MarginV=30"
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y",
            "-i", temp_video.name,
            "-vf", f"subtitles='{temp_subs.name}':force_style='{style}'",
            "-c:a", "copy",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-preset", "ultrafast",
            "-movflags", "+faststart",
            output.name,
        ]
        try:
            subprocess.run(cmd, cwd=output.parent, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            logger.exception("Altyazı gömülemedi, video altyazısız kaydedildi")
            temp_video.replace(output)
    finally:
        temp_video.unlink(missing_ok=True)
        temp_audio.unlink(missing_ok=True)
        if temp_subs is not None:
            temp_subs.unlink(missing_ok=True)
