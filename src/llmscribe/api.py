"""The public Python API for LLMScribe.

A thin facade over :mod:`llmscribe.core`. Build a :class:`Repository` once and call
methods on it, instead of threading the project root through every call.

    >>> from llmscribe import Repository
    >>> repo = Repository(".")
    >>> print(repo.map().tree)
    >>> for match in repo.search("auth").matches:
    ...     print(match.file_path, match.line_number, match.line_content)

Nothing here changes behaviour: every method delegates to the matching
``llmscribe.core`` function with the root given to the constructor, so the objects
you get back are the same ones the CLI and the MCP server produce.

Two error conventions, both inherited from the core:

* ``read`` and ``read_many`` **return** results carrying ``ok`` and ``error_code``.
  They never raise for a missing or unreadable file, so a batch read can report
  per-file failures instead of dying on the first one.
* ``dependencies`` and ``diff`` **raise** :class:`~llmscribe.core.errors.LLMScribeError`,
  whose ``.code`` is a stable machine-readable string.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from .core import (
    DependencyResult,
    DiffResult,
    FileReadResult,
    LLMScribeError,
    ProjectMapResult,
    ProjectOverviewResult,
    ReadManyResult,
    SearchResult,
    WriteResult,
    analyze_dependencies,
    append_file,
    compile_extra_rules,
    copy_file,
    create_directory,
    delete_file,
    edit_file,
    get_git_diff,
    limits,
    move_file,
    project_map,
    project_overview,
    read_file,
    read_files,
    redact_text,
    search_project,
    write_file,
)
from .schema import tool_names
from .service import envelope
from .service import execute as _execute

__all__ = ["Repository"]


def _mask(obj: object, field_name: str, extra: object = None) -> list[str]:
    """Mask one string field in place and return the kinds found.

    Handles both dataclass results and the plain dicts that overview returns.
    """
    if isinstance(obj, dict):
        value = obj.get(field_name)
        if not isinstance(value, str) or not value:
            return []
        masked, kinds = redact_text(value, extra)
        if kinds:
            obj[field_name] = masked
        return kinds

    value = getattr(obj, field_name, None)
    if not isinstance(value, str) or not value:
        return []
    masked, kinds = redact_text(value, extra)
    if kinds:
        setattr(obj, field_name, masked)
    return kinds


class Repository:
    """A local project directory, queried through one object.

    Every method delegates to the matching :mod:`llmscribe.core` function, so the
    results are identical to the CLI and MCP server output.

    The path is not validated until you call a method, so constructing a
    ``Repository`` is always cheap and side-effect free.
    """

    __slots__ = ("_ignore_patterns", "_redact_extra", "_root")

    def __init__(
        self,
        path: str | Path | None = None,
        *,
        ignore_patterns: list[str] | None = None,
        redact_extra: list[tuple[str, str]] | None = None,
    ) -> None:
        """Bind to ``path`` (default: the current directory).

        ``ignore_patterns`` are extra glob patterns applied on top of the usual
        ``.gitignore`` handling, exactly as ``project_map`` accepts them.

        ``redact_extra`` adds your own secret patterns, as ``(name, regex)`` pairs.
        They run after the built-in ones and mask with ``[REDACTED:<name>]``:

            Repository(".", redact_extra=[("acme_key", r"acme_live_[A-Za-z0-9]{{24}}")])
        """
        self._root = Path(path) if path is not None else Path.cwd()
        self._ignore_patterns = list(ignore_patterns) if ignore_patterns else None
        self._redact_extra = compile_extra_rules(redact_extra)

    def __repr__(self) -> str:
        return f"Repository({str(self._root)!r})"

    @property
    def root(self) -> Path:
        """The project directory this repository reads from."""
        return self._root

    # ------------------------------------------------------------------ writes
    def write_file(
        self,
        file_path: str | Path,
        content: str,
        *,
        overwrite: bool = True,
        encoding: str | None = None,
        expect_revision: str | None = None,
    ) -> WriteResult:
        """Create or replace a file. Atomic: a crash leaves the original intact.

        Replacing an existing file keeps its encoding and BOM; pass ``encoding="utf-8"``
        to convert it deliberately.
        """
        return write_file(
            str(file_path),
            content,
            self._root,
            overwrite=overwrite,
            encoding=encoding,
            expect_revision=expect_revision,
        )

    def edit_file(
        self,
        file_path: str | Path,
        old_text: str,
        new_text: str,
        *,
        replace_all: bool = False,
        expect_revision: str | None = None,
    ) -> WriteResult:
        """Replace an exact substring. Fails when it is absent or ambiguous."""
        return edit_file(
            str(file_path),
            old_text,
            new_text,
            self._root,
            replace_all=replace_all,
            expect_revision=expect_revision,
        )

    def create_directory(self, directory_path: str | Path) -> WriteResult:
        """Create a directory, including missing parents."""
        return create_directory(str(directory_path), self._root)

    def move_file(
        self, source_path: str | Path, destination_path: str | Path, *, overwrite: bool = False
    ) -> WriteResult:
        """Move or rename a file inside the project."""
        return move_file(str(source_path), str(destination_path), self._root, overwrite=overwrite)

    def delete_file(self, file_path: str | Path) -> WriteResult:
        """Delete one file. Directories are refused."""
        return delete_file(str(file_path), self._root)

    def append_file(
        self, file_path: str | Path, content: str, *, encoding: str | None = None
    ) -> WriteResult:
        """Append to a file, creating it if it does not exist."""
        return append_file(str(file_path), content, self._root, encoding=encoding)

    def copy_file(
        self, source_path: str | Path, destination_path: str | Path, *, overwrite: bool = False
    ) -> WriteResult:
        """Copy a file byte for byte."""
        return copy_file(str(source_path), str(destination_path), self._root, overwrite=overwrite)

    def handlers(self) -> dict[str, Callable[..., dict[str, Any]]]:
        """Tool name -> callable taking that tool's schema arguments.

        The other half of tool_schemas(). Each callable returns a dict and never raises;
        failures come back as {"ok": False, "error": {...}}.
        """
        root = str(self._root)

        def make(tool: str) -> Callable[..., dict[str, Any]]:
            def call(**kwargs: Any) -> dict[str, Any]:
                kwargs.pop("format", None)  # a rendering concern, not an argument
                # `path` is not honoured: this repository is already bound to a root,
                # and accepting another would let a model read any directory.
                kwargs.pop("path", None)
                if "depth" in kwargs:
                    kwargs["max_depth"] = kwargs.pop("depth")
                if "sizes" in kwargs:
                    kwargs["include_sizes"] = kwargs.pop("sizes")
                try:
                    response = _execute(tool, path=root, **kwargs)
                except LLMScribeError as exc:
                    return {"ok": False, "tool": tool, "error": exc.to_dict()}
                return envelope(response)

            return call

        return {name: make(name) for name in tool_names()}

    def map(self, *, max_depth: int | None = None, include_sizes: bool = False) -> ProjectMapResult:
        """The directory tree, without file contents.

        Cheapest way to show a project to a model: a few hundred tokens for a whole
        repository, and enough for most navigation decisions. Pass ``max_depth`` to
        list only the first N levels, like ``tree -L N``.
        """
        return project_map(self._root, self._ignore_patterns, max_depth, include_sizes)

    def overview(
        self,
        *,
        max_content_chars: int = limits.MAX_CONTENT_CHARS,
        max_depth: int | None = None,
        include_sizes: bool = False,
        redact: bool = True,
    ) -> ProjectOverviewResult:
        """The directory tree plus file contents.

        ``max_depth`` includes only files within the first N levels.
        """
        overview = project_overview(
            self._root,
            self._ignore_patterns,
            max_content_chars,
            max_depth,
            include_sizes,
        )
        if redact:
            for entry in overview.files:
                if isinstance(entry, dict):
                    _mask(entry, "content", self._redact_extra)
        return overview

    def search(
        self,
        query: str,
        *,
        max_results: int = limits.MAX_SEARCH_RESULTS,
        offset: int = 0,
        redact: bool = True,
    ) -> SearchResult:
        """Literal substring search over file names and contents.

        Not a ranked or fuzzy search: results are ordered, and every match reports
        its path, line number and matched text. An empty result means the string is
        genuinely absent.
        """
        found = search_project(query, self._root, max_results, self._ignore_patterns, offset)
        if redact:
            for match in found.matches:
                _mask(match, "line_content", self._redact_extra)
                _mask(match, "matched_text", self._redact_extra)
        return found

    def read(
        self,
        file_path: str | Path,
        *,
        max_content_chars: int = limits.MAX_CONTENT_CHARS,
        start_line: int | None = None,
        end_line: int | None = None,
        redact: bool = True,
    ) -> FileReadResult:
        """Read one file.

        Returns a result with ``ok`` and ``error_code`` rather than raising, so check
        ``ok`` before using ``content``.
        """
        result = read_file(
            str(file_path), self._root, max_content_chars, start_line, end_line
        )
        if redact:
            _mask(result, "content", self._redact_extra)
        return result

    def read_many(
        self,
        file_paths: Sequence[str | Path],
        *,
        max_files: int = limits.MAX_READ_MANY_FILES,
        max_content_chars: int = limits.MAX_CONTENT_CHARS,
        start_line: int | None = None,
        end_line: int | None = None,
        redact: bool = True,
    ) -> ReadManyResult:
        """Read several files in one call.

        Per-file failures are reported in ``results`` and counted in ``error_count``;
        a missing file never aborts the batch.
        """
        batch = read_files(
            [str(p) for p in file_paths],
            self._root,
            max_files,
            max_content_chars,
            start_line,
            end_line,
        )
        if redact:
            for item in batch.results:
                _mask(item, "content", self._redact_extra)
        return batch

    def dependencies(self, file_path: str | Path) -> DependencyResult:
        """What a file imports, and what imports it.

        Raises :class:`~llmscribe.core.errors.LLMScribeError` if the file cannot be
        analysed; ``err.code`` is a stable machine-readable string.
        """
        return analyze_dependencies(str(file_path), self._root)

    def diff(
        self,
        *,
        staged: bool = False,
        commit: str | None = None,
        max_diff_chars: int = limits.MAX_DIFF_CHARS,
        redact: bool = True,
    ) -> DiffResult:
        """Git status and diff for this repository.

        Raises :class:`~llmscribe.core.errors.LLMScribeError` when the directory is
        not a Git repository.
        """
        result = get_git_diff(self._root, staged, commit, max_diff_chars)
        if redact:
            _mask(result, "diff", self._redact_extra)
        return result
