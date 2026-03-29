"""ContentFactory - AI自动内容工厂."""
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.templating import Jinja2Templates

from pipeline import run_pipeline, get_job, list_jobs

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

app = FastAPI(title="ContentFactory", version="1.0.0")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    all_jobs = list_jobs()
    for j in all_jobs:
        j["created_fmt"] = datetime.fromtimestamp(j["created_at"]).strftime("%m-%d %H:%M")
    return templates.TemplateResponse("index.html", {"request": request, "jobs": all_jobs})


@app.post("/api/create")
async def create_job(topic: str = Form(...), style: str = Form("科普"), voice: str = Form("male")):
    job_id = await run_pipeline(topic, style, voice)
    return {"job_id": job_id}


@app.get("/api/job/{job_id}")
async def api_job_status(job_id: str):
    j = get_job(job_id)
    if not j:
        return {"error": "not found"}
    return {
        "id": j["id"], "topic": j["topic"], "status": j["status"],
        "progress": j["progress"], "error": j["error"],
        "script": j["script"],
        "has_video": j["video_path"] is not None,
    }


@app.get("/download/{job_id}")
async def download_video(job_id: str):
    j = get_job(job_id)
    if not j or not j["video_path"]:
        return {"error": "no video"}
    return FileResponse(j["video_path"], filename=f"{j['topic']}.mp4", media_type="video/mp4")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8091, reload=True)
