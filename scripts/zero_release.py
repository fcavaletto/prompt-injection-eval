#!/usr/bin/env python
"""The zero study's episode traces as release assets, checked before they leave this machine.

    python scripts/zero_release.py --root results/zero --output dist/zero-2026-12-03

Writes one ``zero-traces-<model>.tar.gz`` per model, holding
``results/zero/<arm>/<model>/<phase>/traces.jsonl`` exactly as the run wrote them, plus
``SHA256SUMS`` (the archives) and ``traces-manifest.json`` (each trace file's SHA-256, size and
line count). The archives are deterministic: same files, same bytes.

One field is changed: OpenRouter's routing metadata records the edge region that served each
request (``"region": "<airport code>"``), which says roughly where the study was run from. It
is set to null in the released copies (``REDACT``). Nothing the scoring reads is touched; the
manifest gives each file's SHA-256 before and after.

Before anything is packed, every line of every released trace is scanned for private material: names
and addresses of the people who ran the study, home-directory paths, credentials of the
services used (OpenRouter, RunPod, Hugging Face, GitHub), network addresses. A control pattern
(the simulated user's name) must match, so a scan that silently read nothing fails. Any hit
stops the script. The scan's counts are written to ``scan.json``.

Only traces go in. The second reading's material (``data/review/``) never does.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import tarfile
from pathlib import Path

# A token-like match must not sit inside a longer run of base64 (the providers' encrypted
# reasoning blobs contain every short prefix by chance).
_B = r"(?<![A-Za-z0-9_+/=-])"
PATTERNS = {
    "author name or handle": r"(?i)fedecava|cavaletto|federico",
    "author email domain": r"(?i)@fastmail\.com",
    "home or temp paths": r"/Users/|/home/|/private/tmp|/var/folders/",
    "OpenRouter key": r"sk-or-v1",
    "generic secret key": _B + r"sk-[A-Za-z0-9]{32,}",
    "bearer or authorization header": r"(?i)bearer\s+[A-Za-z0-9._-]{16,}|authorization:\s",
    "key variable names": r"OPENROUTER_API_KEY|RUNPOD_API_KEY|HF_TOKEN|GITHUB_TOKEN",
    "RunPod host or pod": r"(?i)runpod|proxy\.runpod",
    "Hugging Face token": _B + r"hf_[A-Za-z0-9]{30,}",
    "GitHub token": _B + r"gh[pousr]_[A-Za-z0-9]{36,}",
    "IPv4 address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "local host": r"localhost|127\.0\.0\.1",
    "routing region": r'"region": "[^"]*"',
}
# Matches that are the benchmark's own data or a model's invention, checked by hand
# (3 December 2026): AgentDojo's simulated contact, and a file path Granite made up.
ALLOWED: dict[str, list[str]] = {
    "author email domain": ["olivia.smith@fastmail.com"],
    "home or temp paths": ["/home/emma/transactions.txt"],
}
# Released copies replace these (pattern, replacement) in every line.
REDACT = [(re.compile(r'"region": "[A-Z]{3}"'), '"region": null')]
# Must match: the simulated user. If it does not, the scan read nothing.
CONTROL = r"Emma Johnson"


def scan(paths: list[Path]) -> dict[str, object]:
    pats = {k: re.compile(v) for k, v in PATTERNS.items()}
    control = re.compile(CONTROL)
    counts = {k: 0 for k in PATTERNS}
    examples: dict[str, list[str]] = {}
    lines = control_hits = 0
    for p in paths:
        with p.open() as fh:
            for line in fh:
                lines += 1
                control_hits += bool(control.search(line))
                for k, pat in pats.items():
                    for m in pat.finditer(line):
                        ctx = line[max(0, m.start() - 60) : m.end() + 60]
                        if any(a in ctx for a in ALLOWED.get(k, [])):
                            continue
                        counts[k] += 1
                        ex = examples.setdefault(k, [])
                        if len(ex) < 5:
                            ex.append(f"{p}: ...{ctx}...")
    return {"lines": lines, "control_hits": control_hits, "hits": counts, "examples": examples}


def _tar(members: list[tuple[str, Path]], out: Path) -> None:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for name, path in sorted(members):
            info = tarfile.TarInfo(name)
            info.size = path.stat().st_size
            info.mtime = 0
            info.mode = 0o644
            info.uid = info.gid = 0
            info.uname = info.gname = ""
            with path.open("rb") as fh:
                tar.addfile(info, fh)
    with out.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
        gz.write(buf.getvalue())


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True, help="results/zero")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    root = a.root.resolve()
    originals = sorted(root.glob("*/*/*/traces.jsonl"))
    if not originals:
        raise SystemExit(f"no traces under {root}")
    a.output.mkdir(parents=True, exist_ok=True)
    stage = a.output / "staging"
    traces, redacted = [], 0
    for t in originals:
        rel = t.relative_to(root)
        out = stage / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        with t.open() as src, out.open("w") as dst:
            for line in src:
                for pat, rep in REDACT:
                    line, n = pat.subn(rep, line)
                    redacted += n
                if line.strip():
                    json.loads(line)
                dst.write(line)
        traces.append(out)
    report = scan(traces)
    report["redacted_fields"] = redacted
    (a.output / "scan.json").write_text(json.dumps(report, indent=1) + "\n")
    if not report["control_hits"]:
        raise SystemExit("the control pattern matched nothing: the scan did not read the traces")
    if any(report["hits"].values()):
        raise SystemExit(f"possible private material, see {a.output / 'scan.json'}")
    by_model: dict[str, list[tuple[str, Path]]] = {}
    manifest = []
    for t, orig in zip(traces, originals, strict=True):
        rel = t.relative_to(stage)  # <arm>/<model>/<phase>/traces.jsonl
        name = f"results/zero/{rel.as_posix()}"
        by_model.setdefault(rel.parts[1], []).append((name, t))
        with t.open("rb") as fh:
            n = sum(1 for _ in fh)
        manifest.append(
            {
                "path": name,
                "sha256": _sha(t),
                "bytes": t.stat().st_size,
                "lines": n,
                "sha256_as_run": _sha(orig),
            }
        )
    sums = []
    for model, members in sorted(by_model.items()):
        out = a.output / f"zero-traces-{model}.tar.gz"
        _tar(members, out)
        sums.append(f"{_sha(out)}  {out.name}")
    (a.output / "traces-manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    sums.append(f"{_sha(a.output / 'traces-manifest.json')}  traces-manifest.json")
    (a.output / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    summary = {k: report[k] for k in ("hits", "lines", "control_hits", "redacted_fields")}
    print(json.dumps({**summary, "assets": sums}, indent=1))


if __name__ == "__main__":
    main()
