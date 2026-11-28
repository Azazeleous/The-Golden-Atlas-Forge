"""Safe, non-executing format detection and artifact normalization."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import PurePosixPath
import json
import re
from typing import Any


@dataclass(frozen=True)
class ArtifactEnvelope:
    artifact_id: str
    source_path: str
    sha256: str
    format: str
    language: str
    byte_length: int
    metadata: dict[str, Any]


def detect_format(path: str, content: bytes) -> tuple[str, str]:
    suffix = PurePosixPath(path).suffix.lower()
    signatures = {
        ".py": ("source", "python"), ".js": ("source", "javascript"),
        ".mjs": ("source", "javascript"), ".ts": ("source", "typescript"),
        ".tsx": ("source", "typescript-react"), ".jsx": ("source", "javascript-react"),
        ".html": ("document", "html"), ".htm": ("document", "html"),
        ".md": ("document", "markdown"), ".txt": ("text", "plain"),
        ".json": ("data", "json"), ".toml": ("data", "toml"),
        ".yaml": ("data", "yaml"), ".yml": ("data", "yaml"),
        ".xml": ("document", "xml"), ".css": ("source", "css"),
        ".sh": ("source", "shell"), ".rs": ("source", "rust"),
        ".go": ("source", "go"), ".java": ("source", "java"),
    }
    if suffix in signatures:
        return signatures[suffix]
    if content.startswith(b"PK\x03\x04"):
        return "archive", "zip"
    if content.startswith(b"%PDF-"):
        return "document", "pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "png"
    if b"<!DOCTYPE html" in content[:512].upper() or b"<html" in content[:512].lower():
        return "document", "html"
    return "binary" if b"\x00" in content[:4096] else "text", "unknown"


def normalize(path: str, content: bytes) -> ArtifactEnvelope:
    digest = sha256(content).hexdigest()
    kind, language = detect_format(path, content)
    text = content.decode("utf-8", errors="replace")
    metadata: dict[str, Any] = {"kind": kind, "line_count": text.count("\n") + 1}
    if language == "json":
        try:
            parsed = json.loads(text)
            metadata["top_level_type"] = type(parsed).__name__
            if isinstance(parsed, dict):
                metadata["top_level_keys"] = sorted(map(str, parsed.keys()))[:100]
        except json.JSONDecodeError as exc:
            metadata["parse_error"] = f"JSON:{exc.msg}@{exc.lineno}:{exc.colno}"
    elif language == "markdown":
        metadata["headings"] = re.findall(r"(?m)^#{1,6}\s+(.+)$", text)[:100]
    elif language == "html":
        metadata["title"] = (re.search(r"(?is)<title[^>]*>(.*?)</title>", text) or [None, None])[1]
        metadata["script_count"] = len(re.findall(r"(?is)<script\b", text))
    artifact_id = sha256((path + "\0" + digest).encode()).hexdigest()[:24]
    return ArtifactEnvelope(artifact_id, path, digest, language, language,
                            len(content), metadata)


def to_dict(envelope: ArtifactEnvelope) -> dict[str, Any]:
    return asdict(envelope)
