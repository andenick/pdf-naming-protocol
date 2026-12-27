"""Dry-run planner for single, reviewed title-page readings. Never renames files.

Input is an iterable of Reading objects with one row for each file, including
out-of-scope names. Supply authors as already extracted surnames or institutions.
Original spelling, language, sentence case and any years need human review.
"""
from dataclasses import dataclass
from collections import defaultdict
import csv
from pathlib import Path
import re
import unicodedata


@dataclass(frozen=True)
class Reading:
    old_name: str
    authors: tuple[str, ...]
    title: str
    year: str = "nd"
    language: str = "en"
    confidence: str = "high"


COLUMNS = "old_name new_name md5 size_bytes year author title language confidence decision action timestamp".split()


def key(name):
    return unicodedata.normalize("NFC", name).rstrip(" .").casefold()


def clean(text):
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", text)
    text = re.sub(r"[-_]{2,}", " ", text)
    return " ".join(text.split()).strip(" .-_")


def propose(row, scope):
    name = row.old_name
    if not name or name in (".", "..") or re.search(r'[/\\\x00]', name):
        raise ValueError("only single filenames are allowed")
    if re.match(r"^\[(?:\d{4}|nd)\] .+ - .+\.\w+$", name, re.I):
        return "", "skip_already_normalized"
    parts = Path(name).stem.split("__")
    bulk = len(parts) == 4 and all(part.strip() for part in parts) and (
        re.fullmatch(r"\[[0-9]{4}\]", parts[0])
        or (parts[0].casefold(), parts[1].casefold()) == ("nd", "anon"))

    if not bulk and ("__" in name or scope == "bulk_only"):
        return "", "skip_in_scope_exclusion"
    if row.confidence != "high" or not re.fullmatch(r"(?:[0-9]{4}|nd)", row.year):
        return "", "needs_review"
    # Leave placeholder authors and directional/control characters for review.
    if any(unicodedata.category(ch) in {"Cc", "Cf", "Cs"}
           for value in (*row.authors, row.title) for ch in value):
        return "", "needs_review"
    if any(clean(a).casefold() in {"unknown", "unidentified", "anon", "n/a", "n a"}
           for a in row.authors):
        return "", "needs_review"
    title = " ".join(clean(row.title).split()[:10]).rstrip(" .-_")
    authors = [clean(x) for x in row.authors]
    ext = Path(name).suffix
    if (not authors or not all(authors) or not title or title.casefold() in
            {"untitled", "unknown", Path(name).stem.casefold()}
            or re.fullmatch("[a-fA-F0-9]{12,}|[0-9]+", title)
            or not re.fullmatch(r"\.[A-Za-z0-9]{1,12}", ext)):
        return "", "needs_review"
    author = "-".join(authors) if len(authors) <= 2 else authors[0] + " et al"
    dest = f"[{row.year}] {author} - {title}{ext}"
    if len(dest.encode()) > 255:
        return "", "needs_review"
    return dest, "rename"


def plan(readings, fingerprints, timestamp, scope="bulk_only"):
    if scope not in ("bulk_only", "all"):
        raise ValueError("unsupported scope")
    readings = list(readings)
    names = {r.old_name for r in readings}
    if len(names) != len(readings) or names != set(fingerprints):
        raise ValueError("inventory and readings must be one-to-one")
    occupied = {key(x) for x in names}
    destinations = defaultdict(list)
    rows = []
    for item in readings:
        src = item.old_name
        dest, decision = propose(item, scope)
        md5, size = fingerprints[src]
        if not re.fullmatch(r"[a-f0-9]{32}", md5) or type(size) is not int or size < 0:
            raise ValueError("missing or malformed audit fingerprint")
        author = "-".join(item.authors) if len(item.authors) <= 2 else item.authors[0] + " et al"
        row = dict(zip(COLUMNS, [src, dest, md5, size, item.year, author, item.title,
                                item.language, item.confidence, decision,
                                "PROPOSED" if dest else "NONE", timestamp], strict=True))
        rows.append(row)
        if dest:
            destinations[key(dest)].append(row)
    for normalized, group in destinations.items():
        if normalized in occupied or len(group) > 1:
            for row in group:
                row.update(new_name="", decision="needs_review", action="NONE")
    return rows


def write_plan(rows, stream):
    writer = csv.DictWriter(stream, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
