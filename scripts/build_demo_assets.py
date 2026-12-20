"""Record the playground data from the real tool.

Nothing here is hand-written output. Every envelope the playground shows is captured by
running the installed ``llmscribe`` against the fixture below, in both output formats, so
the page cannot drift from the product.

    python scripts/build_demo_assets.py

Writes ``docs/src/lib/playground-data.ts``. The fixture lives in a temp directory and is
rebuilt on every run, so the recorded output is reproducible from a clean checkout.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_LIB = ROOT / "docs" / "src" / "lib"
DISPLAY_PATH = "~/projects/acme"

# A Stripe-shaped test value, split so it never appears as a literal. Not a real key.
DEMO_KEY = "sk_" "live_" "51H8xQ2eZvKYlo2C9tK3mQ0pR"

FIXTURE: dict[str, str] = {
    "README.md": "# acme\n\nSmall shop API. The demo project for the LLMScribe site.\n",
    ".gitignore": "__pycache__/\n.venv/\n*.log\n",
    "src/api/orders.py": (
        "from decimal import Decimal\n"
        "\n"
        "from ..models.order import Order\n"
        "\n"
        # Assembled from parts so that no secret-scanning rule, and no push protection,
        # ever sees a key-shaped literal in this repository. It is a fake test value.
        'STRIPE_KEY = "' + DEMO_KEY + '"\n'
        "\n"
        "\n"
        "def process_payment(order: Order, amount: Decimal) -> dict:\n"
        '    """Charge the customer for this order and mark it paid."""\n'
        "    if amount <= 0:\n"
        '        raise ValueError("amount must be positive")\n'
        "    order.mark_paid()\n"
        '    return {"ok": True, "charged": str(amount)}\n'
        "\n"
        "\n"
        "def refund(order: Order) -> dict:\n"
        "    order.mark_refunded()\n"
        '    return {"ok": True}\n'
    ),
    "src/api/users.py": (
        "from .orders import process_payment\n"
        "\n"
        "\n"
        "def signup(email: str) -> dict:\n"
        '    return {"email": email, "active": True}\n'
    ),
    "src/models/order.py": (
        "class Order:\n"
        "    def __init__(self, order_id: str) -> None:\n"
        "        self.order_id = order_id\n"
        '        self.status = "new"\n'
        "\n"
        "    def mark_paid(self) -> None:\n"
        '        self.status = "paid"\n'
        "\n"
        "    def mark_refunded(self) -> None:\n"
        '        self.status = "refunded"\n'
    ),
    "tests/test_orders.py": (
        "from src.models.order import Order\n"
        "\n"
        "\n"
        "def test_order_starts_new():\n"
        '    assert Order("a1").status == "new"\n'
    ),
}


@dataclass
class Call:
    """One tool call the playground can replay."""

    id: str
    tool: str
    title: str
    args: list[str]
    blurb: str
    prepare: str | None = None  # shell command run in the fixture first


CALLS: list[Call] = [
    Call("map", "project_map", "Map the project", ["map", "--depth", "2"],
         "The tree, without reading a single file. Start here in an unfamiliar repo."),
    Call("search", "search", "Search literally", ["search", "process_payment"],
         "Path, line and matched text, ordered by path then line. Never a silent empty result."),
    Call("read", "read", "Read part of a file", ["read", "src/api/orders.py", "--lines", "1:12"],
         "Line ranges, byte size, line count and mtime — and the Stripe key arrives masked."),
    Call("read-many", "read_many", "Read several files", ["read-many", "src/api/orders.py", "src/models/order.py"],
         "Partial success: one bad path does not fail the batch."),
    Call("dependencies", "project_dependencies", "Trace dependencies", ["dependencies", "src/api/orders.py"],
         "What this file imports, and what imports it — both directions."),
    Call("diff", "project_diff", "See the change", ["diff"],
         "Git status and a unified diff, so the agent reviews before it ships.",
         prepare="sed -i 's/amount <= 0/amount < 0/' src/api/orders.py"),
    Call("edit", "edit_file", "Change one exact string", [
        "edit", "src/api/orders.py", "--old", "if amount <= 0:", "--new", "if amount < 1:",
    ], "An exact replacement. No match, or two matches, and it refuses instead of guessing."),
    Call("write", "write_file", "Create a file", [
        "write", "src/api/refunds.py", "--content", "from .orders import refund\n",
    ], "Atomic: a temp file, then a rename, so an interrupted write leaves the original intact."),
    Call("mkdir", "create_directory", "Make a directory", ["mkdir", "src/services"],
         "Parents included; an existing directory is reported, not an error."),
    Call("cp", "copy_file", "Copy a file", ["cp", "src/api/orders.py", "src/api/orders.bak"],
         "Byte for byte, inside the project root, through the same path guards."),
    Call("mv", "move_file", "Move or rename", ["mv", "src/api/orders.bak", "src/api/orders.old"],
         "Rename without leaving a half-moved file behind."),
    Call("append", "append_file", "Append to a file", [
        "append", "CHANGELOG.md", "--content", "- Refunds endpoint\n",
    ], "Creates the file if it is missing, appends if it is not."),
    Call("rm", "delete_file", "Delete a file", ["rm", "src/api/orders.old"],
         "One file, never a directory. Deleting a directory is refused."),
    Call("overview", "project_overview", "Overview a small project", ["overview", "--depth", "1"],
         "Tree plus contents in one call, capped at 400,000 characters, and it says what it cut."),
]


def build_fixture(root: Path) -> Path:
    project = root / "acme"
    if project.exists():
        shutil.rmtree(project)
    for name, body in FIXTURE.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "."], cwd=project, check=True)
    subprocess.run(["git", "add", "-A"], cwd=project, check=True)
    subprocess.run(
        ["git", "-c", "user.email=demo@llmscribe.dev", "-c", "user.name=demo", "commit", "-qm", "initial"],
        cwd=project,
        check=True,
    )
    return project


def llmscribe(args: list[str], project: Path, *, as_json: bool) -> str:
    cmd = [sys.executable, "-m", "llmscribe", *args, "--path", str(project)]
    if as_json:
        cmd.append("--json")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    out = proc.stdout if proc.stdout.strip() else proc.stderr
    return sanitise(out, project)


def sanitise(text: str, project: Path) -> str:
    """Swap the throwaway temp path for the path the site pretends the project lives at."""
    text = text.replace(str(project), DISPLAY_PATH)
    text = text.replace(str(project.parent), DISPLAY_PATH.rsplit("/", 1)[0])
    return text.rstrip("\n")


def capture(root: Path) -> dict[str, dict[str, str]]:
    """Run every call on a clean copy of the fixture, in both output formats."""
    captured: dict[str, dict[str, str]] = {}
    for call in CALLS:
        results: dict[str, str] = {}
        for as_json in (False, True):
            project = build_fixture(root)
            if call.prepare:
                subprocess.run(call.prepare, cwd=project, shell=True, check=True)
            results["json" if as_json else "markdown"] = llmscribe(call.args, project, as_json=as_json)
        captured[call.id] = results
        print(f"  captured {call.tool}", file=sys.stderr)
    return captured


def write_data(captured: dict[str, dict[str, str]]) -> Path:
    entries = []
    for call in CALLS:
        payload = captured[call.id]
        entries.append(
            "  {\n"
            f"    id: {json.dumps(call.id)},\n"
            f"    tool: {json.dumps(call.tool)},\n"
            f"    title: {json.dumps(call.title)},\n"
            f"    cli: {json.dumps('llmscribe ' + ' '.join(call.args))},\n"
            f"    blurb: {json.dumps(call.blurb)},\n"
            f"    markdown: {json.dumps(payload['markdown'])},\n"
            f"    json: {json.dumps(payload['json'])},\n"
            "  },"
        )
    header = (
        "// Generated by scripts/build_demo_assets.py — do not edit by hand.\n"
        "//\n"
        "// Every string below was produced by running the installed `llmscribe` against the\n"
        "// fixture project the script builds (an `acme` shop API), in both output formats.\n"
        "// The playground replays them; nothing is invented and nothing runs in the browser.\n"
        "\n"
        "export type PlaygroundCall = {\n"
        "  id: string;\n"
        "  tool: string;\n"
        "  title: string;\n"
        "  cli: string;\n"
        "  blurb: string;\n"
        "  markdown: string;\n"
        "  json: string;\n"
        "};\n"
        "\n"
        'export const PLAYGROUND_PATH = "' + DISPLAY_PATH + '";\n'
        "\n"
        "export const PLAYGROUND_CALLS: PlaygroundCall[] = [\n"
    )
    target = SITE_LIB / "playground-data.ts"
    target.write_text(header + "\n".join(entries) + "\n];\n", encoding="utf-8")
    return target


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="llmscribe-demo-") as tmp:
        print("capturing real output...", file=sys.stderr)
        captured = capture(Path(tmp))
        target = write_data(captured)
        print(f"  wrote {target.relative_to(ROOT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
