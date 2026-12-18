"""Build a deterministic repository to benchmark against.

Same input, same bytes, every time - so a result you get can be compared with one somebody
else gets. Nothing here is random.
"""

import sys
from pathlib import Path

FILES = 300
LINES = 60
TARGET = "process_payment"


def build(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    for i in range(FILES):
        pkg = root / "src" / f"pkg{i // 20:03d}"
        pkg.mkdir(parents=True, exist_ok=True)
        body = [f'"""Module {i}."""', "import os", ""]
        for n in range(LINES):
            body.append(f"def helper_{i}_{n}(value):")
            body.append(f'    """Helper {n} in module {i}."""')
            body.append(f"    return value + {n}")
            body.append("")
        if i % 97 == 0:
            body.append(f"def {TARGET}_{i}(amount, user):")
            body.append('    """Charge a user. Target for the benchmark."""')
            body.append(f"    return helper_{i}_0(amount)")
            body.append("")
        if i % 50 == 1:
            body.append(f"from pkg{(i - 1) // 20:03d}.mod{i - 1} import {TARGET}_{(i // 97) * 97}")
            body.append("")
        (pkg / f"mod{i}.py").write_text("\n".join(body) + "\n", encoding="utf-8")

    (root / ".gitignore").write_text("node_modules/\n*.log\n", encoding="utf-8")
    (root / "README.md").write_text("# fixture\n\nA synthetic project for benchmarking.\n", encoding="utf-8")
    return root


if __name__ == "__main__":
    out = build(Path(sys.argv[1] if len(sys.argv) > 1 else "fixture"))
    files = list(out.rglob("*.py"))
    total = sum(f.stat().st_size for f in files)
    print(f"  {len(files)} files, {total:,} bytes, {total / 4:,.0f} est. tokens")
