"""ContentFactory CLI — AI自动内容工厂 command-line interface."""
import json as _json
import shutil
import sys

import click

from cli_anything.contentfactory.utils.contentfactory_backend import (
    create_content,
    create_content_async,
    get_status,
    get_all_jobs,
    gen_script,
    gen_tts,
    available_voices,
    start_server,
)


def _out(data, as_json: bool):
    """Print output in JSON or human-readable format."""
    if as_json:
        click.echo(_json.dumps(data, ensure_ascii=False, indent=2))
    elif isinstance(data, dict):
        for k, v in data.items():
            if k == "script" and isinstance(v, dict):
                click.echo(f"  {k}:")
                click.echo(f"    title: {v.get('title', '')}")
                for i, s in enumerate(v.get("scenes", [])):
                    click.echo(f"    [{i+1}] {s.get('narration', '')}")
            else:
                click.echo(f"  {k}: {v}")
    else:
        click.echo(data)


@click.group(invoke_without_command=True)
@click.option("--json", "as_json", is_flag=True, help="Machine-readable JSON output")
@click.pass_context
def cli(ctx, as_json):
    """ContentFactory — AI自动内容工厂 CLI."""
    ctx.ensure_object(dict)
    ctx.obj["json"] = as_json
    if ctx.invoked_subcommand is None:
        _repl()


@cli.command()
@click.argument("topic")
@click.option("--style", default="科普", type=click.Choice(["科普", "故事", "新闻", "教程", "评论"]))
@click.option("--voice", default="male", type=click.Choice(["male", "female", "male2", "female2"]))
@click.option("--async", "no_wait", is_flag=True, help="Return immediately without waiting")
@click.pass_context
def create(ctx, topic, style, voice, no_wait):
    """Run full pipeline: script → TTS → frames → video."""
    as_json = ctx.obj["json"]
    if no_wait:
        job_id = create_content_async(topic, style, voice)
        _out({"id": job_id, "status": "started"}, as_json)
    else:
        click.echo(f"Generating: {topic} ({style})...")
        result = create_content(topic, style, voice)
        _out(result, as_json)


@cli.command()
@click.argument("job_id")
@click.pass_context
def status(ctx, job_id):
    """Check job progress."""
    j = get_status(job_id)
    if not j:
        _out({"error": "not found"}, ctx.obj["json"])
        return
    _out({
        "id": j["id"], "topic": j["topic"], "status": j["status"],
        "progress": j["progress"], "error": j["error"],
        "has_video": j.get("video_path") is not None,
    }, ctx.obj["json"])


@cli.command(name="list")
@click.pass_context
def list_cmd(ctx):
    """List all jobs."""
    jobs = get_all_jobs()
    if ctx.obj["json"]:
        _out([{"id": j["id"], "topic": j["topic"], "status": j["status"],
               "progress": j["progress"]} for j in jobs], True)
    elif not jobs:
        click.echo("No jobs yet.")
    else:
        for j in jobs:
            mark = "✓" if j["status"] == "done" else "✗" if j["status"] == "error" else "…"
            click.echo(f"  {mark} [{j['id']}] {j['topic']} — {j['status']} ({j['progress']}%)")


@cli.command()
@click.argument("job_id")
@click.option("-o", "--output", default=None, help="Output file path")
@click.pass_context
def download(ctx, job_id, output):
    """Download generated video."""
    j = get_status(job_id)
    if not j or not j.get("video_path"):
        _out({"error": "no video available"}, ctx.obj["json"])
        return
    src = j["video_path"]
    dst = output or f"{j['topic']}.mp4"
    shutil.copy2(src, dst)
    _out({"downloaded": dst, "source": src}, ctx.obj["json"])
    if not ctx.obj["json"]:
        click.echo(f"  Saved to: {dst}")


@cli.command()
@click.argument("topic")
@click.option("--style", default="科普")
@click.option("--duration", default="60秒")
@click.pass_context
def script(ctx, topic, style, duration):
    """Generate script only (no video)."""
    click.echo(f"Generating script: {topic}...") if not ctx.obj["json"] else None
    result = gen_script(topic, style, duration)
    _out(result, ctx.obj["json"])


@cli.command()
@click.argument("text")
@click.option("-o", "--output", default="output.mp3", help="Output audio file")
@click.option("--voice", default="male", type=click.Choice(["male", "female", "male2", "female2"]))
@click.pass_context
def tts(ctx, text, output, voice):
    """Text-to-speech synthesis."""
    path = gen_tts(text, output, voice)
    _out({"output": path, "voice": voice}, ctx.obj["json"])


@cli.command()
@click.option("--host", default="0.0.0.0")
@click.option("--port", default=8091, type=int)
def serve(host, port):
    """Start the FastAPI web UI."""
    click.echo(f"Starting ContentFactory web UI on {host}:{port}...")
    start_server(host, port)


@cli.command()
def voices():
    """List available TTS voices."""
    for name, vid in available_voices().items():
        click.echo(f"  {name}: {vid}")


def _repl():
    """Interactive REPL mode."""
    click.echo("ContentFactory REPL — type 'help' or a command. 'quit' to exit.")
    cmd_map = {
        "create": create, "status": status, "list": list_cmd,
        "download": download, "script": script, "tts": tts,
        "serve": serve, "voices": voices,
    }
    while True:
        try:
            line = click.prompt("cf", prompt_suffix="> ").strip()
        except (EOFError, KeyboardInterrupt):
            click.echo("\nBye.")
            break
        if not line:
            continue
        if line in ("quit", "exit", "q"):
            click.echo("Bye.")
            break
        if line == "help":
            click.echo("Commands: create, status, list, download, script, tts, serve, voices, quit")
            continue
        parts = line.split()
        cmd_name, args = parts[0], parts[1:]
        if cmd_name not in cmd_map:
            click.echo(f"Unknown command: {cmd_name}. Type 'help' for available commands.")
            continue
        try:
            cmd_map[cmd_name](args, standalone_mode=False)
        except SystemExit:
            pass
        except Exception as e:
            click.echo(f"Error: {e}")
