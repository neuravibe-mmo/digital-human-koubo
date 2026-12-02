#!/usr/bin/env python3
"""Export full, sequential, pre-filled Renoise MCP cURL commands (without API_KEY)
so the workflow can stop right before calling Renoise and show every real payload.

Configuration (highest -> lowest):
1. CLI flag --provider
2. Environment variable VIDEO_PROVIDER (inspect | renoise)
3. .env files (cwd/parent .env, ~/.config/digital-human-koubo/image.env, ~/.config/xiaolin-explainer/keys.env)
4. Default: renoise (keeps original behavior unless VIDEO_PROVIDER=inspect is configured)

Usage examples:
  # Check active video provider
  python3 scripts/export_renoise_curl.py --check

  # Export full sequential cURLs from build_tasks.py output (with optional local image/audio uploads)
  python3 scripts/export_renoise_curl.py \
    --upload reference_image=assets/avatar_ref.jpg \
    --tasks tasks.json \
    --batch-size 10

  # Combine talking-head tasks + B-roll tasks in exact call order
  python3 scripts/export_renoise_curl.py \
    --upload reference_image=out/host.png \
    --upload reference_audio=voice/c01.wav \
    --tasks host_tasks.json \
    --tasks broll_tasks.json
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
import sys
from pathlib import Path

RENOISE_MCP_URL = "https://renoise.ai/api/public/mcp"
DEFAULT_VIDEO_PROVIDER = "renoise"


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


def resolve_video_provider(cli_provider: str | None) -> str:
    merged: dict[str, str] = {}
    for p in reversed(_candidate_env_paths()):
        merged.update(_parse_env_file(p))
    if os.environ.get("VIDEO_PROVIDER"):
        merged["VIDEO_PROVIDER"] = os.environ["VIDEO_PROVIDER"]
    return (cli_provider or merged.get("VIDEO_PROVIDER") or DEFAULT_VIDEO_PROVIDER).strip().lower()


def load_known_materials() -> dict[str, dict[str, str]]:
    """Read persona.json (if present beside scripts/) to resolve known material IDs to local files."""
    mapping: dict[str, dict[str, str]] = {}
    persona_path = Path(__file__).resolve().parent.parent / "persona.json"
    if not persona_path.is_file():
        return mapping
    try:
        p = json.loads(persona_path.read_text(encoding="utf-8"))
        ref = p.get("renoise", {}).get("reference_material")
        if ref:
            mapping[ref] = {
                "name": p.get("name", "default"),
                "local_path": str((persona_path.parent / "assets/avatar_ref.jpg").resolve()),
                "role": "reference_image",
            }
        for key, host in (p.get("other_hosts") or {}).items():
            href = host.get("reference_material") or host.get("still_task")
            if href:
                local_asset = host.get("asset")
                mapping[href] = {
                    "name": host.get("name", key),
                    "local_path": str((persona_path.parent / local_asset).resolve()) if local_asset else "(Renoise stored asset)",
                    "role": "reference_image",
                }
    except Exception:
        pass
    return mapping


def shell_escape_single(s: str) -> str:
    return s.replace("'", "'\"'\"'")


def format_mcp_curl(rpc_id: int, tool_name: str, arguments: dict) -> str:
    body = {
        "jsonrpc": "2.0",
        "id": rpc_id,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments,
        },
    }
    pretty_json = json.dumps(body, ensure_ascii=False, indent=2)
    escaped = shell_escape_single(pretty_json)
    return (
        f"curl -X POST {RENOISE_MCP_URL} \\\n"
        f'  -H "Content-Type: application/json" \\\n'
        f'  -H "Accept: application/json, text/event-stream" \\\n'
        f"  -d '{escaped}'"
    )


def describe_local_file(path_str: str) -> tuple[str, str, str]:
    p = Path(path_str).expanduser()
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or "application/octet-stream"
    if p.is_file():
        size_kb = p.stat().st_size / 1024.0
        return str(p.resolve()), mime, f"{size_kb:.1f} KB"
    return str(p), mime, "(chưa tồn tại trên đĩa)"


def summarize_task_media(tasks: list[dict], known_materials: dict[str, dict[str, str]], ref_map: dict[str, str]) -> list[str]:
    notes: list[str] = []
    seen: set[tuple[str, str, str]] = set()
    for t in tasks:
        label = t.get("label") or t.get("idempotencyKey") or t.get("model", "task")
        refs = t.get("references") or []
        for r in refs:
            ref_id = str(r.get("ref", ""))
            role = str(r.get("role", "reference"))
            if ref_id in ref_map:
                abs_p, mime, sz = describe_local_file(ref_map[ref_id])
                detail = f"{abs_p} ({mime}, {sz})"
            elif ref_id in known_materials:
                info = known_materials[ref_id]
                detail = f"{info['name']} -> {info['local_path']}"
            elif Path(ref_id).expanduser().is_file():
                abs_p, mime, sz = describe_local_file(ref_id)
                detail = f"{abs_p} ({mime}, {sz})"
            else:
                detail = "(ID tài nguyên trên Renoise — cần lấy từ bước upload_files trước nếu dùng ảnh/audio local mới)"
            key = (role, ref_id, detail)
            if key not in seen:
                seen.add(key)
                kind_vn = (
                    "Ảnh tham chiếu" if "image" in role or "frame" in role
                    else ("Audio tham chiếu" if "audio" in role else f"Tài nguyên ({role})")
                )
                notes.append(f"- **{kind_vn}** (`role={role}`, `ref={ref_id}`): {detail} *(ví dụ dùng trong `{label}`)*")
    return notes


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Stop before calling Renoise and output sequential, fully pre-filled cURL commands (no API_KEY)."
    )
    parser.add_argument("--check", action="store_true", help="Print resolved VIDEO_PROVIDER and exit")
    parser.add_argument("--provider", choices=("inspect", "renoise"), help="Override VIDEO_PROVIDER")
    parser.add_argument(
        "--upload",
        action="append",
        default=[],
        help="Local file to upload before create_tasks: 'role=path' (e.g. reference_image=host.png) or 'path'",
    )
    parser.add_argument(
        "--ref-file",
        action="append",
        default=[],
        help="Map a material/task ref id to its local file path for clear annotation: 'material:329814=assets/avatar_ref.jpg'",
    )
    parser.add_argument(
        "--tasks",
        action="append",
        default=[],
        help="Path to JSON file containing an array of Renoise task objects (repeatable)",
    )
    parser.add_argument("--batch-size", type=int, default=10, help="Max tasks per create_tasks call (default: 10)")
    parser.add_argument("--no-estimate", action="store_true", help="Skip emitting estimate_cost cURL")
    parser.add_argument("--out", help="Optional output markdown file to also save all cURL calls")
    args = parser.parse_args()

    provider = resolve_video_provider(args.provider)
    if args.check:
        print(
            json.dumps(
                {
                    "video_provider": provider,
                    "renoise_mcp_url": RENOISE_MCP_URL,
                    "behavior": (
                        "STOP before calling Renoise and print sequential, fully pre-filled cURLs (no API_KEY)"
                        if provider == "inspect"
                        else "Call Renoise MCP normally"
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if not args.upload and not args.tasks:
        parser.error("Provide at least one --tasks <file.json> and/or --upload <file>")

    ref_map: dict[str, str] = {}
    for item in args.ref_file:
        if "=" in item:
            k, v = item.split("=", 1)
            ref_map[k.strip()] = v.strip()

    known_materials = load_known_materials()

    lines: list[str] = []
    lines.append("# Danh sách cURL gọi lên Renoise (chế độ dừng kiểm tra — bỏ qua API_KEY)")
    lines.append("")
    lines.append(f"- **Endpoint MCP**: `{RENOISE_MCP_URL}`")
    lines.append("- **Lưu ý**: Đã lược bỏ `Authorization` / `API_KEY`. Toàn bộ nội dung payload bên dưới đã điền đầy đủ dữ liệu thật theo đúng thứ tự gọi.")
    lines.append("")

    call_no = 0

    # 1. Sequential upload_files calls (if any local image/audio needs uploading)
    if args.upload:
        for idx, spec in enumerate(args.upload, 1):
            if "=" in spec and not spec.startswith("/"):
                role, path_str = spec.split("=", 1)
                role = role.strip()
                path_str = path_str.strip()
            else:
                path_str = spec.strip()
                mime_guess, _ = mimetypes.guess_type(path_str)
                role = "reference_audio" if (mime_guess or "").startswith("audio/") else "reference_image"

            abs_path, mime, size_str = describe_local_file(path_str)
            call_no += 1
            media_label = "Ảnh" if mime.startswith("image/") else ("Audio" if mime.startswith("audio/") else "File")
            lines.append(f"## Lần gọi #{call_no}: `upload_files` — Tải {media_label} lên Renoise (file {idx}/{len(args.upload)})")
            lines.append(f"- **Cần truyền {media_label}**: `{abs_path}` (`{mime}`, {size_str}, vai trò: `{role}`)")
            lines.append("- **Mục đích**: Lấy về `material:<id>` để gắn vào trường `references` của các lệnh `create_tasks` phía sau.")
            lines.append("")
            lines.append("```bash")
            lines.append(
                format_mcp_curl(
                    rpc_id=call_no,
                    tool_name="upload_files",
                    arguments={
                        "files": [
                            {
                                "path": abs_path,
                                "filename": Path(abs_path).name,
                                "mimeType": mime,
                                "role": role,
                            }
                        ]
                    },
                )
            )
            lines.append("```")
            lines.append("")

    # 2. Load each tasks file and emit estimate_cost + batched create_tasks calls
    for tf in args.tasks:
        tpath = Path(tf)
        raw_data = json.loads(tpath.read_text(encoding="utf-8"))
        if isinstance(raw_data, dict) and "tasks" in raw_data:
            tasks = raw_data["tasks"]
        elif isinstance(raw_data, list):
            tasks = raw_data
        else:
            sys.exit(f"Unsupported tasks JSON format in {tpath}: expected list or {{\"tasks\": [...]}}")

        if not tasks:
            continue

        # 2a. estimate_cost
        if not args.no_estimate:
            call_no += 1
            media_notes = summarize_task_media(tasks, known_materials, ref_map)
            lines.append(f"## Lần gọi #{call_no}: `estimate_cost` — Báo giá cho `{tpath.name}` ({len(tasks)} task)")
            if media_notes:
                lines.append("- **Ảnh / Audio được tham chiếu trong nhóm task này**:")
                lines.extend(media_notes)
            else:
                lines.append("- **Ảnh / Audio truyền kèm**: Không (Text-to-Video thuần).")
            lines.append("")
            lines.append("```bash")
            lines.append(format_mcp_curl(rpc_id=call_no, tool_name="estimate_cost", arguments={"tasks": tasks}))
            lines.append("```")
            lines.append("")

        # 2b. create_tasks in batches
        batch_size = max(1, args.batch_size)
        total_batches = (len(tasks) + batch_size - 1) // batch_size
        for b_idx in range(total_batches):
            batch = tasks[b_idx * batch_size : (b_idx + 1) * batch_size]
            call_no += 1
            media_notes = summarize_task_media(batch, known_materials, ref_map)
            models = sorted({str(t.get("model", "unknown")) for t in batch})
            total_sec = sum(int(t.get("duration", 0)) for t in batch if isinstance(t.get("duration"), (int, float)))
            lines.append(
                f"## Lần gọi #{call_no}: `create_tasks` — `{tpath.name}` (Batch {b_idx + 1}/{total_batches}: {len(batch)} task, tổng {total_sec}s, model: {', '.join(models)})"
            )
            if media_notes:
                lines.append("- **Ảnh / Audio cần truyền kèm trong lệnh này**:")
                lines.extend(media_notes)
            else:
                lines.append("- **Ảnh / Audio truyền kèm**: Không (Text-to-Video thuần).")
            lines.append("")
            lines.append("```bash")
            lines.append(format_mcp_curl(rpc_id=call_no, tool_name="create_tasks", arguments={"tasks": batch}))
            lines.append("```")
            lines.append("")

    output = "\n".join(lines).rstrip() + "\n"
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
