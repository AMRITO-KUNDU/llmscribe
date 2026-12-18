"""Substring search over filenames and file contents."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import LLMScribeError
from .file_reader import decode_text
from .limits import MAX_FILE_SIZE, MAX_LINE_CHARS, MAX_SEARCH_RESULTS
from .source import LocalRepository


@dataclass
class SearchMatch:
    """A single match: a filename match (line 0) or a matching line."""

    file_path: str
    line_number: int
    line_content: str
    match_type: str = "content"  # "content" or "filename"
    matched_text: str = ""

    def to_dict(self) -> dict[str, Any]:
        """The match as JSON, without repeating itself.

        ``matched_text`` is dropped when it is already inside ``line_content``, and
        ``match_type`` when it is the default ``content``. Between them they were 30% of a
        search response - a copy of text the reader already has, and a constant.
        """
        row: dict[str, Any] = {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "line_content": self.line_content,
        }
        if self.match_type != "content":
            row["match_type"] = self.match_type
        if self.matched_text and self.matched_text not in self.line_content:
            row["matched_text"] = self.matched_text
        return row


@dataclass
class SearchResult:
    """All matches for one query. Order: filename matches, then content matches, each by path/line."""

    query: str
    root_path: str
    matches: list[SearchMatch] = field(default_factory=list)
    file_count: int = 0
    match_count: int = 0
    truncated: bool = False
    truncation_limit: int = MAX_SEARCH_RESULTS
    skipped_count: int = 0
    offset: int = 0
    has_more: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "root_path": self.root_path,
            "matches": [m.to_dict() for m in self.matches],
            "file_count": self.file_count,
            "match_count": self.match_count,
            "truncated": self.truncated,
            "truncation_limit": self.truncation_limit,
            "skipped_count": self.skipped_count,
            "offset": self.offset,
            "has_more": self.has_more,
        }


def _could_contain(data: bytes, needle: bytes, ascii_needle: bool) -> bool:
    """Cheap test on the raw bytes: is it worth decoding this file?

    Decoding is the expensive part of a search, and most files do not contain the query
    at all. ``False`` here is a definite no, so the file is skipped without ever being
    decoded. ``True`` only means "decode it and look properly".

    The two exceptions are files where ASCII does not appear as plain ASCII bytes:
    UTF-16 (every other byte is a NUL) and anything already carrying a UTF-16 BOM.
    """
    if not ascii_needle:
        return True  # a non-ASCII query is encoding-dependent; always decode
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return True  # UTF-16 with a byte-order mark
    if b"\x00" in data[:4096]:
        return True  # UTF-16 without one, or binary
    return needle in data.lower()


def search_source(
    source: LocalRepository,
    query: str,
    max_results: int = MAX_SEARCH_RESULTS,
    offset: int = 0,
) -> SearchResult:
    """Case-insensitive substring search over file paths and text content.

    Binary and oversized files are skipped (counted in ``skipped_count``). The
    repository is listed once and files are visited in sorted path order, so the same
    query always returns the same order.

    ``offset`` skips that many matches, for paging through a large result set. When more
    matches exist past the returned page, ``has_more`` is true and the caller can ask for
    the next ``offset``.
    """
    if query is None or not str(query).strip():
        raise LLMScribeError("invalid_argument", "Query cannot be empty.")
    if max_results < 1:
        raise LLMScribeError("invalid_argument", "max_results must be at least 1.")
    if offset < 0:
        raise LLMScribeError("invalid_argument", "offset cannot be negative.")

    needle_text = str(query).strip()
    needle = needle_text.lower()
    needle_bytes = needle.encode("utf-8", "ignore")
    ascii_needle = needle.isascii()

    result = SearchResult(
        query=str(query),
        root_path=source.logical_path,
        truncation_limit=max_results,
        offset=offset,
    )

    # One more than the page needs, so we can tell whether anything follows it.
    wanted = offset + max_results + 1
    collected: list[SearchMatch] = []

    files = source.text_files()

    # Filename matches first: cheap, and they come before content matches by contract.
    for entry in files:
        if needle in entry.path.lower():
            collected.append(SearchMatch(entry.path, 0, "", "filename", entry.path))
            if len(collected) >= wanted:
                break

    # Then content, read in parallel batches and matched in path order.
    readable = [e for e in files if e.size <= MAX_FILE_SIZE]
    result.skipped_count = len(files) - len(readable)

    for entry in readable:
        if len(collected) >= wanted:
            break
        if True:
            data = _safe_read(source, entry.path)
            if data is None:
                result.skipped_count += 1
                continue
            if not _could_contain(data, needle_bytes, ascii_needle):
                continue
            try:
                text, _encoding = decode_text(data, entry.path)
            except LLMScribeError:
                result.skipped_count += 1
                continue
            if needle not in text.lower():
                continue
            for line_number, line in enumerate(text.splitlines(), start=1):
                position = line.lower().find(needle)
                if position == -1:
                    continue
                clipped = line.rstrip()
                if len(clipped) > MAX_LINE_CHARS:
                    clipped = clipped[:MAX_LINE_CHARS] + "…"
                collected.append(
                    SearchMatch(
                        entry.path,
                        line_number,
                        clipped,
                        "content",
                        line[position : position + len(needle)],
                    )
                )
                if len(collected) >= wanted:
                    break

    result.matches = collected[offset : offset + max_results]
    result.has_more = len(collected) > offset + max_results
    result.truncated = result.has_more
    result.match_count = len(result.matches)
    result.file_count = len({m.file_path for m in result.matches})
    return result


def _safe_read(source: LocalRepository, rel: str) -> bytes | None:
    """Read one file, or None if it cannot be read. Never raises, so a batch survives."""
    try:
        return source._read_scanned(rel)
    except (LLMScribeError, OSError):
        return None


def search_project(
    query: str,
    root: Path | None = None,
    max_results: int = MAX_SEARCH_RESULTS,
    ignore_patterns: list[str] | None = None,
    offset: int = 0,
) -> SearchResult:
    """Search a local project. Raises ``LLMScribeError`` for an empty query or bad root."""
    if query is None or not str(query).strip():
        raise LLMScribeError("invalid_argument", "Query cannot be empty.")
    return search_source(LocalRepository(root, ignore_patterns), query, max_results, offset)


def search_project_simple(
    query: str,
    root: Path | None = None,
    max_results: int = MAX_SEARCH_RESULTS,
    ignore_patterns: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Convenience wrapper returning the matches as plain dictionaries."""
    return [m.to_dict() for m in search_project(query, root, max_results, ignore_patterns).matches]
