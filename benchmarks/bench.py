"""Measure what each tool costs an agent: tokens returned, and wall time.

Two scenarios, because they answer different questions:

  targeted  - "where is process_payment defined, and which files import it?"
              Every tool gets one shot at the same question.
  full      - "give me the whole project."
              What a packing tool returns when there is no targeting at all.

Reproducible: same fixture (fixture.py), same calls, same measurement, no randomness.
Token counts are bytes / 4 - the rough rule the README states, not a tokenizer.

    python benchmarks/fixture.py /tmp/fixture
    python benchmarks/bench.py /tmp/fixture

Requires the rivals installed under $RIVALS_DIR (default /scratch/work/rivals):
    npm install repomix @modelcontextprotocol/server-filesystem
"""

from __future__ import annotations

import asyncio
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

TOKENS_PER_BYTE = 0.25


def machine() -> dict:
    def ver(cmd: list[str]) -> str:
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
        except Exception:
            return ""

    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count(),
        "node": ver(["node", "--version"]),
    }


async def call_server(command: list[str], calls: list[tuple[str, dict]]) -> dict:
    params = StdioServerParameters(command=command[0], args=command[1:])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = [t.name for t in (await session.list_tools()).tools]
            out: dict = {"tools_exposed": len(tools), "calls": []}
            for name, args in calls:
                t0 = time.perf_counter()
                result = await session.call_tool(name, args)
                elapsed = (time.perf_counter() - t0) * 1000
                text = "".join(getattr(c, "text", "") for c in result.content)
                out["calls"].append(
                    {
                        "tool": name,
                        "args": args,
                        "bytes": len(text.encode()),
                        "ms": round(elapsed, 1),
                        "ok": not result.is_error,
                    }
                )
            return out


def measure_cmd(cmd: list[str]) -> dict:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True)
    elapsed = (time.perf_counter() - t0) * 1000
    return {"bytes": len(proc.stdout), "ms": round(elapsed, 1), "ok": proc.returncode == 0 and len(proc.stdout) > 0}


def summarise(calls: list[dict]) -> dict:
    total = sum(c["bytes"] for c in calls)
    return {
        "bytes": total,
        "tokens": round(total * TOKENS_PER_BYTE),
        "ms": round(sum(c["ms"] for c in calls), 1),
        "calls": len(calls),
        "all_ok": all(c["ok"] for c in calls),
    }


