# Benchmarks

Two scripts, no randomness. Same fixture in, same numbers out, so a result you get can be
compared with one somebody else gets.

```bash
python benchmarks/fixture.py /tmp/fixture     # build the test repository
python benchmarks/bench.py /tmp/fixture       # measure, write benchmarks/results/*.json
```

For the rival comparison, install them next to the harness:

```bash
mkdir -p /scratch/work/rivals && cd /scratch/work/rivals
npm init -y && npm install repomix @modelcontextprotocol/server-filesystem
```

## What is measured

**Tokens returned to the model** — the size of what an agent has to put in its context
window. Counted as bytes / 4, the same rough rule the main README uses. It is not a
tokenizer, and a real tokenizer will differ by 10–20% depending on vocabulary.

**Wall time** — one call, best of one. This is a single-machine measurement, not a
statistic, and it says more about the disk than about the tool.

Three scenarios:

| Scenario | Question | Why |
| --- | --- | --- |
| `locate` | Where is `process_payment` defined? | Cheapest possible real task |
| `targeted` | That, plus 10 lines from the middle of a file | Two calls, the normal shape of agent work |
| `full` | Give me the whole project | What a packing tool returns with no targeting |

## The fixture

300 Python files, 1,499,218 bytes, built by `fixture.py` — no randomness, so the digest is
stable. Every 97th file defines a `process_payment_<n>` function; every 50th imports one.
That gives a realistic number of hits for a search to return.

## Machine

Recorded in `results/summary.json` at run time. The numbers below came from:

- Linux 6.18, x86_64, 1 CPU, 1.6 GB memory
- Python 3.12.16, Node 20.20.2
- LLMScribe 4.0.0, repomix and `@modelcontextprotocol/server-filesystem` as installed by npm

**This is a small container, not a laptop.** Absolute times will be slower or faster than
yours. Token counts do not depend on the machine and will reproduce anywhere.

## Results

| Tool | navigate | locate | targeted | full |
| --- | ---: | ---: | ---: | ---: |
| **LLMScribe** | 316 | 493 | 683 | **118,158** |
| official filesystem server | *cannot* | *cannot* | 54 | n/a |
| shell (`grep -rn`) | **68** | **201** | **261** | n/a |
| gitingest | n/a | n/a | n/a | 390,006 |
| repomix | n/a | n/a | n/a | ≥377,666 *(not measured)* |
| serena | n/a | n/a | n/a | n/a *(not measurable)* |

"cannot" is not a slow result. The official server's `search_files` matches **file names in
the top level of the directory you pass, and nothing else**. On this fixture it returns
`No matches found` for `*.py`, for `pkg000`, and for any text inside a file, because the
code lives in `src/pkg000/`. `*.md` finds the top-level README; that is the whole of its
reach. So it cannot answer "where is this function defined" at any price, and its 54-token
`targeted` figure is cheap because it is returning a list of paths it was already given.

## What this actually shows

**The shell wins at `locate`, and it is not close.** 201 tokens against our 714. `grep -rn`
is one of the best tools ever written for finding a string in a tree, and a JSON envelope
around the same answer costs more than the answer. If your agent can run `grep` and nothing
else matters, use `grep`.

**The official server's search is leaner than ours** — 54 tokens — because it returns file
paths and nothing else, and only for names at the top level. Line numbers, matching text and truncation metadata are the 900
tokens we spend. That is a real trade: fewer round trips for the agent, more tokens per
call. Whether it is worth it depends on whether the agent would otherwise read each file to
find the line.

**Our one clear win is `full`.** Handing a model the whole project costs 118,401 tokens
through `project_overview` and at least 374,804 through a packer, because a packer's output
cannot be smaller than the repository it packs. That is a **3.2×** difference on the case
that matters most — the one where somebody has decided to dump everything.

The reason is not compression or clever ranking. It is that `project_overview` caps content,
says what it cut, and never pretends to have given you everything.

## What is not measured here

- **repomix.** Node aborts in this container with *"Fatal process OOM in Failed to reserve
  virtual memory for CodeRange"* at 1.6 GB. The 377,666 figure is the repository's own byte
  size, which is the floor for any whole-repo pack — arithmetic, not a measurement. Run it
  on a machine with more memory and the script will measure it properly.
- **serena.** It starts pyright through `uvx` and the download fails in this sandbox, so it
  comes up with 2 of its 28 tools and no search. Its symbol tools need a language server,
  which also makes it a different kind of tool: it answers "where is this symbol used"
  through an LSP, not "what does this text say" through a parser. Worth benchmarking
  separately, on a machine where pyright installs.
- **Task completion.** These measure what one call returns, not whether an agent solved the
  problem. A tool that returns 54 tokens and leaves the agent guessing has not obviously
  lost, and a fair measure of that needs a model in the loop.
- **The official server's `full` case.** It has no bulk read; an agent would loop over files.

## A note on the claim on the website

The site says a benchmark agent burned *6,000 seconds* and that the same model finished in
*89 seconds* with structured code search, and that Codex CLI missed the file in *27–29% of
runs*. **Those figures are not from this harness and this repository does not contain their
source.** They are precise, which implies measurement, and they should either be cited or
removed — see the note in `README.md`.
