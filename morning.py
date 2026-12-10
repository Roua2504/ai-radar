# morning.py - step 1.6: the whole Radar in one run.
#
# Windows runs this file by itself every morning (see README, "Every morning").
# It runs without a terminal window, so everything it prints goes into
# logs/morning.log instead - open that file to see what happened.
#
#   python morning.py      -> you can also run it by hand

import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

PROJECT = Path(__file__).parent
LOG_FILE = PROJECT / "logs" / "morning.log"
OLLAMA_APP = r"D:\Programs\Ollama\ollama app.exe"
OLLAMA_URL = "http://127.0.0.1:11434"

# The 3 steps, in order. Each is a separate Python program.
STEPS = ["collect_all.py", "summarise.py", "rank.py", "cards.py", "screenshots.py"]


def log(message):
    LOG_FILE.parent.mkdir(exist_ok=True)
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {message}"
    with open(LOG_FILE, "a", encoding="utf-8") as file:
        file.write(line + "\n")


def ollama_is_running():
    try:
        return httpx.get(OLLAMA_URL, timeout=3).status_code == 200
    except httpx.HTTPError:
        return False


def make_sure_ollama_runs():
    # In the morning Ollama may be closed: start it and wait until it answers.
    if ollama_is_running():
        return True
    log("Ollama is not running, starting it...")
    subprocess.Popen([OLLAMA_APP])
    for _ in range(60):
        time.sleep(2)
        if ollama_is_running():
            log("Ollama is ready.")
            return True
    log("ERROR: Ollama did not start after 2 minutes.")
    return False


def main():
    start = time.time()
    log("===== Morning run started =====")
    if not make_sure_ollama_runs():
        return

    for step in STEPS:
        # Run the step as its own program and keep everything it prints.
        result = subprocess.run(
            [sys.executable, step],
            cwd=PROJECT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},  # emojis and accents print safely
        )
        # Only keep the last lines in the log, so it stays short.
        last_lines = (result.stdout or "").strip().splitlines()[-12:]
        log(f"--- {step} (exit code {result.returncode})")
        for line in last_lines:
            log("    " + line)
        if result.returncode != 0:
            log("ERROR: " + (result.stderr or "").strip()[-500:])
            log("Stopped: the next steps need this one.")
            return

    log(f"===== Done in {(time.time() - start) / 60:.1f} minutes. "
        f"Open your page: streamlit run app.py =====")


if __name__ == "__main__":
    main()
