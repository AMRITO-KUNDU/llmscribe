"""How the tools present themselves to a client.

Two things rivals do that a client relies on: every description opens with a verb the
model can match an intent against, and every tool carries MCP annotations so the client
knows which calls are safe to auto-approve and which should warn the user first.
"""

import asyncio

import pytest

import llmscribe.mcp.tools as mcp_tools
from llmscribe.mcp.tools import TOOL_META
from llmscribe.schema import TOOLS
from llmscribe.service import READ_ONLY_TOOLS
from llmscribe.service import TOOLS as ALL_TOOLS

VERBS = {
    "list", "show", "search", "read", "find", "write", "edit",
    "append", "copy", "move", "create", "delete", "get", "replace",
}


@pytest.mark.parametrize("tool", TOOLS, ids=lambda t: t["name"])
def test_description_opens_with_a_verb(tool):
    """A model matches intent to a verb. A description starting with a noun has none."""
    first = tool["description"].split()[0].lower()
    assert first in VERBS, f"{tool['name']} opens with {first!r}, not a verb"


@pytest.mark.parametrize("name", ALL_TOOLS)
def test_mcp_docstring_opens_with_a_verb(name):
    """The docstring is the description an MCP client receives, so it matters as much."""
    first = getattr(mcp_tools, name).__doc__.strip().split()[0].lower()
    assert first in VERBS, f"{name} docstring opens with {first!r}"


def test_every_tool_has_a_title_and_annotations():
    for name in ALL_TOOLS:
        assert name in TOOL_META, f"{name} has no metadata"
        title = TOOL_META[name][0]
        assert title and title[0].isupper(), f"{name} title looks wrong: {title!r}"


def test_annotations_match_the_read_only_list():
    """A tool is read-only in exactly one place, or the two drift apart."""
    for name in ALL_TOOLS:
        read_only = TOOL_META[name][1]
        assert read_only == (name in READ_ONLY_TOOLS), f"{name} disagrees between TOOL_META and READ_ONLY_TOOLS"


def test_the_server_sends_annotations_to_the_client():
    import llmscribe.mcp as server_module

    listed = {tool.name: tool for tool in asyncio.run(server_module.mcp.list_tools())}
    assert set(listed) == set(ALL_TOOLS)
    for name, tool in listed.items():
        assert tool.title == TOOL_META[name][0]
        assert tool.annotations is not None, f"{name} has no annotations"
        assert tool.annotations.read_only_hint == TOOL_META[name][1]
        assert tool.annotations.destructive_hint == TOOL_META[name][2]
        assert tool.annotations.idempotent_hint == TOOL_META[name][3]


def test_destructive_tools_are_flagged():
    """The ones that can lose work should say so."""
    for name in ("delete_file", "write_file", "move_file"):
        assert TOOL_META[name][2] is True, f"{name} can destroy content but is not flagged"
    for name in READ_ONLY_TOOLS:
        assert TOOL_META[name][2] is False, f"{name} is read-only but flagged destructive"


def test_appending_is_not_marked_idempotent():
    """Appending twice doubles the content; a client must not retry it blindly."""
    assert TOOL_META["append_file"][3] is False
