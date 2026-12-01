#!/usr/bin/env python3
"""Dual-mode image generation helper for Custom Image API (default) + Renoise coexistence.

Supports both:
- Text-to-Image:  POST {IMAGE_API_BASE_URL}/v1/images/generations
- Image-to-Image: POST {IMAGE_API_BASE_URL}/v1/images/edits  (when --ref is given; local files are auto-encoded as data:image/...;base64,...)

Configuration precedence (highest -> lowest):
1. CLI flags (--provider, --base-url, --api-key, --model)
2. Environment variables (IMAGE_PROVIDER, IMAGE_API_BASE_URL, IMAGE_API_KEY, IMAGE_API_MODEL)
3. .env files:
   - ./.env (and parent directories up to 4 levels)
   - ~/.config/digital-human-koubo/image.env
   - ~/.config/xiaolin-explainer/keys.env
4. Defaults:
   - IMAGE_PROVIDER=custom
   - IMAGE_API_BASE_URL=https://neuravibemmo.dpdns.org
   - IMAGE_API_MODEL=gemini-pro

Examples:
  # Check current configuration & active provider
  python3 scripts/gen_image.py --check

  # Text-to-Image (stickers, background, new avatar from text)
  python3 scripts/gen_image.py --prompt "..." --ratio 16:9 --size 2K --out out/host.png

  # Image-to-Image (4-view sheet, scene composite, keep user's face)
  python3 scripts/gen_image.py --ref assets/avatar_ref.jpg --prompt "..." --ratio 9:16 --size 2K --out out/scene.png
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_PROVIDER = "custom"
DEFAULT_BASE_URL = "https://neuravibemmo.dpdns.org"
DEFAULT_MODEL = "gemini-pro"
DEFAULT_SIZE = "2K"
VALID_MODELS = (
    "gemini-pro",
    "gemini-flash",
    "gemini-flash-thinking",
    "gemini-flash-lite",
)


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                v = v[1:-1]
            values[k] = v
    except OSError:
        pass
    return values


def _candidate_env_paths() -> list[Path]:
    paths: list[Path] = []
    seen: set[Path] = set()

    def add(p: Path) -> None:
        rp = p.expanduser()
        if rp not in seen:
            seen.add(rp)
            paths.append(rp)

    # Walk up from cwd and from this script's location (up to 4 levels)
    for start in (Path.cwd(), Path(__file__).resolve().parent):
        cur = start
        for _ in range(5):
            add(cur / ".env")
            if cur.parent == cur:
                break
            cur = cur.parent

    add(Path("~/.config/digital-human-koubo/image.env"))
    add(Path("~/.config/xiaolin-explainer/keys.env"))
    return paths


def load_config(args: argparse.Namespace) -> dict[str, str]:
    merged: dict[str, str] = {}
    # Lowest priority first among files: load reverse so closer .env wins
    for p in reversed(_candidate_env_paths()):
        merged.update(_parse_env_file(p))
    # Process environment overrides .env files
    for key in (
        "IMAGE_PROVIDER",
        "IMAGE_API_BASE_URL",
        "IMAGE_API_KEY",
        "IMAGE_API_MODEL",
    ):
        if os.environ.get(key):
            merged[key] = os.environ[key]

    provider = (args.provider or merged.get("IMAGE_PROVIDER") or DEFAULT_PROVIDER).strip().lower()
    base_url = (args.base_url or merged.get("IMAGE_API_BASE_URL") or DEFAULT_BASE_URL).strip().rstrip("/")
    api_key = (args.api_key or merged.get("IMAGE_API_KEY") or "").strip()
    model = (args.model or merged.get("IMAGE_API_MODEL") or DEFAULT_MODEL).strip()

    return {
        "provider": provider,
        "base_url": base_url,
        "api_key": api_key,
        "model": model,
    }


def encode_image_input(ref: str) -> str:
    """Convert a local file path to a base64 data URI; pass URLs & data URIs through."""
    if ref.startswith(("http://", "https://", "data:image/")):
        return ref
    path = Path(ref).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Reference image not found: {path}")
    mime, _ = mimetypes.guess_type(str(path))
    if not mime or not mime.startswith("image/"):
        raw_head = path.read_bytes()[:12]
        if raw_head.startswith(b"\x89PNG"):
            mime = "image/png"
        elif raw_head.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
        elif raw_head[:4] == b"RIFF" and raw_head[8:12] == b"WEBP":
            mime = "image/webp"
        else:
            mime = "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def _detect_format(raw: bytes) -> str:
    if raw.startswith(b"\x89PNG"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return "unknown"


def _decode_item_bytes(item: dict) -> bytes:
    if item.get("b64_json"):
        payload = item["b64_json"].strip()
        if payload.startswith("data:") and "," in payload:
            payload = payload.split(",", 1)[1]
        return base64.b64decode(payload)
    if item.get("url"):
        url = item["url"].strip()
        if url.startswith("data:") and "," in url:
            return base64.b64decode(url.split(",", 1)[1])
        req = urllib.request.Request(url, headers={"User-Agent": "gen_image/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.read()
    raise RuntimeError(f"Unsupported response item (missing b64_json/url): {list(item.keys())}")


def _save_image_bytes(raw: bytes, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    detected = _detect_format(raw)
    ext = out_path.suffix.lower().lstrip(".")
    ext_norm = "jpeg" if ext in ("jpg", "jpeg") else ext

    # If extension mismatches actual bytes and Pillow is available, convert cleanly
    if detected != "unknown" and ext_norm in ("png", "jpeg", "webp") and detected != ext_norm:
        try:
            from PIL import Image  # type: ignore

            img = Image.open(io.BytesIO(raw))
            if ext_norm == "jpeg" and img.mode in ("RGBA", "LA", "P"):
                img = img.convert("RGB")
            fmt = {"png": "PNG", "jpeg": "JPEG", "webp": "WEBP"}[ext_norm]
            save_kwargs = {"quality": 95} if fmt == "JPEG" else {}
            img.save(out_path, format=fmt, **save_kwargs)
            return out_path
        except Exception:
            pass

    out_path.write_bytes(raw)
    return out_path


def _post_json(url: str, api_key: str, payload: dict, timeout: int, retries: int = 2) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "User-Agent": "gen_image/1.0",
    }
    last_err: Exception | None = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body)
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="replace")[:500]
            except Exception:
                pass
            last_err = RuntimeError(f"HTTP {e.code} from {url}: {err_body}")
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(2 ** (attempt + 1))
                continue
            raise last_err
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = RuntimeError(f"Request error calling {url}: {e}")
            if attempt < retries:
                time.sleep(2 ** (attempt + 1))
                continue
            raise last_err
    raise last_err or RuntimeError("Unknown error")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate or edit images via custom /v1/images/{generations,edits} API (coexists with Renoise)."
    )
    parser.add_argument("--prompt", help="Image generation/editing prompt")
    parser.add_argument("--prompt-file", help="Read prompt text from a UTF-8 file")
    parser.add_argument(
        "--ref",
        action="append",
        default=[],
        help="Reference image path, URL, or data URI (repeatable; switches endpoint to /v1/images/edits)",
    )
    parser.add_argument("--out", help="Output image file path (e.g. out/host.png)")
    parser.add_argument("--ratio", "--aspect-ratio", dest="ratio", help="Aspect ratio, e.g. 16:9, 9:16, 1:1")
    parser.add_argument("--size", default=DEFAULT_SIZE, help="Output size, e.g. 2K or 1080x1920 (default: 2K)")
    parser.add_argument("--model", help=f"Model name (default from env or {DEFAULT_MODEL})")
    parser.add_argument("-n", type=int, default=1, help="Number of images to generate (default: 1)")
    parser.add_argument(
        "--response-format",
        choices=("b64_json", "url"),
        default="b64_json",
        help="API response format (default: b64_json)",
    )
    parser.add_argument("--provider", choices=("custom", "renoise"), help="Override IMAGE_PROVIDER")
    parser.add_argument("--base-url", help="Override IMAGE_API_BASE_URL")
    parser.add_argument("--api-key", help="Override IMAGE_API_KEY")
    parser.add_argument("--timeout", type=int, default=180, help="HTTP timeout in seconds (default: 180)")
    parser.add_argument("--check", action="store_true", help="Print resolved config and exit")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and print request summary without sending")

    args = parser.parse_args()
    cfg = load_config(args)

    if args.check:
        masked = (
            cfg["api_key"][:6] + "..." + cfg["api_key"][-4:]
            if len(cfg["api_key"]) > 12
            else ("(set)" if cfg["api_key"] else "(missing)")
        )
        print(
            json.dumps(
                {
                    "provider": cfg["provider"],
                    "base_url": cfg["base_url"],
                    "model": cfg["model"],
                    "api_key": masked,
                    "endpoints": {
                        "t2i": f"{cfg['base_url']}/v1/images/generations",
                        "i2i": f"{cfg['base_url']}/v1/images/edits",
                    },
                    "valid_models": list(VALID_MODELS),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if cfg["provider"] == "renoise":
        print(
            "IMAGE_PROVIDER=renoise is active: use Renoise MCP tools (GPT Image 2.5 / Seedream 5.0 Pro / grok-image) "
            "or pass --provider custom to call the custom image API.",
            file=sys.stderr,
        )
        return 2

    prompt = args.prompt
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8").strip()
    if not prompt:
        parser.error("--prompt or --prompt-file is required")
    if not args.out:
        parser.error("--out is required")
    if not cfg["api_key"] and not args.dry_run:
        sys.exit("Missing IMAGE_API_KEY. Set it in .env or environment variables.")

    is_edit = len(args.ref) > 0
    endpoint = f"{cfg['base_url']}/v1/images/edits" if is_edit else f"{cfg['base_url']}/v1/images/generations"

    payload: dict = {
        "model": cfg["model"],
        "prompt": prompt,
        "n": args.n,
        "response_format": args.response_format,
    }
    if args.ratio:
        payload["aspect_ratio"] = args.ratio
    if args.size:
        payload["size"] = args.size
    if is_edit:
        payload["images"] = [encode_image_input(r) for r in args.ref]

    if args.dry_run:
        preview = dict(payload)
        if "images" in preview:
            preview["images"] = [
                (img[:48] + f"... ({len(img)} chars)") if img.startswith("data:") else img
                for img in preview["images"]
            ]
        print(
            json.dumps(
                {
                    "mode": "image-to-image" if is_edit else "text-to-image",
                    "endpoint": endpoint,
                    "out": str(Path(args.out)),
                    "payload": preview,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    result = _post_json(endpoint, cfg["api_key"], payload, timeout=args.timeout)
    items = result.get("data") or []
    if not items:
        sys.exit(f"API returned no images: {json.dumps(result, ensure_ascii=False)[:400]}")

    out_base = Path(args.out)
    saved: list[str] = []
    for idx, item in enumerate(items):
        raw = _decode_item_bytes(item)
        if len(items) == 1:
            target = out_base
        else:
            target = out_base.with_name(f"{out_base.stem}_{idx + 1}{out_base.suffix}")
        written = _save_image_bytes(raw, target)
        saved.append(str(written))

    print(
        json.dumps(
            {
                "mode": "image-to-image" if is_edit else "text-to-image",
                "endpoint": endpoint,
                "model": cfg["model"],
                "files": saved,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
