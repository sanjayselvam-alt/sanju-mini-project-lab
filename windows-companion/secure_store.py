"""Windows-user-scoped DPAPI storage and privacy-minimal activity history."""
from __future__ import annotations

import ctypes
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


APP_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))) / "SanjuCompanion"
CONFIG_FILE = APP_DIR / "settings.dpapi"
ACTIVITY_FILE = APP_DIR / "activity.jsonl"


def _require_windows() -> None:
    if os.name != "nt":
        raise OSError("DPAPI storage is available only on Windows.")


class _DataBlob(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_uint32), ("pbData", ctypes.POINTER(ctypes.c_byte))]


def _to_blob(data: bytes) -> tuple[_DataBlob, Any]:
    buffer = ctypes.create_string_buffer(data, len(data))
    blob = _DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_byte)))
    return blob, buffer


def _dpapi(data: bytes, *, protect: bool) -> bytes:
    _require_windows()
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    source, source_buffer = _to_blob(data)
    target = _DataBlob()
    description = ctypes.c_wchar_p("Sanju Companion settings")

    blob_pointer = ctypes.POINTER(_DataBlob)
    if protect:
        crypt32.CryptProtectData.argtypes = [
            blob_pointer, ctypes.c_wchar_p, blob_pointer, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_uint32, blob_pointer,
        ]
        crypt32.CryptProtectData.restype = ctypes.c_int
        ok = crypt32.CryptProtectData(
            ctypes.byref(source), description, None, None, None, 0, ctypes.byref(target)
        )
    else:
        crypt32.CryptUnprotectData.argtypes = [
            blob_pointer, ctypes.POINTER(ctypes.c_wchar_p), blob_pointer,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, blob_pointer,
        ]
        crypt32.CryptUnprotectData.restype = ctypes.c_int
        ok = crypt32.CryptUnprotectData(
            ctypes.byref(source), None, None, None, None, 0, ctypes.byref(target)
        )
    if not ok:
        raise ctypes.WinError()

    try:
        return ctypes.string_at(target.pbData, target.cbData)
    finally:
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p
        kernel32.LocalFree(ctypes.cast(target.pbData, ctypes.c_void_p))


def default_config() -> dict[str, Any]:
    return {
        "device_id": str(uuid.uuid4()),
        "approved_folders": [],
        "approved_apps": [],
    }


def load_config() -> dict[str, Any]:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        config = default_config()
        save_config(config)
        return config

    raw = _dpapi(CONFIG_FILE.read_bytes(), protect=False)
    config = json.loads(raw.decode("utf-8"))
    if not isinstance(config, dict):
        raise ValueError("Invalid settings format.")
    config.setdefault("device_id", str(uuid.uuid4()))
    config.setdefault("approved_folders", [])
    config.setdefault("approved_apps", [])
    if not isinstance(config["approved_folders"], list) or not isinstance(config["approved_apps"], list):
        raise ValueError("Invalid permission settings.")
    return config


def save_config(config: dict[str, Any]) -> None:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(config, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    encrypted = _dpapi(payload, protect=True)
    temporary = CONFIG_FILE.with_suffix(".tmp")
    temporary.write_bytes(encrypted)
    os.replace(temporary, CONFIG_FILE)


def log_event(action: str, status: str) -> None:
    """Store only a short action label/status; never store paths, prompts, or file contents."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": str(action)[:80],
        "status": str(status)[:40],
    }
    with ACTIVITY_FILE.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    try:
        if ACTIVITY_FILE.stat().st_size > 1_000_000:
            lines = ACTIVITY_FILE.read_text(encoding="utf-8").splitlines()[-1500:]
            ACTIVITY_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError:
        pass


def read_recent_events(limit: int = 100) -> list[dict[str, str]]:
    if not ACTIVITY_FILE.exists():
        return []
    rows: list[dict[str, str]] = []
    for line in ACTIVITY_FILE.read_text(encoding="utf-8", errors="replace").splitlines()[-max(1, min(limit, 300)):]:
        try:
            item = json.loads(line)
            rows.append({
                "time": str(item.get("time", "")),
                "action": str(item.get("action", "")),
                "status": str(item.get("status", "")),
            })
        except (ValueError, AttributeError):
            continue
    return rows
