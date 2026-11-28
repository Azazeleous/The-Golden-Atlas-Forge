"""Safe, non-executing format detection and bounded artifact normalization.

[SS][TDOC-META-WRAPPER-V8-§-OMNI-PARSER]
The parser treats source bytes as data. It never imports or executes candidate code.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from pathlib import PurePosixPath
import json
import re
from typing import Any


MAX_PARSE_BYTES = 2_000_000
MAX_AST_NODES = 50_000
PARSER_ID = "golden-atlas-omni-parser"
PARSER_VERSION = "1.1.0"


@dataclass(frozen=True)
class ArtifactEnvelope:
    artifact_id: str
    source_path: str
    sha256: str
    format: str
    language: str
    byte_length: int
    metadata: dict[str, Any]
    provenance: dict[str, Any] = field(default_factory=dict)
    evidence_state: str = "UNKNOWN"


def detect_format(path: str, content: bytes) -> tuple[str, str]:
    suffix = PurePosixPath(path).suffix.lower()
    signatures = {
        ".py": ("source", "python"), ".pyi": ("source", "python-stub"),
        ".js": ("source", "javascript"), ".mjs": ("source", "javascript"),
        ".cjs": ("source", "javascript"), ".ts": ("source", "typescript"),
        ".tsx": ("source", "typescript-react"), ".jsx": ("source", "javascript-react"),
        ".html": ("document", "html"), ".htm": ("document", "html"),
        ".xhtml": ("document", "html"), ".md": ("document", "markdown"),
        ".rst": ("document", "restructuredtext"), ".txt": ("text", "plain"),
        ".json": ("data", "json"), ".jsonl": ("data", "jsonl"),
        ".ipynb": ("data", "jupyter-notebook"), ".toml": ("data", "toml"),
        ".yaml": ("data", "yaml"), ".yml": ("data", "yaml"),
        ".xml": ("document", "xml"), ".svg": ("document", "svg"),
        ".css": ("source", "css"), ".scss": ("source", "scss"),
        ".sh": ("source", "shell"), ".bash": ("source", "shell"),
        ".ps1": ("source", "powershell"), ".bat": ("source", "windows-batch"),
        ".cmd": ("source", "windows-batch"), ".rs": ("source", "rust"),
        ".go": ("source", "go"), ".java": ("source", "java"),
        ".kt": ("source", "kotlin"), ".kts": ("source", "kotlin-script"),
        ".swift": ("source", "swift"), ".c": ("source", "c"),
        ".h": ("source", "c-header"), ".cpp": ("source", "cpp"),
        ".cs": ("source", "csharp"), ".rb": ("source", "ruby"),
        ".php": ("source", "php"), ".sql": ("source", "sql"),
        ".tex": ("document", "latex"), ".gradle": ("data", "gradle"),
        ".properties": ("data", "properties"), ".mhtml": ("document", "mhtml"),
        ".eml": ("document", "email"), ".pdf": ("document", "pdf"),
        ".zip": ("archive", "zip"), ".epub": ("archive", "epub"),
        ".png": ("image", "png"), ".jpg": ("image", "jpeg"),
        ".jpeg": ("image", "jpeg"), ".webp": ("image", "webp"),
    }
    if suffix in signatures:
        return signatures[suffix]
    if content.startswith(b"PK\x03\x04"):
        return "archive", "zip"
    if content.startswith(b"%PDF-"):
        return "document", "pdf"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image", "png"
    if b"<!DOCTYPE HTML" in content[:512].upper() or b"<html" in content[:512].lower():
        return "document", "html"
    return ("binary", "unknown") if b"\x00" in content[:4096] else ("text", "unknown")


def _python_metadata(text: str, metadata: dict[str, Any]) -> None:
    try:
        tree = ast.parse(text)
    except (SyntaxError, RecursionError, MemoryError) as exc:
        metadata["parse_status"] = "syntax_error"
        metadata["parse_error"] = f"{type(exc).__name__}:{getattr(exc, 'msg', str(exc))}"
        return

    imports: list[str] = []
    symbols: list[str] = []
    node_count = 0
    for node in ast.walk(tree):
        node_count += 1
        if node_count > MAX_AST_NODES:
            metadata["ast_truncated"] = True
            break
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append(node.name)

    metadata["parse_status"] = "parsed"
    metadata["ast_node_count"] = node_count
    metadata["imports"] = sorted(set(imports))[:200]
    metadata["symbols"] = symbols[:200]


def _javascript_metadata(text: str, metadata: dict[str, Any]) -> None:
    imports = re.findall(
        r"""(?m)^\s*import\s+(?:[^'"\n]*?\s+from\s+)?['"]([^'"]+)['"]""",
        text,
    )
    imports.extend(re.findall(r"""require\(\s*['"]([^'"]+)['"]\s*\)""", text))
    metadata["imports"] = sorted(set(imports))[:200]
    metadata["symbols"] = re.findall(
        r"(?m)^\s*(?:export\s+)?(?:async\s+)?(?:function|class)\s+([A-Za-z_$][\w$]*)",
        text,
    )[:200]
    metadata["parse_status"] = "lexical"


