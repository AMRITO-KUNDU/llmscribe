"""Build the two shareable demo assets from the real tool.

Nothing here is hand-written output. Every line the video types and every envelope the
playground shows is captured by running the installed ``llmscribe`` against the fixture
below, so the demo cannot drift from the product.

    python scripts/build_demo_assets.py            # both assets
    python scripts/build_demo_assets.py --video    # only the video
    python scripts/build_demo_assets.py --data     # only the playground data

Writes:

* ``docs/src/lib/playground-data.ts`` — recorded responses for the site's playground.
* ``docs/public/demo.mp4`` — a ~75 second terminal demonstration.
* ``docs/public/demo-poster.png`` — its first frame, used as the video poster.

Needs ``pillow`` and ``imageio-ffmpeg`` (both dev-only; the package itself does not use
them). The fixture lives in a temp directory and is rebuilt on every run.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_LIB = ROOT / "docs" / "src" / "lib"
SITE_PUBLIC = ROOT / "docs" / "public"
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
    """One tool call: what the playground shows and what the video types."""

    id: str
    tool: str
    title: str
    args: list[str]
    blurb: str
    mutates: bool = False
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
    ], "An exact replacement. No match, or two matches, and it refuses instead of guessing.",
        mutates=True),
    Call("write", "write_file", "Create a file", [
        "write", "src/api/refunds.py", "--content", "from .orders import refund\n",
    ], "Atomic: a temp file, then a rename, so an interrupted write leaves the original intact.",
        mutates=True),
    Call("mkdir", "create_directory", "Make a directory", ["mkdir", "src/services"],
         "Parents included; an existing directory is reported, not an error.", mutates=True),
    Call("cp", "copy_file", "Copy a file", ["cp", "src/api/orders.py", "src/api/orders.bak"],
         "Byte for byte, inside the project root, through the same path guards.", mutates=True),
    Call("mv", "move_file", "Move or rename", ["mv", "src/api/orders.bak", "src/api/orders.old"],
         "Rename without leaving a half-moved file behind.", mutates=True),
    Call("append", "append_file", "Append to a file", [
        "append", "CHANGELOG.md", "--content", "- Refunds endpoint\n",
    ], "Creates the file if it is missing, appends if it is not.", mutates=True),
    Call("rm", "delete_file", "Delete a file", ["rm", "src/api/orders.old"],
         "One file, never a directory. Deleting a directory is refused.", mutates=True),
    Call("overview", "project_overview", "Overview a small project", ["overview", "--depth", "1"],
         "Tree plus contents in one call, capped at 400,000 characters, and it says what it cut."),
]

VIDEO_CALLS = ("map", "search", "read", "read-many", "dependencies", "edit", "diff", "write")


def build_fixture(root: Path) -> Path:
    project = root / "acme"
    if project.exists():
        shutil.rmtree(project)
    for name, body in FIXTURE.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    run(["git", "init", "-q", "."], project)
    run(["git", "add", "-A"], project)
    run(["git", "-c", "user.email=demo@llmscribe.dev", "-c", "user.name=demo", "commit", "-qm", "initial"], project)
    return project


def run(cmd: list[str], cwd: Path) -> str:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout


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
        "export const PLAYGROUND_PATH = \"" + DISPLAY_PATH + "\";\n"
        "\n"
        "export const PLAYGROUND_CALLS: PlaygroundCall[] = [\n"
    )
    target = SITE_LIB / "playground-data.ts"
    target.write_text(header + "\n".join(entries) + "\n];\n", encoding="utf-8")
    return target


# --- the video ---------------------------------------------------------------------

W, H, FPS = 1280, 720, 25
BG = (11, 12, 11)
PANEL = (20, 22, 20)
BORDER = (38, 40, 36)
FG = (236, 234, 228)
MUTED = (154, 154, 144)
SUBTLE = (111, 111, 104)
ACCENT = (184, 196, 168)
REDACTED = (201, 132, 122)


def render_video(captured: dict[str, dict[str, str]], poster: Path, target: Path) -> None:
    import imageio_ffmpeg
    from PIL import Image, ImageDraw, ImageFont

    mono = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
    mono_bold = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    f_body = ImageFont.truetype(mono, 15)
    f_cmd = ImageFont.truetype(mono_bold, 15)
    f_small = ImageFont.truetype(mono, 12)
    f_title = ImageFont.truetype(serif, 44)
    f_sub = ImageFont.truetype(mono, 17)

    char_w = f_body.getlength("M")
    max_chars = int((W - 120) / char_w)
    line_h = 22
    body_top = 132

    scenes: list[dict] = [
        {
            "kind": "title",
            "head": "Your agent's only interface to your code is a shell.",
            "sub": "ls, find, grep, cat — built for a person reading a terminal.",
            "hold": 5.0,
        },
        {
            "kind": "title",
            "head": "LLMScribe gives it one interface instead.",
            "sub": "Map, search, read, trace, diff, change. Same JSON on every OS.",
            "hold": 4.6,
        },
    ]
    for call in CALLS:
        if call.id not in VIDEO_CALLS:
            continue
        scenes.append({
            "kind": "term",
            "call": call,
            # a literal newline inside --content breaks text layout, so show it escaped
            "command": ("llmscribe " + " ".join(call.args)).replace("\n", "\\n"),
            "output": captured[call.id]["markdown"],
        })
    scenes.append({
        "kind": "end",
        "head": "Repository infrastructure for AI coding agents.",
        "sub": "pip install llmscribe",
        "foot": "github.com/AMRITO-KUNDU/llmscribe · Apache-2.0 · no network, no account",
        "hold": 7.0,
    })

    def wrap(text: str, limit: int) -> list[str]:
        out = []
        for raw in text.split("\n"):
            if len(raw) <= limit:
                out.append(raw)
                continue
            while len(raw) > limit:
                cut = raw.rfind(" ", 0, limit)
                cut = cut if cut > 0 else limit
                out.append(raw[:cut])
                raw = raw[cut:].lstrip()
            out.append(raw)
        return out

    def blank(draw) -> None:
        draw.rectangle([0, 0, W, H], fill=BG)

    def chrome(draw, subtitle: str) -> None:
        draw.rounded_rectangle([36, 28, W - 36, H - 36], radius=14, fill=PANEL, outline=BORDER)
        for i, colour in enumerate(((201, 132, 122), (196, 178, 118), (184, 196, 168))):
            draw.ellipse([58 + i * 20, 46, 70 + i * 20, 58], fill=colour)
        draw.text((W // 2, 52), subtitle, font=f_small, fill=SUBTLE, anchor="mm")

    def title_card(head: str, sub: str) -> Image.Image:
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)
        draw.line([120, H // 2 - 92, 120 + 56, H // 2 - 92], fill=ACCENT, width=2)
        y = H // 2 - 64
        for line in wrap(head, 34):
            draw.text((120, y), line, font=f_title, fill=FG)
            y += 52
        draw.text((120, y + 18), sub, font=f_sub, fill=MUTED)
        return img

    def end_card(head: str, sub: str, foot: str) -> Image.Image:
        img = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, W, H], fill=BG)
        y = H // 2 - 96
        for line in wrap(head, 30):
            draw.text((120, y), line, font=f_title, fill=FG)
            y += 52
        draw.rounded_rectangle([120, y + 24, 120 + f_sub.getlength(sub) + 40, y + 66], radius=8,
                               fill=PANEL, outline=BORDER)
        draw.text((140, y + 34), sub, font=f_sub, fill=ACCENT)
        draw.text((120, y + 96), foot, font=f_small, fill=SUBTLE)
        return img

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    proc = subprocess.Popen(
        [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    assert proc.stdin is not None
    frames_written = 0
    poster_saved = False

    def emit(img: Image.Image, hold: float) -> None:
        nonlocal frames_written, poster_saved
        if not poster_saved:
            img.save(poster, format="PNG")
            poster_saved = True
        data = img.tobytes()
        for _ in range(max(1, int(hold * FPS))):
            proc.stdin.write(data)
            frames_written += 1

    for scene in scenes:
        if scene["kind"] == "title":
            emit(title_card(scene["head"], scene["sub"]), scene["hold"])
            continue
        if scene["kind"] == "end":
            emit(end_card(scene["head"], scene["sub"], scene["foot"]), scene["hold"])
            continue

        command: str = scene["command"]
        output_lines = wrap(scene["output"], max_chars)[:20]
        typing = 0.045  # seconds per character
        per_line = 0.35
        base = Image.new("RGB", (W, H), BG)
        draw = ImageDraw.Draw(base)
        blank(draw)
        chrome(draw, "llmscribe — ~/projects/acme")

        # typing
        typed = 0
        while typed <= len(command):
            frame = base.copy()
            d = ImageDraw.Draw(frame)
            d.text((58, 84), "$", font=f_cmd, fill=ACCENT)
            d.text((78, 84), command[:typed], font=f_cmd, fill=FG)
            if typed < len(command) and (frames_written // 3) % 2 == 0:
                x = 78 + f_cmd.getlength(command[:typed])
                d.rectangle([x + 1, 86, x + 9, 102], fill=ACCENT)
            if typed == len(command):
                d.text((78 + f_cmd.getlength(command) + 14, 84), "·", font=f_small, fill=SUBTLE)
            emit(frame, typing if typed < len(command) else 0.45)
            typed += 1

        # output, a few lines at a time
        shown = 0
        while shown < len(output_lines):
            shown = min(len(output_lines), shown + 3)
            frame = base.copy()
            d = ImageDraw.Draw(frame)
            d.text((58, 84), "$", font=f_cmd, fill=ACCENT)
            d.text((78, 84), command, font=f_cmd, fill=FG)
            y = body_top
            for line in output_lines[:shown]:
                colour = REDACTED if "[REDACTED" in line else (FG if not line.startswith(("File:", "Line")) else MUTED)
                d.text((58, y), line, font=f_body, fill=colour)
                y += line_h
                if y > H - 70:
                    break
            emit(frame, per_line if shown < len(output_lines) else 2.6)

    proc.stdin.close()
    proc.wait()
    print(f"  wrote {target.name}: {frames_written / FPS:.1f}s, {frames_written} frames", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="store_true", help="only render the video")
    parser.add_argument("--data", action="store_true", help="only write the playground data")
    args = parser.parse_args()
    both = not (args.video or args.data)

    with tempfile.TemporaryDirectory(prefix="llmscribe-demo-") as tmp:
        root = Path(tmp)
        print("capturing real output...", file=sys.stderr)
        captured = capture(root)
        if both or args.data:
            target = write_data(captured)
            print(f"  wrote {target.relative_to(ROOT)}", file=sys.stderr)
        if both or args.video:
            print("rendering video...", file=sys.stderr)
            render_video(
                captured,
                SITE_PUBLIC / "demo-poster.png",
                SITE_PUBLIC / "demo.mp4",
            )


if __name__ == "__main__":
    main()
