"""The integration surface: cheap to install, easy to adopt, stable to build on.

These are the tests that keep LLMScribe usable as a *library* rather than only as a
server. The most important one is import purity: if importing the package ever starts
pulling in `mcp`, the 155-package dependency tree comes back and framework authors go
back to writing their own file readers.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from llmscribe import SCHEMA_VERSION, Repository, tool_names, tool_schemas
from llmscribe.schema import TOOLS
from llmscribe.tools import require, tools

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- import purity
def test_importing_the_package_pulls_no_server_dependencies():
    code = (
        "import sys, llmscribe; from llmscribe import Repository, tool_schemas;"
        "assert 'mcp' not in sys.modules, 'mcp was imported';"
        "assert 'pydantic' not in sys.modules, 'pydantic was imported';"
        "print('clean')"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    assert "clean" in proc.stdout


def test_core_declares_only_pathspec():
    """The packaging promise, checked at the source."""
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    core = text.split("dependencies = [", 1)[1].split("]", 1)[0]
    declared = [line for line in core.splitlines() if "pathspec" in line or "mcp" in line or "pydantic" in line]
    assert len(declared) == 1 and "pathspec" in declared[0], declared
    assert 'server = [' in text and '"mcp>=1.9,<3"' in text.split("server = [", 1)[1][:120]


def test_mcp_entry_explains_a_missing_extra():
    """A missing extra must say what to install, not raise a bare ImportError."""
    source = (ROOT / "src" / "llmscribe" / "mcp_entry.py").read_text(encoding="utf-8")
    assert "llmscribe[server]" in source


# ---------------------------------------------------------------- schemas
def test_every_tool_has_a_schema():
    assert len(TOOLS) == 14
    assert tool_names() == [tool["name"] for tool in TOOLS]


@pytest.mark.parametrize(
    "fmt,keys",
    [
        ("openai", ("type", "function")),
        ("anthropic", ("name", "description", "input_schema")),
        ("mcp", ("name", "description", "inputSchema")),
        ("raw", ("name", "description", "parameters")),
    ],
)
def test_formats_have_the_right_shape(fmt, keys):
    schemas = tool_schemas(fmt)
    assert len(schemas) == 14
    assert tuple(schemas[0]) == keys


def test_unknown_format_is_rejected():
    with pytest.raises(ValueError):
        tool_schemas("langchain")


def test_schema_version_is_published():
    assert SCHEMA_VERSION == "1.0"
    from llmscribe import service

    response = service.execute("project_map", path=".")
    assert json.loads(service.render_json(response))["schema_version"] == SCHEMA_VERSION


# ---------------------------------------------------------------- handlers
def test_bound_tools_cannot_be_repointed():
    """`path` is dropped: a model must not be able to read another directory."""
    for tool in tools(Repository(".")):
        assert "path" not in tool.parameters.get("properties", {}), tool.name


def test_handlers_never_raise(tmp_path):
    handlers = Repository(tmp_path).handlers()
    result = handlers["read"](file_path="nope.py")
    assert result["ok"] is False
    assert result["error"]["code"] == "file_not_found"


def test_handlers_return_the_envelope(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    result = Repository(tmp_path).handlers()["project_map"](depth=1)
    assert result["ok"] is True and result["schema_version"] == SCHEMA_VERSION
    assert result["data"]["files"] == ["a.py"]


def test_handlers_translate_schema_arguments(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    result = Repository(tmp_path).handlers()["project_map"](sizes=True)
    assert result["data"]["sizes"] == {"a.py": 6}


def test_missing_framework_gets_an_install_hint():
    with pytest.raises(ModuleNotFoundError) as excinfo:
        require("definitely_not_installed_pkg")
    assert "pip install" in str(excinfo.value)


# ---------------------------------------------------------------- adapters
@pytest.fixture
def project(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    return tmp_path


def test_anthropic_adapter_needs_no_sdk(project):
    from llmscribe.adapters import as_anthropic_tools

    definitions, dispatch = as_anthropic_tools(Repository(project))
    assert len(definitions) == 14
    assert set(definitions[0]) == {"name", "description", "input_schema"}
    assert dispatch["project_map"](depth=1)["data"]["files"] == ["a.py"]


def test_langchain_adapter(project):
    pytest.importorskip("langchain_core")
    from llmscribe.adapters import as_langchain_tools

    built = as_langchain_tools(Repository(project))
    assert len(built) == 14
    assert built[0].invoke({"depth": 1})["ok"] is True


def test_pydantic_ai_adapter(project):
    pytest.importorskip("pydantic_ai")
    from llmscribe.adapters import as_pydantic_ai_tools

    assert len(as_pydantic_ai_tools(Repository(project))) == 14


def test_smolagents_adapter(project):
    pytest.importorskip("smolagents")
    from llmscribe.adapters import as_smolagents_tools

    built = as_smolagents_tools(Repository(project))
    assert len(built) == 14
    assert built[0](depth=1)["ok"] is True


# ---------------------------------------------------------------- CLI aliases
@pytest.mark.parametrize(
    "alias,canonical_args",
    [
        ("ls", ["map"]),
        ("tree", ["overview"]),
        ("deps", ["dependencies", "a.py"]),
    ],
)
def test_alias_matches_the_canonical_command(project, alias, canonical_args):
    alias_out = subprocess.run(
        [sys.executable, "-m", "llmscribe", alias, *canonical_args[1:], "--path", str(project), "--json"],
        capture_output=True, text=True,
    )
    canonical_out = subprocess.run(
        [sys.executable, "-m", "llmscribe", *canonical_args, "--path", str(project), "--json"],
        capture_output=True, text=True,
    )
    assert alias_out.returncode == 0, alias_out.stderr
    assert alias_out.stdout == canonical_out.stdout


def test_aliases_that_mean_the_same_thing_still_work(project):
    """ls, tree, cat and the file verbs behave the way a shell user expects."""
    cat = subprocess.run(
        [sys.executable, "-m", "llmscribe", "cat", "a.py", "--path", str(project)],
        capture_output=True, text=True,
    )
    assert cat.returncode == 0 and "x = 1" in cat.stdout

    ls = subprocess.run(
        [sys.executable, "-m", "llmscribe", "ls", "--path", str(project)],
        capture_output=True, text=True,
    )
    assert ls.returncode == 0 and "a.py" in ls.stdout


def test_aliases_that_would_lie_are_gone(project):
    """grep, find, sed and tee promise syntax this CLI does not have.

    grep has no -r, regex or -i; find has no -name or -type; sed has no s///; tee does
    not duplicate to stdout. An alias that quietly behaves differently is worse than no
    alias, because the user only finds out after it has done the wrong thing.
    """
    for gone in ("grep", "find", "sed", "tee"):
        result = subprocess.run(
            [sys.executable, "-m", "llmscribe", gone, "x", "--path", str(project)],
            capture_output=True, text=True,
        )
        assert result.returncode != 0, f"{gone} still resolves; it should have been removed"


# ---------------------------------------------------------------- llamaindex
def test_llamaindex_adapter(project):
    pytest.importorskip("llama_index.core")
    from llmscribe.adapters import as_llamaindex_tools

    built = as_llamaindex_tools(Repository(project))
    assert len(built) == 14
    assert built[0].metadata.name == "project_map"
    # the schema must come from the real signature, not an empty **kwargs
    assert "depth" in built[0].metadata.get_parameters_dict()["properties"]
    result = built[0].call(depth=1)
    payload = result.raw_output if hasattr(result, "raw_output") else result
    assert payload["ok"] is True
