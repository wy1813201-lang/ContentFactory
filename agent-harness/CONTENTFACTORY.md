# ContentFactory CLI-Anything Harness

CLI harness for ContentFactory — AI自动内容工厂.

## Commands

| Command | Description |
|---------|-------------|
| `create <topic>` | Run full pipeline: script → TTS → frames → video |
| `status <job_id>` | Check job progress |
| `list` | List all jobs |
| `download <job_id>` | Download generated video |
| `script <topic>` | Generate script only |
| `tts <text>` | Text-to-speech only |
| `serve` | Start the FastAPI web UI |

All commands support `--json` for machine-readable output.
Default (no subcommand) enters REPL mode.

## Backend

Wraps the existing ContentFactory Python modules directly (scriptwriter, tts, composer, pipeline).
