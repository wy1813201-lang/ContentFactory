"""Content generation pipeline: script -> TTS -> frames -> video."""
import asyncio
import time
import uuid
from pathlib import Path

from scriptwriter import generate_script
from tts import synthesize_scenes_with_subs
from composer import generate_all_frames, compose_video

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# In-memory job tracking
jobs: dict[str, dict] = {}


async def run_pipeline(topic: str, style: str = "科普", voice: str = "male") -> str:
    """Run the full content generation pipeline. Returns job_id."""
    job_id = uuid.uuid4().hex[:10]
    job_dir = OUTPUT_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    jobs[job_id] = {
        "id": job_id,
        "topic": topic,
        "style": style,
        "status": "generating_script",
        "progress": 0,
        "error": None,
        "video_path": None,
        "script": None,
        "created_at": time.time(),
    }

    # Run in background
    task = asyncio.create_task(_execute(job_id, topic, style, voice, str(job_dir)))
    task.add_done_callback(lambda t: t.exception() if not t.cancelled() else None)

    # Evict old jobs (skip jobs still in progress)
    if len(jobs) > 50:
        oldest = sorted(jobs, key=lambda k: jobs[k]["created_at"])
        for k in oldest[:len(jobs) - 50]:
            if jobs[k]["status"] in ("done", "error"):
                del jobs[k]

    return job_id


async def _execute(job_id: str, topic: str, style: str, voice: str, job_dir: str):
    j = jobs[job_id]
    try:
        # Step 1: Generate script
        j["status"] = "generating_script"
        j["progress"] = 10
        script = await generate_script(topic, style)
        j["script"] = script
        j["progress"] = 30

        # Step 2: Generate TTS audio + subtitles
        j["status"] = "generating_audio"
        audio_dir = str(Path(job_dir) / "audio")
        audio_paths, srt_paths = await synthesize_scenes_with_subs(script["scenes"], audio_dir, voice)
        j["progress"] = 60

        # Step 3: Generate frames
        j["status"] = "generating_frames"
        frame_dir = str(Path(job_dir) / "frames")
        frame_paths = generate_all_frames(script["scenes"], script["title"], frame_dir)
        j["progress"] = 80

        # Step 4: Compose video (with subtitle overlay)
        j["status"] = "composing_video"
        video_path = str(Path(job_dir) / "output.mp4")
        compose_video(frame_paths, audio_paths, video_path, srt_paths=srt_paths)
        j["progress"] = 100
        j["status"] = "done"
        j["video_path"] = video_path

    except Exception as e:
        j["status"] = "error"
        j["error"] = str(e)


def get_job(job_id: str) -> dict | None:
    return jobs.get(job_id)


def list_jobs() -> list[dict]:
    return sorted(jobs.values(), key=lambda j: j["created_at"], reverse=True)
