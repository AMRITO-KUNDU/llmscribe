# Vision

LLMScribe exists to be **the filesystem layer AI agents are missing** — and nothing else.

## The problem it solves

An agent that wants to look at code has exactly one interface: the shell. `ls`, `find`,
`grep`, `cat`, `dir`, `Select-String`. Those commands were designed for a human reading
a terminal. They print columns and colour, they sort differently by locale, they report
errors on the same stream as results, and they are not the same commands on Linux, macOS
and Windows.

So the agent spends its budget re-parsing text, and what it learns on your laptop does
not transfer to CI or to a contributor's Windows machine.

LLMScribe replaces that with one structured interface: a directory tree, a literal
search that reports what it found, a dependency graph, file reads with line ranges, a Git
diff — and the write operations an agent needs to actually change code: create a file,
replace an exact substring, make a directory, rename, delete. Same operations, same JSON,
same bytes, on every OS.

The goal is that a person building an agent never writes operating-system-specific file
handling again. No `ls` on one platform and `dir` on another, no locale-dependent sort
order, no re-parsing text to find out what a directory contains. One dependency, one
interface, every platform.

A note on adapters: five exist because five frameworks were asked for. No more will be
added without someone asking for one. `tool_schemas()` and `handlers()` are the general
answer, and they are ten lines of code for anyone who needs a sixth.

The same input always produces the same bytes. That is the whole point — an agent can
rely on it, and a human can audit it.

## What is in scope

- Repeatable extraction: trees, file contents, search, dependencies, diffs.
- Writing: create, edit, move, delete and make directories, with the same path checks
  the read side uses.
- Masking secrets in everything it returns, by default.
- Context control that cuts but never chooses: depth limits, line ranges and hard caps that
  say what they dropped.
- A local-first design: your code is read from disk and never uploaded.
- One core with several surfaces: CLI, MCP server, desktop GUI, Python API.
- Doing a few things precisely, with explicit limits and stable error codes.
- Documentation that makes the behaviour predictable.

## What is explicitly out of scope

These come up often. They are not "not yet" — they are decisions:

- **AI features of any kind.** No summaries, no generated answers, no "explain this
  file". LLMScribe supplies context; the model supplies the intelligence.
- **Embeddings, semantic search, or relevance ranking.** Ranking is a guess, and a
  guess is not reproducible. Search here is exact and ordered.
- **A hosted service or any network call.** No accounts, no telemetry, no cloud
  fetching of repositories.
- **Being a general Git client.** `project_diff` reports status and diffs; it is not
  a replacement for `git`.
- **Multi-repository or monorepo-wide orchestration.** One project directory per call.
- **Shell or command execution.** No `run`, no `exec`, no terminal. A layer that can also
  run `rm -rf` is a different product with a different risk profile, and every rival that
  has one had to build an allowlist to make it survivable.
- **Being an IDE or an editor.** No LSP, no diagnostics, no symbol graph beyond static
  import parsing. `project_dependencies` reads imports; it does not understand types.
- **Being an agent.** LLMScribe does not decide what to write. It executes what it is
  asked and reports what happened.

## Writing is part of the layer

An earlier version of this document said LLMScribe would not edit code. That was wrong:
it turned a filesystem layer into a file viewer. An agent asked to fix a bug has to change
a file, and if the layer cannot do that, the person building the agent falls back to shell
commands and the whole problem returns.

So writing is in scope. What stays out is *deciding* what to write — the layer performs
operations, it does not choose them. That is the agent's job, and the model's.

Every write goes through the same guards as a read: no absolute paths, no `..` segments,
no symlinks, nothing outside the project root. Writes are atomic, so an interrupted write
leaves the original file intact rather than a half-written one. An edit is an exact string
replacement, so it fails loudly when the file has moved on instead of silently changing
the wrong place.

## Secrets are masked by default

LLMScribe's job is to put code in front of a model, which makes it the last place a
credential should pass unmasked. A hardcoded key in `src/config.py` would otherwise
travel to whatever provider the agent is talking to.

So redaction is **on by default** on every surface, including the MCP server. There is a
`--no-redact` escape hatch on the CLI and `redact=False` in the Python API, but an agent
cannot turn it off: a model that can see raw secrets will eventually read one.

Matching is deliberately conservative — high-confidence token shapes only, each with a
fixed replacement, so the output stays repeatable and ordinary code is not mangled. When
something is masked the result says so, in `metadata.redacted`. Silence would be
indistinguishable from "no secrets here".

## Two flags we cut, and why judgement was the problem

Version 4.0.0 removed `--compress` and `--max-tokens`. Both were in scope once, both
shipped, and both are gone. They are worth writing down because each broke the project's
own rules in a different way, and the reasons still decide what is in scope.

**`--compress`** (removed in 4.0.0) rewrote a Python file through the standard library
parser, keeping signatures and docstrings and dropping bodies. It looked repeatable — the
transform was fixed and a file that would not parse came back untouched — but the output
was not the file. An agent that edits what it is given writes a signature back over a
body, and the result is valid Python with the function gone. A transform that is
repeatable and still loses the thing being edited is not a saving.

**`--max-tokens`** (removed in 4.0.0) looked like a budget and behaved like a choice. It
spent a budget in alphabetical path order, so a tight budget bought `.github/`,
`CHANGELOG.md` and `README.md` and never reached `src/`. Measured before it was cut: 60
tokens across three files kept one, and it was `aaa.py`.

What replaced them is narrower and honest. `--depth` bounds the tree, `--lines` reads
part of one file, and `project_overview` caps content at 400,000 characters and lists the
files it dropped. Every one of these is a limit the caller sets, not a judgement the tool
makes. Anything that selects *which* content matters — summarising, ranking, embedding,
compressing — stays out of scope, however much context it would save.

## Limits are limits, not selections

The rule that killed `--max-tokens` governs anything that might replace it: a limit may
cut, but it may not choose. Depth, line ranges and character caps all behave that way —
they are stated up front, they apply to everything, and the result says when one was hit
(`truncated`, `truncation_note`, `omitted_files`).

The moment files are chosen by relevance, likelihood or "importance", the tool is
ranking, and ranking is what this project exists to avoid. A predictable cut beats an
unpredictable selection, because the caller can always raise the limit or read a specific
file.

No surface estimates token counts. A count needs a model-specific vocabulary, and adding
one would make the same file cost different amounts depending on which model you meant.
The benchmark harness divides bytes by four only so that tools can be compared with each
other, and it says so where the numbers are published.

## How a proposal is judged

A feature request is evaluated against four questions:

1. Does it stay repeatable — same input, same output?
2. Does it work entirely locally?
3. Does it remove a step the agent or user would otherwise do by hand?
4. Can it be expressed with the existing limits and error model, without a new concept?

A "no" to any of the first three usually means no. The fourth is negotiable.

Proposals that fail these tests are still welcome — they often point at a real problem
that has a smaller, in-scope answer. Say what you are trying to achieve, not only the
shape of the solution you have in mind.
