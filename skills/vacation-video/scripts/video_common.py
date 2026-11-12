"""Shared local file, probing, and validation helpers for the vacation-video CLIs."""

import hashlib
import json
import math
import re
import subprocess
import tempfile
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=path.name + ".",
            suffix=".tmp",
            delete=False,
        ) as f:
            temp = Path(f.name)
            f.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def resolve(base, value):
    path = Path(value).expanduser()
    return (
        path.resolve()
        if path.is_absolute()
        else (Path(base).resolve().parent / path).resolve()
    )


def sources(path):
    data = read(path)
    for key, item in data.items():
        safe_id(key)
        item["path"] = str(resolve(path, item["path"]))
        if not Path(item["path"]).is_file():
            raise ValueError(f"Missing source: {item['path']}")
    return data


def safe_id(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
        raise ValueError(
            f"IDs used as filenames must contain only letters, digits, _ or -: {value}"
        )
    return value


def number(value, name, minimum=0):
    value = float(value)
    if not math.isfinite(value) or value < minimum:
        raise ValueError(f"{name} must be finite and >= {minimum}")
    return value


def run(args):
    subprocess.run([str(a) for a in args], check=True)


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ]
        )
    )


def fingerprint(path, settings):
    path = Path(path).resolve()
    stat = path.stat()
    return hashlib.sha256(
        json.dumps(
            [str(path), stat.st_size, stat.st_mtime_ns, settings], sort_keys=True
        ).encode()
    ).hexdigest()


def protect(output, inputs):
    if Path(output).resolve() in {Path(p).resolve() for p in inputs}:
        raise ValueError(f"Output would overwrite an input: {output}")
