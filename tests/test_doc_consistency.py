"""The docs must agree with the code, and with the numbers in ``benchmarks/results``.

Two failures this guards against, both of which happened:

* ``VISION.md`` and ``ARCHITECTURE.md`` went on describing ``--compress``,
  ``--max-tokens`` and a ``core/compress.py`` that 4.0.0 deleted, and the site still
  described seven tools where there are fourteen.
* ``README.md``, ``docs/src/components/site/problems.tsx`` and ``benchmarks/README.md``
  quoted three different sets of token figures for the same run, because each was
  updated by hand and only one of them was re-measured.

The figures have one home: ``benchmarks/results/*.json``. Everything that quotes them is
checked against that here, so a re-run that changes a number fails the build instead of
shipping a fourth set.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
VISION = ROOT / "VISION.md"
ARCHITECTURE = ROOT / "ARCHITECTURE.md"
BENCH_README = ROOT / "benchmarks" / "README.md"
RESULTS = ROOT / "benchmarks" / "results"
SITE = ROOT / "docs" / "src" / "components" / "site"
LLMS_TXT = ROOT / "docs" / "public" / "llms.txt"
FAQ = SITE / "faq.tsx"
INTERFACES = SITE / "interfaces.tsx"
PROBLEMS = SITE / "problems.tsx"
FEATURES = SITE / "features.tsx"

# The flags 4.0.0 removed. They may be named only where the text also says they are gone.
REMOVED_FLAGS = ("--compress", "--max-tokens")
REMOVAL_WORDS = ("removed", "cut", "gone", "4.0.0")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def results(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


# --- Problem 1: documentation that contradicts the implementation ------------------


def test_removed_flags_are_only_mentioned_as_removed():
    docs = [README, VISION, ARCHITECTURE, BENCH_README, LLMS_TXT, FAQ, INTERFACES]
    for path in docs:
        text = read(path)
        for flag in REMOVED_FLAGS:
            for match in re.finditer(re.escape(flag), text):
                window = text[max(0, match.start() - 300) : match.end() + 300].lower()
                assert any(word in window for word in REMOVAL_WORDS), (
                    f"{path.name} mentions {flag} without saying it was removed: "
                    f"...{text[max(0, match.start() - 80) : match.end() + 80]!r}"
                )


def test_no_document_describes_the_deleted_compress_module():
    for path in (README, VISION, ARCHITECTURE, BENCH_README, LLMS_TXT):
        text = read(path)
        assert "compress.py" not in text, f"{path.name} describes core/compress.py, which does not exist"
        assert "Syntactic compression" not in text, f"{path.name} still lists syntactic compression as in scope"


def test_architecture_module_list_matches_the_filesystem():
    """Every ``core/<module>.py`` named in ARCHITECTURE.md must exist."""
    text = read(ARCHITECTURE)
    # The second tree in the file is the one rooted at ``core/``.
    blocks = re.findall(r"```\n(.*?)```", text, re.S)
    core_block = next((b for b in blocks if b.lstrip().startswith("core/")), None)
    assert core_block, "ARCHITECTURE.md no longer lists core modules; update this test"
    named = re.findall(r"[├└]── (\w+\.py)", core_block)
    assert len(named) >= 8, f"only found {named} in the core/ tree"
    for module in sorted(named):
        assert (ROOT / "src" / "llmscribe" / "core" / module).exists(), (
            f"ARCHITECTURE.md lists core/{module}, which is not in the repository"
        )


def test_every_tool_is_documented_on_every_surface():
    from llmscribe.schema import TOOLS

    names = [tool["name"] for tool in TOOLS]
    assert len(names) == 14, f"expected fourteen tools, found {len(names)}: {names}"
    for path in (README, LLMS_TXT, FAQ, INTERFACES):
        text = read(path)
        for name in names:
            assert name in text, f"{path.name} does not mention the {name} tool"


def test_read_and_write_halves_are_counted_correctly():
    from llmscribe.schema import TOOLS
    from llmscribe.service import READ_ONLY_TOOLS

    names = {tool["name"] for tool in TOOLS}
    read_tools = set(READ_ONLY_TOOLS)
    write_tools = names - read_tools
    assert len(read_tools) == 7 and len(write_tools) == 7, (read_tools, write_tools)

    # The counts the site and README state, checked against the code above.
    assert "fourteen tools" in read(FAQ)
    assert "fourteen tools" in read(FEATURES)
    assert "seven explicit write tools" in read(README)

    # The stale phrasings that were wrong.
    for path in (FAQ, INTERFACES):
        text = read(path)
        assert "all 7 project tools" not in text, f"{path.name} still says the server exposes 7 tools"
        assert "7 core commands" not in text, f"{path.name} still says the CLI has 7 commands"


def test_cli_has_one_command_per_tool():
    import argparse

    from llmscribe.cli.main import create_parser
    from llmscribe.schema import TOOLS

    subcommands = next(
        action for action in create_parser()._actions if isinstance(action, argparse._SubParsersAction)
    ).choices
    # Aliases are extra names for the same command; `version` and `schema` are utilities.
    aliases = {"ls", "tree", "cat", "cat-many", "deps", "add"}
    project_commands = set(subcommands) - aliases - {"version", "schema"}
    assert len(project_commands) == len(TOOLS), (
        f"the CLI exposes {len(project_commands)} project commands for {len(TOOLS)} tools; "
        "the site says one command per tool"
    )


# --- Problem 2: benchmark figures that disagree with the results ------------------


def measured_figures() -> dict[str, int]:
    """Every figure the docs are allowed to quote, read out of the raw results."""
    llm = results("llmscribe")
    shell = results("shell")
    gitingest = results("gitingest")
    summary = results("summary")
    fixture_bytes = summary["fixture"]["bytes"]
    return {
        "llmscribe_navigate": llm["navigate"]["tokens"],
        "llmscribe_locate": llm["locate"]["tokens"],
        "llmscribe_targeted": llm["targeted"]["tokens"],
        "llmscribe_full": llm["full"]["tokens"],
        "shell_navigate": shell["navigate"]["tokens"],
        "shell_locate": shell["locate"]["tokens"],
        "shell_targeted": shell["targeted"]["tokens"],
        "gitingest_full": gitingest["full"]["tokens"],
        "repomix_floor": round(fixture_bytes / 4),
    }


def test_figures_quoted_in_the_docs_come_from_the_results():
    figures = measured_figures()
    for key in ("llmscribe_full", "gitingest_full", "repomix_floor", "shell_locate"):
        formatted = f"{figures[key]:,}"
        for path in (README, BENCH_README):
            assert formatted in read(path), f"{path.name} does not quote {key} ({formatted})"


def test_the_three_surfaces_quote_the_same_full_repository_figure():
    figures = measured_figures()
    full = f"{figures['llmscribe_full']:,}"
    gitingest = f"{figures['gitingest_full']:,}"
    assert full in read(README)
    assert full in read(BENCH_README)
    assert full in read(PROBLEMS), "the site quotes a different full-repository figure"
    assert gitingest in read(PROBLEMS), "the site quotes a different packing-tool figure"


def test_the_figures_that_were_wrong_are_gone():
    stale = ("118,401", "374,804", "118,401 tokens")
    for path in (README, BENCH_README, PROBLEMS):
        text = read(path)
        for number in stale:
            assert number not in text, f"{path.name} still quotes the stale figure {number}"


def test_every_figure_in_the_table_matches_a_result():
    """Each number in the README table must appear in the raw JSON it claims to come from."""
    llm = results("llmscribe")
    shell = results("shell")
    official = results("official_filesystem")
    allowed = {
        llm["navigate"]["tokens"],
        llm["locate"]["tokens"],
        llm["targeted"]["tokens"],
        llm["full"]["tokens"],
        shell["navigate"]["tokens"],
        shell["locate"]["tokens"],
        shell["targeted"]["tokens"],
        official["targeted"]["tokens"],
        results("gitingest")["full"]["tokens"],
        measured_figures()["repomix_floor"],
    }
    table = [line for line in read(README).splitlines() if line.startswith("|")]
    benchmark_rows = [line for line in table if re.search(r"\bLLMScribe\*\*|\bgitingest\b|\brepomix\b|grep -rn", line)]
    assert benchmark_rows, "the README benchmark table is gone"
    for row in benchmark_rows:
        for number in re.findall(r"\b\d{1,3}(?:,\d{3})+\b|\b\d{2,3}\b", row):
            value = int(number.replace(",", ""))
            assert value in allowed, f"README table quotes {number}, which is in no results file: {row}"


def test_external_claims_are_attributed():
    """The two figures the harness did not produce must carry their source and caveat."""
    text = read(README)
    paragraph = next((p for p in text.split("\n\n") if "6,000 seconds" in p), None)
    assert paragraph, "the README no longer cites the CodeScaleBench figures"
    assert "CodeScaleBench" in paragraph and "http" in paragraph
    assert "27–29%" in paragraph and "arxiv.org" in paragraph
    assert "not LLMScribe" in paragraph or "Neither result is LLMScribe's" in paragraph

    bench = read(BENCH_README)
    assert "CodeScaleBench" in bench and "arXiv:2607.24882" in bench
    assert "not LLMScribe" in bench
