#!/usr/bin/env python3
"""
Generate natural conversational Hindi/Hinglish dialogue & narration audio
for Batauli ka Sherlock using Gemini Flash TTS (google-genai SDK).
"""

import argparse
import json
import os
import wave
from pathlib import Path
from google import genai
from google.genai import types


def save_pcm_as_wav(pcm_bytes: bytes, out_path: Path, sample_rate: int = 24000) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    duration = len(pcm_bytes) / (sample_rate * 2)
    return round(duration, 3)


def generate_line_tts(
    client: genai.Client,
    text: str,
    voice_name: str,
    style_hint: str,
    out_path: Path,
    model: str = "gemini-2.5-flash-preview-tts",
) -> float:
    prompt = f"Style: {style_hint}\nSpeak naturally in Hindi/Hinglish:\n{text}"
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_name
                    )
                )
            ),
        ),
    )
    audio_bytes = response.candidates[0].content.parts[0].inline_data.data
    return save_pcm_as_wav(audio_bytes, out_path)


def main():
    parser = argparse.ArgumentParser(description="Generate TTS voices for an episode.")
    parser.add_argument("episode_dir", help="Path to episode folder containing script.json")
    parser.add_argument("--config", default="config.json", help="Path to config.json")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("ERROR: GEMINI_API_KEY environment variable is not set.")

    ep_dir = Path(args.episode_dir)
    script = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    voice_map = config.get("voices", {})

    client = genai.Client(api_key=api_key)
    audio_dir = ep_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    durations = {}
    for idx, shot in enumerate(script.get("shots", []), start=1):
        shot_id = shot.get("id", f"shot_{idx:02d}")
        dialogue = shot.get("dialogue")
        if not dialogue:
            continue

        speaker = shot.get("speaker", "narrator").lower()
        v_cfg = voice_map.get(speaker, voice_map.get("narrator", {"voice_name": "Charon", "style": "Natural Hindi"}))
        emotion = shot.get("emotion", "")
        style = f"{v_cfg['style']}. {emotion}".strip()

        out_wav = audio_dir / f"{shot_id}.wav"
        if out_wav.exists():
            with wave.open(str(out_wav), "rb") as wf:
                dur = round(wf.getnframes() / wf.getframerate(), 3)
            print(f"[SKIP] {shot_id}.wav already exists ({dur}s)")
        else:
            dur = generate_line_tts(client, dialogue, v_cfg["voice_name"], style, out_wav)
            print(f"[OK] {shot_id}.wav ({speaker} / {v_cfg['voice_name']}) -> {dur}s")

        durations[shot_id] = dur

    # End plate lines if present
    end_plate = script.get("end_plate", {})
    for idx, line in enumerate(end_plate.get("lines", []), start=1):
        speaker = line.get("speaker", "sherlock").lower()
        v_cfg = voice_map.get(speaker, {"voice_name": "Umbriel", "style": "Warm Hindi"})
        out_wav = audio_dir / f"end_plate_{idx:02d}.wav"
        if out_wav.exists():
            with wave.open(str(out_wav), "rb") as wf:
                dur = round(wf.getnframes() / wf.getframerate(), 3)
        else:
            dur = generate_line_tts(client, line["text"], v_cfg["voice_name"], v_cfg["style"], out_wav)
            print(f"[OK] end_plate_{idx:02d}.wav -> {dur}s")
        durations[f"end_plate_{idx:02d}"] = dur

    (ep_dir / "durations.json").write_text(json.dumps(durations, indent=2), encoding="utf-8")
    print(f"Saved durations to {ep_dir / 'durations.json'}")


if __name__ == "__main__":
    main()
