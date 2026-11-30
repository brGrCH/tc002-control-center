"""Run the same browser regression fixture locally and in GitHub Actions."""

from functools import partial
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
from shutil import which
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("German desktop", "1440,1000", ""),
    ("German compact dark", "760,900", "?theme=dark"),
    ("English", "1440,1000", "?language=en"),
    ("English fallback", "1100,920", "?language=fr"),
    ("Features desktop", "1440,1000", "?features=1"),
    ("Features compact English", "760,900", "?features=1&language=en&theme=dark"),
    ("Roadmap workflows", "1280,900", "?roadmap=1"),
    ("Review at 390 px German", "520,900", "?review=1"),
    ("Review at 390 px English", "520,900", "?review=1&language=en&theme=dark"),
)
RESULT = re.compile(r'<output id="result">(.*?)</output>', re.DOTALL)


class FixtureHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        route = urlsplit(self.path).path
        if route == "/qa-panel.html" or re.fullmatch(
            r"/custom_components/tc002_control_center/frontend/[\w.-]+\.(?:js|css)", route,
        ):
            super().do_GET()
        else:
            self.send_error(404)

    def log_message(self, *_):
        pass


def browser_binary():
    if override := os.environ.get("TC002_BROWSER"):
        if path := which(override):
            return path
        raise SystemExit("TC002_BROWSER must point to an executable browser.")
    for name in ("google-chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge", "chrome"):
        if path := which(name):
            return path
    for path in (
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    ):
        if path.is_file():
            return str(path)
    raise SystemExit("Install Chrome, Chromium or Edge, or set TC002_BROWSER.")


def run_case(browser, base_url, size, query):
    # A first fresh profile can occasionally fail to start. An actual fixture failure is returned immediately.
    for _ in range(2):
        with TemporaryDirectory(prefix="tc002-browser-", ignore_cleanup_errors=True) as profile:
            try:
                result = subprocess.run([
                    browser, "--headless", "--disable-gpu", "--no-first-run", "--disable-background-networking",
                    "--virtual-time-budget=21000", f"--window-size={size}", f"--user-data-dir={profile}",
                    "--dump-dom", f"{base_url}/qa-panel.html{query}",
                ], capture_output=True, timeout=45, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            except subprocess.TimeoutExpired:
                detail = "browser startup or test timed out"
                continue
            html = result.stdout.decode("utf-8", errors="replace")
            match = RESULT.search(html)
            if match and match[1]:
                return unescape(match[1])
            stderr = result.stderr.decode("utf-8", errors="replace").strip().splitlines()
            detail = stderr[-1] if stderr else f"browser exited with status {result.returncode}"
    return f"FAIL missing fixture result ({detail})"


def main():
    browser = browser_binary()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(FixtureHandler, directory=ROOT)) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f"http://127.0.0.1:{server.server_port}"
            passed = 0
            for name, size, query in CASES:
                result = run_case(browser, base_url, size, query)
                print(f"{name}: {result}", flush=True)
                passed += result.startswith("PASS ")
        finally:
            server.shutdown()
            thread.join()
    print(f"Browser cases passed: {passed}/{len(CASES)}")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
