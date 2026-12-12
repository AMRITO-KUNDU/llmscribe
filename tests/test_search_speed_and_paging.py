"""The fast read path, and paging.

_read_scanned skips the per-file path check, which is where a search spent most of its
time. That is only safe because scan() already walked those paths. These tests pin both
halves: the shortcut refuses anything that did not come from a scan, and the prefilter
that decides whether to decode a file never produces a false negative.
"""

import pytest

from llmscribe import Repository
from llmscribe.core.errors import LLMScribeError
from llmscribe.core.source import LocalRepository


# --------------------------------------------------------------- the shortcut is guarded
@pytest.mark.parametrize(
    "bad", ["../outside.txt", "/etc/passwd", "a/../../b.txt", "", "dir\x00name"]
)
def test_the_fast_read_refuses_anything_not_from_a_scan(tmp_path, bad):
    source = LocalRepository(tmp_path)
    with pytest.raises(LLMScribeError) as excinfo:
        source._read_scanned(bad)
    assert excinfo.value.code == "invalid_path"


def test_the_public_read_still_validates_fully(tmp_path):
    """read_bytes is the door an agent's argument comes through, so it keeps the walk."""
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret\n", encoding="utf-8")
    source = LocalRepository(tmp_path)
    with pytest.raises(LLMScribeError):
        source.read_bytes("../outside.txt")


def test_a_symlink_is_never_handed_to_the_fast_path(tmp_path):
    """The shortcut assumes scan() never yields a symlink. Prove that assumption."""
    outside = tmp_path.parent / "target.txt"
    outside.write_text("outside\n", encoding="utf-8")
    (tmp_path / "ok.txt").write_text("inside\n", encoding="utf-8")
    try:
        (tmp_path / "link.txt").symlink_to(outside)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    paths = {e.path for e in LocalRepository(tmp_path).text_files()}
    assert paths == {"ok.txt"}


# ------------------------------------------------- the prefilter must not miss anything
def test_search_finds_content_in_a_utf16_file(tmp_path):
    """UTF-16 stores ASCII as every-other-byte, so a naive byte scan would miss it."""
    (tmp_path / "wide.txt").write_bytes("the needle is here\n".encode("utf-16"))
    result = Repository(tmp_path).search("needle")
    assert [m.file_path for m in result.matches] == ["wide.txt"]


def test_search_finds_content_in_a_utf8_bom_file(tmp_path):
    (tmp_path / "bom.txt").write_bytes(b"\xef\xbb\xbfneedle in a bom file\n")
    assert Repository(tmp_path).search("needle").matches


def test_search_is_case_insensitive_in_both_directions(tmp_path):
    (tmp_path / "a.txt").write_text("The NEEDLE is uppercase\n", encoding="utf-8")
    repo = Repository(tmp_path)
    assert repo.search("needle").matches, "lowercase query missed uppercase content"
    assert repo.search("NeEdLe").matches, "mixed-case query missed"


def test_search_still_finds_a_non_ascii_query(tmp_path):
    (tmp_path / "a.txt").write_text("naïve café résumé\n", encoding="utf-8")
    assert Repository(tmp_path).search("café").matches


# ---------------------------------------------------------------------------- paging
def test_pages_do_not_overlap_or_skip(tmp_path):
    (tmp_path / "a.py").write_text(
        "\n".join(f"needle_{i}" for i in range(10)) + "\n", encoding="utf-8"
    )
    repo = Repository(tmp_path)
    seen = []
    offset = 0
    while True:
        page = repo.search("needle", max_results=3, offset=offset)
        seen.extend(m.line_number for m in page.matches)
        if not page.has_more:
            break
        offset += len(page.matches)
    assert seen == list(range(1, 11)), f"pages overlapped or skipped: {seen}"


def test_the_last_page_reports_no_more(tmp_path):
    (tmp_path / "a.py").write_text("needle\n" * 3, encoding="utf-8")
    repo = Repository(tmp_path)
    assert repo.search("needle", max_results=3).has_more is False
    assert repo.search("needle", max_results=2).has_more is True


def test_a_negative_offset_is_refused(tmp_path):
    (tmp_path / "a.py").write_text("needle\n", encoding="utf-8")
    with pytest.raises(LLMScribeError) as excinfo:
        Repository(tmp_path).search("needle", offset=-1)
    assert excinfo.value.code == "invalid_argument"