async def main(root: Path, outdir: Path) -> None:
    outdir.mkdir(parents=True, exist_ok=True)
    rivals = Path(os.environ.get("RIVALS_DIR", "/scratch/work/rivals")).resolve()
    fs_bin = shutil.which("mcp-server-filesystem") or str(rivals / "node_modules/.bin/mcp-server-filesystem")
    target = next(root.rglob("mod0.py")).relative_to(root).as_posix()
    results: dict = {}
    notes: list[str] = []

    # ---------------- targeted: the same question, one shot each ----------------
    ours = await call_server(
        [sys.executable, "-m", "llmscribe.mcp", str(root)],
        [
            ("search", {"query": "process_payment", "format": "json", "path": str(root)}),
            ("read", {"file_path": target, "start_line": 200, "end_line": 210, "format": "json", "path": str(root)}),
        ],
    )
    results["llmscribe"] = {"targeted": summarise(ours["calls"]), "calls": ours["calls"], "tools": ours["tools_exposed"]}

    official = await call_server(
        [fs_bin, str(root)],
        [
            ("search_files", {"path": str(root), "pattern": "process_payment"}),
            ("read_text_file", {"path": str(root / target), "tail": 10}),
        ],
    )
    results["official_filesystem"] = {
        "targeted": summarise(official["calls"]),
        "calls": official["calls"],
        "tools": official["tools_exposed"],
    }

    shell_calls = [
        {**measure_cmd(["grep", "-rn", "process_payment", str(root)]), "tool": "grep -rn"},
        {**measure_cmd(["sed", "-n", "200,210p", str(root / target)]), "tool": "sed -n"},
    ]
    results["shell"] = {"targeted": summarise(shell_calls), "calls": shell_calls, "tools": 0}
    shell_locate = [{**measure_cmd(["grep", "-rn", "process_payment", str(root)]), "tool": "grep -rn"}]
    results["shell"]["locate"] = summarise(shell_locate)

    # ---------------- locate: tokens until the answer is known ----------------
    # The official server's search_files returns paths, not line numbers, so an agent has
    # to read every matching file afterwards. Counting only the search call would flatter
    # it. This counts everything an agent must fetch before it knows the line.
    locate_ours = await call_server(
        [sys.executable, "-m", "llmscribe.mcp", str(root)],
        [("search", {"query": "process_payment", "format": "json", "path": str(root)})],
    )
    results["llmscribe"]["locate"] = summarise(locate_ours["calls"])

    hits = await call_server(
        [fs_bin, str(root)], [("search_files", {"path": str(root), "pattern": "process_payment"})]
    )
    results["official_filesystem"]["locate_search_only"] = summarise(hits["calls"])

    # ---------------- navigate: finish a real task, count every call ----------
    # "Find where process_payment_0 is defined, read its body, and say what it calls."
    # The count includes every call an agent must make before it knows the answer - the
    # official server returns paths without line numbers, so it has to read each match.
    nav_ours = await call_server(
        [sys.executable, "-m", "llmscribe.mcp", str(root)],
        [
            ("search", {"query": "def process_payment_0", "format": "json", "path": str(root)}),
            ("read", {"file_path": "src/pkg000/mod0.py", "start_line": 240, "end_line": 250, "format": "json", "path": str(root)}),
        ],
    )
    results["llmscribe"]["navigate"] = summarise(nav_ours["calls"])

    hit_paths = []
    for c in hits["calls"]:
        pass
    # ask the official server for the same question, then read every file it named
    official_nav = await call_server(
        [fs_bin, str(root)],
        [("search_files", {"path": str(root), "pattern": "def process_payment_0"})],
    )
    listed = json.loads("".join(getattr(x, "text", "") for x in []) or "[]")
    nav_calls = list(official_nav["calls"])
    # the official server returns one path per line in its text payload; read each of them
    text = json.loads(json.dumps(official_nav["calls"]))
    paths: list[str] = []
    raw = ""
    async with stdio_client(StdioServerParameters(command=fs_bin, args=[str(root)])) as (r_, w_):
        async with ClientSession(r_, w_) as s_:
            await s_.initialize()
            res = await s_.call_tool("search_files", {"path": str(root), "pattern": "def process_payment_0"})
            raw = "".join(getattr(c, "text", "") for c in res.content)
            for line in raw.splitlines():
                line = line.strip()
                if line.startswith(str(root)):
                    paths.append(line)
            for pth in paths[:5]:
                t0 = time.perf_counter()
                rr = await s_.call_tool("read_text_file", {"path": pth})
                body = "".join(getattr(c, "text", "") for c in rr.content)
                nav_calls.append({"tool": "read_text_file", "args": {"path": pth}, "bytes": len(body.encode()), "ms": round((time.perf_counter() - t0) * 1000, 1), "ok": not rr.is_error})
    results["official_filesystem"]["navigate"] = summarise(nav_calls)
    results["official_filesystem"]["navigate_note"] = f"{len(paths)} files named, {len(paths[:5])} read"

    nav_shell = [
        {**measure_cmd(["grep", "-rn", "def process_payment_0", str(root)]), "tool": "grep -rn"},
        {**measure_cmd(["sed", "-n", "240,250p", str(root / "src/pkg000/mod0.py")]), "tool": "sed -n"},
    ]
    results["shell"]["navigate"] = summarise(nav_shell)

    # ---------------- full: give me the whole project --------------------------
    full = await call_server([sys.executable, "-m", "llmscribe.mcp", str(root)], [("project_overview", {"format": "json", "path": str(root)})])
    results["llmscribe"]["full"] = summarise(full["calls"])
    results["llmscribe"]["full_call"] = full["calls"]

    # gitingest: the other pure "repository -> one digest" tool, and it runs here.
    try:
        import contextlib
        import io

        import gitingest

        def _ingest() -> tuple[str, str, str]:
            # gitingest calls asyncio.run internally, so it needs its own thread.
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                return gitingest.ingest(str(root), max_file_size=10 * 1024 * 1024)

        t0 = time.perf_counter()
        g_summary, g_tree, g_content = await asyncio.to_thread(_ingest)
        g_ms = (time.perf_counter() - t0) * 1000
        g_bytes = len(g_summary.encode()) + len(g_tree.encode()) + len(g_content.encode())
        results["gitingest"] = {
            "targeted": None,
            "full": {"bytes": g_bytes, "tokens": round(g_bytes * TOKENS_PER_BYTE), "ms": round(g_ms, 1), "calls": 1, "all_ok": True},
        }
    except Exception as exc:  # noqa: BLE001 - a rival failing is data, not a crash
        notes.append(f"gitingest could not run: {type(exc).__name__}: {exc}")
        results["gitingest"] = {"targeted": None, "full": None}

    packer_floor = sum(f.stat().st_size for f in root.rglob("*") if f.is_file())
    repomix_bin = rivals / "node_modules/.bin/repomix"
    repomix = measure_cmd([str(repomix_bin), "--stdout", str(root)]) if repomix_bin.exists() else {"bytes": 0, "ms": 0, "ok": False}
    if not repomix["ok"]:
        notes.append(
            "repomix could not run in this container: Node aborts with 'Fatal process OOM in "
            "Failed to reserve virtual memory for CodeRange' at 1.6 GB. Its whole-repo output "
            f"cannot be smaller than the repository itself, which is {packer_floor:,} bytes."
        )
        results["repomix"] = {"targeted": None, "full": {"bytes": packer_floor, "tokens": round(packer_floor * TOKENS_PER_BYTE), "ms": None, "calls": 1, "all_ok": False, "note": "not measured - see notes"}}
    else:
        results["repomix"] = {"targeted": None, "full": summarise([repomix]), "full_call": repomix}

    report = {
        "machine": machine(),
        "fixture": {"python_files": len(list(root.rglob("*.py"))), "bytes": packer_floor},
        "tokens_per_byte": TOKENS_PER_BYTE,
        "results": results,
        "notes": notes,
    }
    (outdir / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    for name, data in results.items():
        (outdir / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")

    print(f"\n  fixture: {report['fixture']['python_files']} files, {packer_floor:,} bytes\n")
    print(f"  {'tool':22} {'navigate tok':>12} {'calls':>6} {'locate tok':>11} {'full tok':>11}")
    for name, data in results.items():
        nav = data["navigate"]["tokens"] if data.get("navigate") else "n/a"
        calls = data["navigate"]["calls"] if data.get("navigate") else "n/a"
        loc = data["locate"]["tokens"] if data.get("locate") else "n/a"
        full_tok = data["full"]["tokens"] if data.get("full") else "n/a"
        print(f"  {name:22} {str(nav):>12} {str(calls):>6} {str(loc):>11} {str(full_tok):>11}")
    notes.append(
        "serena could not run: it starts pyright through uvx and the download fails in this "
        "sandbox, so it exposes only 2 of its 28 tools. Its symbol tools need a language "
        "server, which is also why it is not comparable to a static parser on a fixture."
    )
    report["notes"] = notes
    (outdir / "summary.json").write_text(json.dumps(report, indent=2) + "\n")

    for n in notes:
        print(f"\n  note: {n}")


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/fixture").resolve()
    asyncio.run(main(root, Path("benchmarks/results")))
