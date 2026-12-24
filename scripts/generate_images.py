#!/usr/bin/env python3
"""
Generate 9:16 comic-style images via Cloudflare Workers AI (FLUX.2 klein)
and harmonize color palettes using hahnec/color-matcher.
"""

import argparse
import base64
import json
import os
from io import BytesIO
from pathlib import Path
import requests
from PIL import Image

try:
    from color_matcher import ColorMatcher
    from color_matcher.normalizer import Normalizer
    HAS_COLOR_MATCHER = True
except ImportError:
    HAS_COLOR_MATCHER = False


DEFAULT_STYLE_SUFFIX = (
    "vibrant painterly Indian comic book illustration, bold clean black ink outlines, "
    "cinematic lighting, rich saturated colors, expressive faces, vertical 9:16 composition, "
    "high detail, no text, no watermark"
)


def generate_cf_image(
    account_id: str,
    api_token: str,
    prompt: str,
    width: int = 768,
    height: int = 1344,
    model: str = "@cf/black-forest-labs/flux-1-schnell",
) -> Image.Image:
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "width": width,
        "height": height,
        "num_steps": 6,
    }
    resp = requests.post(url, headers=headers, json=payload, timeout=120)
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "")
    if "application/json" in content_type:
        data = resp.json()
        b64 = data["result"]["image"]
        return Image.open(BytesIO(base64.b64decode(b64))).convert("RGB")
    return Image.open(BytesIO(resp.content)).convert("RGB")


def match_palette(src_img: Image.Image, ref_img: Image.Image) -> Image.Image:
    if not HAS_COLOR_MATCHER:
        return src_img
    import numpy as np

    cm = ColorMatcher()
    src_arr = np.asarray(src_img, dtype=np.float32) / 255.0
    ref_arr = np.asarray(ref_img, dtype=np.float32) / 255.0
    matched = cm.transfer(src=src_arr, ref=ref_arr, method="mkl")
    matched = Normalizer(matched).uint8_norm()
    return Image.fromarray(matched)


def main():
    parser = argparse.ArgumentParser(description="Generate comic shots via Cloudflare AI.")
    parser.add_argument("episode_dir", help="Path to episode folder containing script.json")
    parser.add_argument("--ref-style", default=None, help="Optional reference image for color-matcher")
    parser.add_argument("--model", default="@cf/black-forest-labs/flux-1-schnell")
    args = parser.parse_args()

    account_id = os.environ.get("CF_ACCOUNT_ID")
    api_token = os.environ.get("CF_API_TOKEN")
    if not account_id or not api_token:
        raise SystemExit("ERROR: CF_ACCOUNT_ID and CF_API_TOKEN must be set.")

    ep_dir = Path(args.episode_dir)
    script = json.loads((ep_dir / "script.json").read_text(encoding="utf-8"))
    raw_dir = ep_dir / "raw_shots"
    matched_dir = ep_dir / "shots"
    raw_dir.mkdir(parents=True, exist_ok=True)
    matched_dir.mkdir(parents=True, exist_ok=True)

    ref_img = Image.open(args.ref_style).convert("RGB") if args.ref_style and Path(args.ref_style).exists() else None

    for idx, shot in enumerate(script.get("shots", []), start=1):
        shot_id = shot.get("id", f"shot_{idx:02d}")
        raw_path = raw_dir / f"{shot_id}.png"
        out_path = matched_dir / f"{shot_id}.png"

        if out_path.exists():
            print(f"[SKIP] {shot_id}.png already exists")
            continue

        full_prompt = f"{shot['image_prompt']}, {DEFAULT_STYLE_SUFFIX}"
        img = generate_cf_image(account_id, api_token, full_prompt, model=args.model)
        img.save(raw_path)

        if ref_img is None:
            ref_img = img
            final_img = img
        else:
            final_img = match_palette(img, ref_img)

        final_img = final_img.resize((1080, 1920), Image.Resampling.LANCZOS)
        final_img.save(out_path)
        print(f"[OK] Generated & color-matched {out_path.name}")


if __name__ == "__main__":
    main()
