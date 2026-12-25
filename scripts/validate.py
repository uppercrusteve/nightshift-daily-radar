#!/usr/bin/env python3
"""Offline structural validator for the Nightshift Daily Radar repository.

Pure standard library, no network access, no crawling and no scoring. It only checks
that the committed text artifacts are structurally consistent and safe to publish:

  * digests/<date>.md and data/<date>.json exist in matching pairs, dated YYYY-MM-DD;
  * digest title, required disclosures, count lines, table shapes, ranks and links;
  * data schema, count invariants, pick ordering, canonical GitHub links and tier fill;
  * README badge, latest-issue heading, Top picks, newest-first history table covering
    every issue, required cadence / methodology / disclaimer text and links;
  * no local absolute paths, token / credential shapes, credential URLs or e-mails in
    README.md, digests/ and data/.

Usage: python scripts/validate.py [--root REPO_ROOT]
Exit code 0 when clean, 1 when any error is found.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

DATA_SCHEMA = "nightshift-daily-radar/1"
MAX_A = 20
MIN_PICKS = 10
MAX_B_FILL = 10

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REPO_FULL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
GITHUB_REPO_URL_RE = re.compile(
    r"^https://github\.com/([A-Za-z0-9][A-Za-z0-9_.-]{0,99})/([A-Za-z0-9][A-Za-z0-9_.-]{0,99})/?$"
)
LINK_TARGET_RE = re.compile(r"(?<!\\)\]\(([^()\s]+)\)")
SIGNAL_RE = re.compile(r"^[a-z0-9<>=_.\-]{1,32}$")
LICENSE_RE = re.compile(r"^[a-z0-9.+-]{1,30}$")
TAG_RE = re.compile(r"^[0-9A-Za-z\u4e00-\u9fff+#._≤×\- ]{1,24}$")
LANGUAGE_RE = re.compile(r"^[A-Za-z0-9+#. ,\-]{0,40}$")
GENERATED_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")

PICK_HEADER = ["#", "仓库", "★", "License", "分数", "描述摘要", "Tags"]

FORBIDDEN = [
    ("windows-absolute-path", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/][^\s\"'<>|]*")),
    ("unc-path", re.compile(r"\\\\[A-Za-z0-9._-]+\\[^\s\"'<>|]+")),
    ("posix-home-path", re.compile(r"(?<![A-Za-z0-9_.-])/(?:home|Users|root|mnt)/[^\s\"'<>|)]+")),
    ("file-url", re.compile(r"(?i)\bfile://")),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{16,}|github_pat_[A-Za-z0-9_]{16,})")),
    ("api-key-shape", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,})\b")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("auth-header", re.compile(r"(?i)\b(?:authorization\s*[:=]\s*(?:basic|bearer|token)\s+\S+|bearer\s+[A-Za-z0-9._~+/=-]{12,})")),
    ("credential-url", re.compile(r"https?://[^/\s:@]+:[^/\s@]+@")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    # Only flag script/data URI shapes inside link or HTML-attribute contexts, so ordinary
    # prose such as "JavaScript: The Good Parts" in an upstream description is not rejected.
    ("script-url-scheme", re.compile(r"(?i)(?:(?<!\\)\]\(\s*(?:javascript|vbscript|data):|(?:href|src)\s*=\s*[\"']?\s*(?:javascript|vbscript|data):)")),
]


# --------------------------------------------------------------------------- basic helpers

def _valid_date(value: str) -> bool:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return False
    try:
        _dt.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def scan_forbidden(label: str, text: str, errors: list[str], *, skip: tuple[str, ...] = ()) -> None:
    for name, rx in FORBIDDEN:
        if name in skip:
            continue
        match = rx.search(text)
        if match:
            snippet = match.group(0).replace("\n", " ")[:60]
            errors.append(f"{label}: forbidden {name} shape found: {snippet!r}")


def split_table_row(line: str) -> list[str]:
    """Split a Markdown table row on unescaped pipes; '\\|' stays inside the cell."""
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    cells: list[str] = []
    buf: list[str] = []
    escaped = False
    for ch in stripped:
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            buf.append(ch)
            escaped = True
        elif ch == "|":
            cells.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    cells.append("".join(buf).strip())
    # A well-formed row starts and ends with an unescaped pipe: the trailing split cell is empty.
    if cells and cells[-1] == "":
        cells.pop()
    return cells


def extract_tables(text: str) -> list[dict[str, Any]]:
    """Return contiguous Markdown table blocks with parsed cells and raw pipe counts."""
    tables: list[dict[str, Any]] = []
    lines = text.split("\n")
    i = 0
    while i < len(lines):
        if not lines[i].lstrip().startswith("|"):
            i += 1
            continue
        start = i
        block: list[str] = []
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            block.append(lines[i])
            i += 1
        tables.append({
            "start": start,
            "lines": block,
            "cells": [split_table_row(line) for line in block],
        })
    return tables


def _is_separator(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def _slice_section(text: str, heading_prefix: str) -> str | None:
    lines = text.split("\n")
    start = None
    for idx, line in enumerate(lines):
        if line.startswith(heading_prefix):
            start = idx + 1
            break
    if start is None:
        return None
    end = len(lines)
    for idx in range(start, len(lines)):
        if lines[idx].startswith("## "):
            end = idx
            break
    return "\n".join(lines[start:end])


def _check_links(label: str, text: str, *, root: Path | None, errors: list[str]) -> None:
    for target in LINK_TARGET_RE.findall(text):
        if target.startswith("https://"):
            if not target.startswith("https://github.com/"):
                errors.append(f"{label}: external link must point to github.com: {target}")
            continue
        if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
            errors.append(f"{label}: unsupported link scheme: {target}")
            continue
        if target.startswith("/") or "\\" in target:
            errors.append(f"{label}: local link must be relative POSIX path: {target}")
            continue
        if root is not None:
            rel = target.split("#", 1)[0].split("?", 1)[0]
            if not rel:
                continue
            candidate = (root / rel).resolve()
            try:
                candidate.relative_to(root.resolve())
            except ValueError:
                errors.append(f"{label}: relative link escapes repository: {target}")
                continue
            if not candidate.is_file():
                errors.append(f"{label}: relative link target does not exist: {target}")


# --------------------------------------------------------------------------- data validation

def _check_pick(label: str, pick: Any, index: int, expected_tier: str, errors: list[str]) -> None:
    if not isinstance(pick, dict):
        errors.append(f"{label}: pick #{index} is not an object")
        return
    rank = pick.get("rank")
    if isinstance(rank, bool) or rank != index:
        errors.append(f"{label}: pick #{index} has wrong rank {rank!r}")
    if pick.get("tier") != expected_tier:
        errors.append(f"{label}: pick #{index} tier must be {expected_tier}, got {pick.get('tier')!r}")
    full_name = pick.get("fullName")
    if not isinstance(full_name, str) or not REPO_FULL_RE.fullmatch(full_name):
        errors.append(f"{label}: pick #{index} has invalid fullName {full_name!r}")
        return
    url = pick.get("url")
    if url != f"https://github.com/{full_name}":
        errors.append(f"{label}: pick #{index} url is not the canonical GitHub URL for {full_name}")
    stars = pick.get("stars")
    if isinstance(stars, bool) or not isinstance(stars, int) or stars < 0:
        errors.append(f"{label}: pick #{index} stars must be a non-negative int")
    score = pick.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(float(score)):
        errors.append(f"{label}: pick #{index} score must be a finite number")
    lic = pick.get("license")
    if not isinstance(lic, str) or not LICENSE_RE.fullmatch(lic):
        errors.append(f"{label}: pick #{index} license has invalid value {lic!r}")
    desc = pick.get("description")
    if not isinstance(desc, str):
        errors.append(f"{label}: pick #{index} description must be a string")
    elif any(ord(ch) < 32 or ord(ch) == 127 for ch in desc):
        errors.append(f"{label}: pick #{index} description contains control characters")
    lang = pick.get("language", "")
    if not isinstance(lang, str) or not LANGUAGE_RE.fullmatch(lang):
        errors.append(f"{label}: pick #{index} language has invalid value {lang!r}")
    tags = pick.get("tags")
    if not isinstance(tags, list) or not tags or len(tags) > 7:
        errors.append(f"{label}: pick #{index} tags must be a list of 1..7 strings")
    else:
        for tag in tags:
            if not isinstance(tag, str) or not TAG_RE.fullmatch(tag):
                errors.append(f"{label}: pick #{index} has unsafe tag {tag!r}")
    signals = pick.get("signals")
    if not isinstance(signals, list) or len(signals) > 16:
        errors.append(f"{label}: pick #{index} signals must be a list (max 16)")
    else:
        for signal in signals:
            if not isinstance(signal, str) or not SIGNAL_RE.fullmatch(signal):
                errors.append(f"{label}: pick #{index} has unsafe signal {signal!r}")


def validate_data(label: str, date: str, data: Any, errors: list[str]) -> None:
    if not isinstance(data, dict):
        errors.append(f"{label}: top-level JSON must be an object")
        return
    if data.get("schema") != DATA_SCHEMA:
        errors.append(f"{label}: schema must be {DATA_SCHEMA!r}")
    if data.get("date") != date:
        errors.append(f"{label}: date field must equal filename date {date}")
    generated_at = data.get("generatedAt")
    if generated_at is not None and (not isinstance(generated_at, str) or not GENERATED_AT_RE.fullmatch(generated_at)):
        errors.append(f"{label}: generatedAt has invalid format")
    collected = data.get("collected")
    if isinstance(collected, bool) or not isinstance(collected, int) or collected <= 0:
        errors.append(f"{label}: collected must be a positive int")
        collected = None
    raw_count = data.get("rawCount")
    if raw_count is not None and (isinstance(raw_count, bool) or not isinstance(raw_count, int) or raw_count < 0):
        errors.append(f"{label}: rawCount must be null or a non-negative int")
    counts = data.get("counts")
    if not isinstance(counts, dict) or set(counts.keys()) != {"A", "B", "C"}:
        errors.append(f"{label}: counts must have exactly A/B/C")
        return
    for tier in ("A", "B", "C"):
        value = counts.get(tier)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            errors.append(f"{label}: counts.{tier} must be a non-negative int")
            return
    if collected is not None and sum(counts.values()) != collected:
        errors.append(f"{label}: counts {counts} do not sum to collected {collected}")
    top_a = data.get("topA")
    top_b = data.get("topB")
    if not isinstance(top_a, list) or not isinstance(top_b, list):
        errors.append(f"{label}: topA and topB must be lists")
        return
    if len(top_a) != min(counts["A"], MAX_A):
        errors.append(f"{label}: topA length {len(top_a)} != min(counts.A={counts['A']}, {MAX_A})")
    expected_b = min(MIN_PICKS - len(top_a), counts["B"], MAX_B_FILL) if len(top_a) < MIN_PICKS else 0
    if len(top_b) != max(0, expected_b):
        errors.append(f"{label}: topB length {len(top_b)} != expected fill {max(0, expected_b)}")
    for index, pick in enumerate(top_a, 1):
        _check_pick(label + " topA", pick, index, "A", errors)
    for index, pick in enumerate(top_b, 1):
        _check_pick(label + " topB", pick, index, "B", errors)
    for name, picks in (("topA", top_a), ("topB", top_b)):
        scores = [p.get("score") for p in picks if isinstance(p, dict) and isinstance(p.get("score"), (int, float))]
        if any(scores[i] < scores[i + 1] for i in range(len(scores) - 1)):
            errors.append(f"{label}: {name} scores are not in descending order")
    delivered = data.get("delivered")
    if not isinstance(delivered, list):
        errors.append(f"{label}: delivered must be a list")
    else:
        for item in delivered:
            if not isinstance(item, dict):
                errors.append(f"{label}: delivered entries must be objects")
                continue
            name = item.get("name")
            url = item.get("url")
            if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", name):
                errors.append(f"{label}: delivered name is invalid: {name!r}")
            if not isinstance(url, str) or not GITHUB_REPO_URL_RE.fullmatch(url):
                errors.append(f"{label}: delivered url is invalid: {url!r}")


# --------------------------------------------------------------------------- digest validation

def _table_shape(label: str, table: dict[str, Any], errors: list[str], where: str) -> bool:
    cells = table["cells"]
    if len(cells) < 3:
        errors.append(f"{label}: {where} table needs a header, separator and at least one row")
        return False
    width = len(cells[0])
    if not _is_separator(cells[1]) or len(cells[1]) != width:
        errors.append(f"{label}: {where} table separator row is malformed")
    ok = True
    for row in cells[2:]:
        if len(row) != width:
            errors.append(f"{label}: {where} table row has {len(row)} cells, expected {width} (unescaped pipe or broken cell?)")
            ok = False
    return ok


def validate_digest(label: str, date: str, text: str, data: dict[str, Any] | None, errors: list[str]) -> None:
    if not text.endswith("\n"):
        errors.append(f"{label}: file must end with a newline")
    if "\r" in text:
        errors.append(f"{label}: file must use LF line endings")
    if not text.startswith(f"# Nightshift Daily Radar · {date}\n"):
        errors.append(f"{label}: title line must be '# Nightshift Daily Radar · {date}'")
    for required in (
        "## 概览", "## 今日夜班独立交付", "## 评分口径与免责声明",
        "启发式", "不是推荐", "不构成推荐", "可能过期",
    ):
        if required not in text:
            errors.append(f"{label}: missing required text: {required!r}")
    scan_forbidden(label, text, errors)
    _check_links(label, text, root=None, errors=errors)

    m_total = re.search(r"^- 采集条目：(\d+)\s*$", text, re.M)
    m_counts = re.search(r"^- 分层计数：A (\d+) · B (\d+) · C (\d+)\s*$", text, re.M)
    if not m_total or not m_counts:
        errors.append(f"{label}: missing collected/counts summary lines")
    else:
        total = int(m_total.group(1))
        counts = {"A": int(m_counts.group(1)), "B": int(m_counts.group(2)), "C": int(m_counts.group(3))}
        if total != sum(counts.values()):
            errors.append(f"{label}: counts {counts} do not sum to collected {total}")
        if data is not None:
            if data.get("collected") != total:
                errors.append(f"{label}: collected {total} disagrees with data file {data.get('collected')}")
            if data.get("counts") != counts:
                errors.append(f"{label}: counts {counts} disagree with data file {data.get('counts')}")

    tables = extract_tables(text)
    # every contiguous markdown table block must be well formed
    for table in tables:
        cells = table["cells"]
        width = len(cells[0])
        if len(cells) < 2 or not _is_separator(cells[1]):
            errors.append(f"{label}: table at line {table['start'] + 1} has no valid separator row")
            continue
        for row in cells:
            if len(row) != width:
                errors.append(f"{label}: table at line {table['start'] + 1} has a row with {len(row)} cells, expected {width}")

    # Top A / Top B pick tables must match the data file row by row.
    for section_prefix, name, tier in (("## Top A", "topA", "A"), ("## Top B", "topB", "B")):
        section = _slice_section(text, section_prefix)
        if section is None:
            if name == "topA":
                errors.append(f"{label}: missing section {section_prefix}")
            continue
        picks = data.get(name, []) if isinstance(data, dict) else []
        if not picks:
            continue
        section_tables = extract_tables(section)
        if not section_tables:
            errors.append(f"{label}: section {section_prefix} has no table")
            continue
        table = section_tables[0]
        if table["cells"][0] != PICK_HEADER:
            errors.append(f"{label}: section {section_prefix} table header mismatch: {table['cells'][0]!r}")
            continue
        if len(table["cells"]) < 2 or not _is_separator(table["cells"][1]):
            errors.append(f"{label}: section {section_prefix} table separator is malformed")
            continue
        rows = table["cells"][2:]
        if len(rows) != len(picks):
            errors.append(f"{label}: section {section_prefix} has {len(rows)} rows, data has {len(picks)} picks")
            continue
        for expected_rank, (row, pick) in enumerate(zip(rows, picks), 1):
            if len(row) != len(PICK_HEADER):
                errors.append(f"{label}: {section_prefix} row {expected_rank} is malformed")
                continue
            if row[0] != str(expected_rank):
                errors.append(f"{label}: {section_prefix} row rank {row[0]!r} != {expected_rank}")
            expected_url = pick.get("url")
            if not isinstance(expected_url, str) or f"]({expected_url})" not in row[1]:
                errors.append(f"{label}: {section_prefix} row {expected_rank} repo link does not match data url {expected_url!r}")
            if row[3] != pick.get("license"):
                errors.append(f"{label}: {section_prefix} row {expected_rank} license mismatch")
            if row[4] != f"{float(pick.get('score', 0.0)):.1f}":
                errors.append(f"{label}: {section_prefix} row {expected_rank} score mismatch")
            if row[2] != f"{int(pick.get('stars', 0)):,}":
                errors.append(f"{label}: {section_prefix} row {expected_rank} stars mismatch")


# --------------------------------------------------------------------------- README validation

def validate_readme(root: Path, dates: list[str], issues: dict[str, dict[str, Any]], errors: list[str]) -> None:
    label = "README.md"
    path = root / "README.md"
    if not path.is_file():
        errors.append(f"{label}: file is missing")
        return
    text = _read_text(path)
    if "\r" in text:
        errors.append(f"{label}: file must use LF line endings")
    if not text.startswith("# Nightshift Daily Radar\n"):
        errors.append(f"{label}: missing title")
    scan_forbidden(label, text, errors)
    _check_links(label, text, root=root, errors=errors)
    latest = max(dates) if dates else None
    required = [
        "actions/workflows/validate.yml/badge.svg",
        "### Top picks",
        "## 历史每日目录",
        "**01:15**",
        "**02:45**",
        "启发式",
        "不是推荐",
        "可能过期",
        "不构成推荐",
        "MIT License",
        "非官方",
        "github.com/uppercrusteve/nightshift-daily-radar/actions/workflows/validate.yml",
    ]
    for item in required:
        if item not in text:
            errors.append(f"{label}: missing required text: {item!r}")
    if latest is not None and f"## 最新一期：{latest}" not in text:
        errors.append(f"{label}: missing latest-issue heading '## 最新一期：{latest}'")
    if latest is not None and f"[digests/{latest}.md](digests/{latest}.md)" not in text:
        errors.append(f"{label}: latest digest link is missing")
    if latest is not None and f"[data/{latest}.json](data/{latest}.json)" not in text:
        errors.append(f"{label}: latest data link is missing")

    # history table: newest first and covering every issue exactly once
    section = _slice_section(text, "## 历史每日目录")
    if section is None:
        errors.append(f"{label}: history section is missing")
        return
    tables = extract_tables(section)
    if not tables:
        errors.append(f"{label}: history table is missing")
        return
    table = tables[0]
    if len(table["cells"]) < 3 or not _is_separator(table["cells"][1]):
        errors.append(f"{label}: history table is malformed")
        return
    header = table["cells"][0]
    for col in ("日期", "采集", "A", "B", "C", "最高分", "榜首"):
        if col not in header:
            errors.append(f"{label}: history table missing column {col!r}")
    history_dates: list[str] = []
    for row in table["cells"][2:]:
        if len(row) != len(header):
            errors.append(f"{label}: history row has {len(row)} cells, expected {len(header)}")
            continue
        match = re.fullmatch(r"\[(\d{4}-\d{2}-\d{2})\]\(digests/(\d{4}-\d{2}-\d{2})\.md\)", row[0])
        if not match or match.group(1) != match.group(2):
            errors.append(f"{label}: bad history date cell {row[0]!r}")
            continue
        day = match.group(1)
        history_dates.append(day)
        issue = issues.get(day)
        if issue is not None:
            c = issue.get("counts", {})
            expected_nums = [str(issue.get("collected", "")), str(c.get("A", "")), str(c.get("B", "")), str(c.get("C", ""))]
            if row[1:5] != expected_nums:
                errors.append(f"{label}: history counts for {day} are {row[1:5]}, data says {expected_nums}")
    if history_dates != sorted(history_dates, reverse=True):
        errors.append(f"{label}: history table is not newest-first")
    if sorted(history_dates) != sorted(dates):
        errors.append(f"{label}: history dates {history_dates} do not match data dates {dates}")
    if len(set(history_dates)) != len(history_dates):
        errors.append(f"{label}: history table contains duplicate dates")

    # latest issue's first pick must be visible in README
    if latest is not None and latest in issues:
        issue = issues[latest]
        picks = list(issue.get("topA", [])) + list(issue.get("topB", []))
        if picks:
            lead_url = picks[0].get("url")
            if not isinstance(lead_url, str) or f"]({lead_url})" not in text:
                errors.append(f"{label}: latest issue's top pick link is missing from README")


# --------------------------------------------------------------------------- entry point

def validate_repo(root: Path) -> tuple[list[str], str]:
    """Return (errors, summary)."""
    root = Path(root)
    errors: list[str] = []
    digests_dir = root / "digests"
    data_dir = root / "data"
    digests: dict[str, str] = {}
    data_files: dict[str, Any] = {}
    data_texts: dict[str, str] = {}

    for directory, suffix in ((digests_dir, ".md"), (data_dir, ".json")):
        if not directory.is_dir():
            errors.append(f"missing directory: {directory.relative_to(root).as_posix()}/")
            continue
        for path in sorted(directory.iterdir()):
            if path.is_dir() or path.name.startswith("."):
                continue
            if not path.name.endswith(suffix):
                errors.append(f"unexpected file in {directory.relative_to(root).as_posix()}/: {path.name}")
                continue
            stem = path.name[: -len(suffix)]
            if not _valid_date(stem):
                errors.append(f"invalid issue filename: {path.name}")
                continue
            raw = _read_text(path)
            if directory == digests_dir:
                digests[stem] = raw
            else:
                data_texts[stem] = raw
                try:
                    data_files[stem] = json.loads(raw)
                except ValueError as exc:
                    errors.append(f"data/{path.name}: invalid JSON ({exc})")

    if not digests and not data_files:
        errors.append("no issues found: at least one digests/<date>.md + data/<date>.json pair is required")
    dates = sorted(set(digests) | set(data_files))
    if sorted(digests) != sorted(data_files):
        errors.append(f"digests dates {sorted(digests)} != data dates {sorted(data_files)}")

    issues: dict[str, dict[str, Any]] = {}
    for date in dates:
        d_label = f"digests/{date}.md"
        j_label = f"data/{date}.json"
        text = digests.get(date)
        data = data_files.get(date)
        if text is not None:
            scan_forbidden(d_label, text, errors)
        if date in data_texts:
            # data/*.json holds plain-text descriptions, not rendered Markdown: a literal
            # "[x](javascript:...)" inside a JSON string is inert data, while README/digests
            # are still checked for script-URL shapes after Markdown escaping.
            scan_forbidden(j_label, data_texts[date], errors, skip=("script-url-scheme",))
        if data is not None:
            validate_data(j_label, date, data, errors)
            if isinstance(data, dict):
                issues[date] = data
        if text is not None:
            validate_digest(d_label, date, text, data if isinstance(data, dict) else None, errors)

    validate_readme(root, dates, issues, errors)
    latest = max(dates) if dates else "none"
    return errors, f"{len(dates)} issues, latest {latest}, digests={len(digests)}, data={len(data_files)}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Nightshift Daily Radar digests, data and README (offline).")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="repository root")
    args = parser.parse_args(argv)
    errors, summary = validate_repo(Path(args.root))
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"validate FAILED: {len(errors)} error(s); {summary}", file=sys.stderr)
        return 1
    print(f"validate OK: {summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
