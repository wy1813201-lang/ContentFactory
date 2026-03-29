"""Backend wrapper for ContentFactory modules."""
import asyncio
import sys
from pathlib import Path

# Add ContentFactory root to path so we can import its modules
_CF_ROOT = str(Path(__file__).resolve().parents[4])
if _CF_ROOT not in sys.path:
    sys.path.insert(0, _CF_ROOT)

from scriptwriter import generate_script
from tts import synthesize, synthesize_scenes, VOICES
from composer import generate_all_frames, compose_video
from pipeline import run_pipeline, get_job, list_jobs, jobs, OUTPUT_DIR


def _run(coro):
    """Run an async coroutine synchronously."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(asyncio.run, coro).result()
    return asyncio.run(coro)


def create_content(topic: str, style: str = "科普", voice: str = "male") -> dict:
    """Run the full pipeline and wait for completion. Returns job info."""
    job_id = _run(run_pipeline(topic, style, voice))
    # Poll until done
    import time
    while True:
        j = get_job(job_id)
        if not j:
            return {"error": "job not found", "id": job_id}
        if j["status"] in ("done", "error"):
            return {
                "id": j["id"],
                "topic": j["topic"],
                "status": j["status"],
                "progress": j["progress"],
                "error": j["error"],
                "video_path": j["video_path"],
                "script": j["script"],
            }
        time.sleep(1)


def create_content_async(topic: str, style: str = "科普", voice: str = "male") -> str:
    """Start pipeline without waiting. Returns job_id."""
    return _run(run_pipeline(topic, style, voice))


def get_status(job_id: str) -> dict | None:
    return get_job(job_id)


def get_all_jobs() -> list[dict]:
    return list_jobs()


def gen_script(topic: str, style: str = "科普", duration: str = "60秒") -> dict:
    """Generate script only."""
    return _run(generate_script(topic, style, duration))


def gen_tts(text: str, output_path: str, voice: str = "male") -> str:
    """Single TTS synthesis."""
    return _run(synthesize(text, output_path, voice))


def available_voices() -> dict:
    return dict(VOICES)


def start_server(host: str = "0.0.0.0", port: int = 8091):
    """Start the FastAPI web UI."""
    import uvicorn
    sys.path.insert(0, _CF_ROOT)
    uvicorn.run("app:app", host=host, port=port, reload=True)