def _shell_metadata(text: str, metadata: dict[str, Any]) -> None:
    metadata["source_paths"] = re.findall(
        r"(?m)^\s*(?:source|\.)\s+['\"]?([^\s'\"]+)", text
    )[:200]
    packages = re.findall(
        r"(?m)^\s*(?:pkg|apt(?:-get)?|npm|pip|brew)\s+install\s+(.+)$", text
    )
    metadata["dependency_hints"] = [item.strip() for item in packages[:100]]
    metadata["parse_status"] = "lexical"


def normalize(
    path: str,
    content: bytes,
    provenance: dict[str, Any] | None = None,
) -> ArtifactEnvelope:
    if not path.strip():
        raise ValueError("source path is required")
    if not isinstance(content, bytes):
        raise TypeError("content must be bytes")

    digest = sha256(content).hexdigest()
    kind, language = detect_format(path, content)
    text = content[:MAX_PARSE_BYTES].decode("utf-8", errors="replace")
    metadata: dict[str, Any] = {
        "kind": kind,
        "line_count": text.count("\n") + 1,
        "parser_id": PARSER_ID,
        "parser_version": PARSER_VERSION,
        "parse_status": "skipped_size_limit" if len(content) > MAX_PARSE_BYTES else "detected_only",
    }

    if len(content) <= MAX_PARSE_BYTES:
        if language == "python":
            _python_metadata(text, metadata)
        elif language in {"javascript", "typescript", "javascript-react", "typescript-react"}:
            _javascript_metadata(text, metadata)
        elif language == "shell":
            _shell_metadata(text, metadata)
        elif language == "json":
            try:
                parsed = json.loads(text)
                metadata["parse_status"] = "parsed"
                metadata["top_level_type"] = type(parsed).__name__
                if isinstance(parsed, dict):
                    metadata["top_level_keys"] = sorted(map(str, parsed.keys()))[:100]
            except json.JSONDecodeError as exc:
                metadata["parse_status"] = "syntax_error"
                metadata["parse_error"] = f"JSON:{exc.msg}@{exc.lineno}:{exc.colno}"
        elif language == "markdown":
            metadata["parse_status"] = "lexical"
            metadata["headings"] = re.findall(r"(?m)^#{1,6}\s+(.+)$", text)[:100]
        elif language == "html":
            metadata["parse_status"] = "lexical"
            title_match = re.search(r"(?is)<title[^>]*>(.*?)</title>", text)
            metadata["title"] = title_match.group(1).strip() if title_match else None
            metadata["script_count"] = len(re.findall(r"(?is)<script\b", text))
            metadata["listener_token_count"] = len(
                re.findall(r"(?i)data-artifact-listener\s*=", text)
            )
            metadata["strong_tag_count"] = len(re.findall(r"(?i)<strong\b", text))
        elif language == "yaml":
            metadata["parse_status"] = "lexical"
            metadata["top_level_keys"] = re.findall(r"(?m)^([A-Za-z0-9_.-]+):\s*(?:#.*)?$", text)[:100]

    source = dict(provenance or {})
    evidence_state = str(source.get("evidence_state", "UNKNOWN"))
    artifact_id = sha256((path + "\0" + digest).encode("utf-8")).hexdigest()[:24]
    return ArtifactEnvelope(
        artifact_id=artifact_id,
        source_path=path,
        sha256=digest,
        format=kind,
        language=language,
        byte_length=len(content),
        metadata=metadata,
        provenance=source,
        evidence_state=evidence_state,
    )


def to_dict(envelope: ArtifactEnvelope) -> dict[str, Any]:
    return asdict(envelope)
