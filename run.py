#!/usr/bin/env python3
"""Cross-platform launcher for the AI-Controlled Library workflow app.

Use this on Windows (or anywhere you prefer Python over the bash script):

    python run.py

It installs the requirements into the current environment and then launches
`streamlit run app.py`.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    print("📚 AI-Controlled Library — workflow launcher")

    print("→ Installing dependencies ...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet", "-r", str(ROOT / "requirements.txt")],
        check=True,
    )

    print("→ Running the validation gate (pytest) ...")
    result = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=str(ROOT))
    if result.returncode == 0:
        print("✅ All tests passed.")
    else:
        print("⚠️  Tests failed — launching anyway so you can inspect (see stage 4).")

    print("→ Launching Streamlit …  (Ctrl+C to stop)")
    return subprocess.run(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py")],
        cwd=str(ROOT),
    ).returncode


if __name__ == "__main__":
    raise SystemExit(main())
