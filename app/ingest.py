"""Markdown -> chunks. Splits by ## section (and ### subsection), keeps team/date/version metadata."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import config

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n(.*)\Z", re.S)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)  # strip hidden HTML comments (cheap injection defence)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    section: str
    subsection: str
    text: str

    def embed_text(self) -> str:
        path = " > ".join(x for x in (self.title, self.section, self.subsection) if x)
        return f"{path}\n{self.text}"

    def citation(self) -> str:
        c = f"{self.title} — {self.section}"
        return f"{c} > {self.subsection}" if self.subsection else c


def _split(body: str) -> list[tuple[str, str, str]]:
    h2 = h3 = ""
    buf: list[str] = []
    out: list[tuple[str, str, str]] = []

    def flush():
        t = "\n".join(buf).strip()
        if t:
            out.append((h2, h3, t))
        buf.clear()

    for line in body.splitlines():
        if line.startswith("### "):
            flush()
            h3 = line[4:].strip()
        elif line.startswith("## "):
            flush()
            h2, h3 = line[3:].strip(), ""
        elif line.startswith("# "):
            continue
        else:
            buf.append(line)
    flush()
    return out


def parse_doc(path: Path, mode: str) -> tuple[dict, list[Chunk]]:
    raw = path.read_text(encoding="utf-8")
    m = FM_RE.match(raw)
    if not m:
        raise ValueError(f"{path}: missing front matter")
    meta = yaml.safe_load(m.group(1)) or {}
    for key in ("title", "doc_id", "team", "date", "version"):
        if key not in meta:
            raise ValueError(f"{path}: front matter missing '{key}'")
    body = COMMENT_RE.sub("", m.group(2))
    parts = _split(body)

    if mode == "section":  # merge ### parts into their ## chapter
        merged: dict[str, list[str]] = {}
        for h2, h3, t in parts:
            merged.setdefault(h2 or "Overview", []).append(f"{h3}\n{t}" if h3 else t)
        parts = [(h2, "", "\n\n".join(ts)) for h2, ts in merged.items()]

    base = dict(
        doc_id=str(meta["doc_id"]),
        title=str(meta["title"]),
        team=str(meta["team"]).lower(),
        date=str(meta["date"]),
        version=str(meta["version"]),
    )
    chunks = [
        Chunk(chunk_id=f"{base['doc_id']}:{i}", section=h2 or "Overview", subsection=h3, text=t, **base)
        for i, (h2, h3, t) in enumerate(parts)
    ]
    return meta, chunks


def _vkey(meta: dict):
    return (tuple(int(x) for x in re.findall(r"\d+", str(meta["version"]))), str(meta["date"]))


def load_chunks(data_dir: Path | None = None, mode: str | None = None) -> list[Chunk]:
    """Parse every .md file; for docs sharing a doc_id keep only the latest version."""
    data_dir, mode = data_dir or config.DATA_DIR, mode or config.CHUNK_MODE
    latest: dict[str, tuple[tuple, list[Chunk]]] = {}
    for p in sorted(data_dir.rglob("*.md")):
        meta, chunks = parse_doc(p, mode)
        k = _vkey(meta)
        cur = latest.get(str(meta["doc_id"]))
        if cur is None or k > cur[0]:
            latest[str(meta["doc_id"])] = (k, chunks)
    return [c for _, chunks in latest.values() for c in chunks]
