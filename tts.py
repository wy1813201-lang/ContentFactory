"""Text-to-speech using edge-tts (free, no API key needed)."""
import edge_tts
from pathlib import Path

# Good Chinese voices
VOICES = {
    "male": "zh-CN-YunxiNeural",
    "female": "zh-CN-XiaoxiaoNeural",
    "male2": "zh-CN-YunjianNeural",
    "female2": "zh-CN-XiaoyiNeural",
}


async def synthesize(text: str, output_path: str, voice: str = "male") -> str:
    """Convert text to speech audio file (.mp3)."""
    voice_id = VOICES.get(voice, VOICES["male"])
    communicate = edge_tts.Communicate(text, voice_id, rate="+5%")
    await communicate.save(output_path)
    return output_path


async def synthesize_with_subs(text: str, audio_path: str, srt_path: str, voice: str = "male") -> tuple[str, str]:
    """Convert text to speech + generate SRT subtitle file with word timing."""
    voice_id = VOICES.get(voice, VOICES["male"])
    communicate = edge_tts.Communicate(text, voice_id, rate="+5%")
    submaker = edge_tts.SubMaker()

    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                submaker.create_sub((chunk["offset"], chunk["duration"]), chunk["text"])

    # Convert WebVTT output to SRT
    vtt = submaker.generate_subs()
    srt = _vtt_to_srt(vtt)
    Path(srt_path).write_text(srt, encoding="utf-8")

    return audio_path, srt_path


def _vtt_to_srt(vtt: str) -> str:
    """Convert WebVTT to SRT format."""
    lines = vtt.strip().split("\n")
    srt_parts = []
    idx = 0
    i = 0
    # Skip WEBVTT header
    while i < len(lines) and not lines[i].strip().startswith("0"):
        i += 1
    while i < len(lines):
        line = lines[i].strip()
        if "-->" in line:
            idx += 1
            # Replace . with , for SRT timestamp format
            timestamp = line.replace(".", ",")
            text_lines = []
            i += 1
            while i < len(lines) and lines[i].strip() and "-->" not in lines[i]:
                text_lines.append(lines[i].strip())
                i += 1
            srt_parts.append(f"{idx}\n{timestamp}\n{chr(10).join(text_lines)}\n")
        else:
            i += 1
    return "\n".join(srt_parts)


async def synthesize_scenes(scenes: list[dict], output_dir: str, voice: str = "male") -> list[str]:
    """Generate TTS audio for each scene's narration."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    audio_paths = []
    for idx, scene in enumerate(scenes):
        path = str(Path(output_dir) / f"scene_{idx:02d}.mp3")
        await synthesize(scene["narration"], path, voice)
        audio_paths.append(path)
    return audio_paths


async def synthesize_scenes_with_subs(scenes: list[dict], output_dir: str, voice: str = "male") -> tuple[list[str], list[str]]:
    """Generate TTS audio + SRT subtitles for each scene."""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    audio_paths = []
    srt_paths = []
    for idx, scene in enumerate(scenes):
        audio_p = str(Path(output_dir) / f"scene_{idx:02d}.mp3")
        srt_p = str(Path(output_dir) / f"scene_{idx:02d}.srt")
        await synthesize_with_subs(scene["narration"], audio_p, srt_p, voice)
        audio_paths.append(audio_p)
        srt_paths.append(srt_p)
    return audio_paths, srt_paths
