# How LLMScribe is built

This file explains the code to someone who knows a little Python. If you can read a
function and follow a `for` loop, that is enough. No prior knowledge of this project is
assumed.

---

## What the program does

An AI agent asks for something — "show me this project's files", "read this file", "change
that line". LLMScribe does the work on the local disk and answers in a fixed JSON shape.

The same work is offered four ways:

| Way in | What it is | File |
| --- | --- | --- |
| `llmscribe read app.py` | a command in a terminal | `cli/main.py` |
| `llmscribe-mcp` | a server an AI client talks to | `mcp/` |
| `Repository(".").read("app.py")` | a Python function | `api.py` |
| `as_langchain_tools(...)` | an adapter for an agent framework | `adapters/` |

All four do exactly the same thing, because all four call **one** function:
`service.execute()`. If you change behaviour, change it there and every way in follows.

---

## The folders

```
src/llmscribe/
├── core/          the actual work: reading, searching, writing files
├── service.py     one entry point; every way in calls this
├── schema.py      the tool list an AI sees (names, descriptions, parameters)
├── cli/           the command line
├── mcp/           the MCP server
├── api.py         the Python class Repository
└── adapters/      wrappers for LangChain, LlamaIndex, PydanticAI, smolagents
```

`core/` is where you will spend most of your time. It knows nothing about AI, servers or
JSON output — it just reads and writes files.

```
core/
├── source.py       turns a folder into a list of files (respects .gitignore)
├── file_reader.py  works out a file's encoding and whether it is text or binary
├── file_ops.py     reads files, with line ranges and truncation
├── write_ops.py    writes, edits, moves, copies, deletes
├── project.py      the folder tree, and the "read everything" view
├── search.py       finds text in file names and file contents
├── dependencies.py works out what a file imports and who imports it
├── diff.py         asks git for changes
├── tree_builder.py builds the tree, and applies .gitignore rules
├── redact.py       masks API keys and passwords
├── limits.py       every size limit, in one place
└── errors.py       one error type, with a stable code
```

---

## What happens when you type `llmscribe read app.py`

Follow it down:

1. **`cli/main.py`** reads the command line. It sees the command `read` and the file
   `app.py`.
2. It calls **`service.execute("read", file_path="app.py", ...)`**.
3. `execute` hands the work to **`_execute_tool`**, still in `service.py`. This is one long
   `if tool == ...` chain — a different branch for each tool. For `read` it calls
   `read_from_source()`.
4. **`core/file_ops.py`** does the reading. It asks `core/source.py` for the file's bytes,
   `core/file_reader.py` to work out the encoding, and applies the line range and the
   character limit.
5. The answer travels back up as a **`ToolResponse`** — a small object holding the data,
   some metadata, and a readable text version.
6. `execute` runs **`_apply_redaction`** over it, so any secrets become
   `[REDACTED:aws_access_key]`.
7. Back in the CLI, `render_json` or `render_markdown` turns it into what you see.

Everything an AI client gets has the same outer shape, called the **envelope**:

```json
{ "ok": true, "schema_version": "1.0", "tool": "read",
  "source": "local", "path": "/your/project", "data": { ... }, "metadata": { ... } }
```

---

## Adding a new tool

This is the one thing that touches several files. Do them in this order and run the tests
after each step — they will tell you what is missing.

**1. Write the work.** Add a function in `core/` that does the thing. Keep it free of
JSON, servers and AI. Return a plain dataclass with a `to_dict()` method, like the others.

**2. Register the name.** In `service.py`, add it to the `TOOLS` tuple. If it cannot change
files, add it to `READ_ONLY_TOOLS` too.

**3. Add a branch.** In `service.py`, inside `_execute_tool`, add an `if tool == "your_tool":`
branch that calls your function and returns a `ToolResponse`. Add any new parameters to
that function's signature — it is the long list at the top.

**4. Describe it to the AI.** In `schema.py`, add an entry to `TOOLS` with the name,
a description, and each parameter. This is what the model actually reads.

**5. Expose it.** In `mcp/tools.py`, write the small function the server calls, and add it
to `TOOL_FUNCTIONS` at the bottom. If it belongs in the command line too, add a subcommand
in `cli/main.py`.

The tests in `tests/test_surfaces.py` compare all these lists against each other. If you
forget one, they will fail and name it.

---

## Words used in this codebase

**Source** — a folder being read. There is one kind now (`LocalRepository`); the name is
kept because the functions take it as an argument.

**Tool** — one operation an AI can ask for, like `read` or `write_file`. There are
fourteen.

**Surface** — one way of reaching the tools: the CLI, the MCP server, the Python class, or
a framework adapter.

**Envelope** — the fixed JSON wrapper around every answer. `schema_version` in it changes
only if the shape breaks.

**Redaction** — replacing a secret with `[REDACTED:kind]` before the answer leaves the
machine. It runs on the way out, so what is stored on disk is never altered.

**Revision** — a short fingerprint of a file's contents. An agent reads a file, gets a
revision, and passes it back when writing. If the file changed in between, the write is
refused rather than overwriting someone else's work.

---

## Reading the tests

The tests are the best description of what the code promises.

| File | Covers |
| --- | --- |
| `test_core.py` | reading, trees, search, limits |
| `test_write.py` | creating, editing, moving, deleting |
| `test_write_robustness.py` | read-only files, full disks, stale revisions |
| `test_encoding.py` | cp1252, UTF-8, UTF-16 and byte-order marks |
| `test_line_range.py` | reading part of a file |
| `test_redact.py` | which strings are masked and which are left alone |
| `test_surfaces.py` | the CLI and MCP server give the same answers |
| `test_layer.py` | schemas, handlers and framework adapters |

Run them with:

```bash
pip install -e ".[dev]"
python -m pytest
```

If you only want to check one thing, pass the file: `python -m pytest tests/test_write.py`.

---

## Two rules worth keeping

**`core/` never imports `mcp`, `cli` or `api`.** The work must not depend on how it is
delivered. If you find yourself wanting to import `service` inside `core/`, something is
in the wrong place.

**The core package has one dependency: `pathspec`.** The MCP server and the framework
adapters live behind extras, so somebody who only wants to read files does not install a
protocol server. `tests/test_layer.py` checks this still holds.
