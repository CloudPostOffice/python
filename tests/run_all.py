"""
CloudPostOffice Python SDK — Integration test runner.

Mirrors the Node.js test/run-all.js structure: spawns child processes and
checks their output for expected signals, then reports pass/fail.

Setup:
    1. Copy .env.test and fill in your credentials.
    2. pip install -r requirements.txt
    3. python tests/run_all.py

Environment variables (loaded from .env.test at the repo root):
    CPO_TEST_POSTBOX_1_ID
    CPO_TEST_POSTBOX_1_SECRET
    CPO_TEST_POSTBOX_2_ID
    CPO_TEST_POSTBOX_2_SECRET
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time

# ── Load .env.test ────────────────────────────────────────────────────────────

_ENV_FILE = os.path.join(os.path.dirname(__file__), "..", ".env.test")

if os.path.exists(_ENV_FILE):
    with open(_ENV_FILE, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _, _val = _line.partition("=")
                _key = _key.strip()
                _val = _val.strip()
                if _key and _val and _key not in os.environ:
                    os.environ[_key] = _val

_REQUIRED = [
    "CPO_TEST_POSTBOX_1_ID",
    "CPO_TEST_POSTBOX_1_SECRET",
    "CPO_TEST_POSTBOX_2_ID",
    "CPO_TEST_POSTBOX_2_SECRET",
]
_missing = [k for k in _REQUIRED if not os.environ.get(k)]
if _missing:
    print(f"Missing env vars in .env.test: {', '.join(_missing)}", file=sys.stderr)
    sys.exit(1)

# Default to localhost for tests (mirrors Node.js behaviour)
if not os.environ.get("CPO_BASE_URL"):
    os.environ["CPO_BASE_URL"] = "http://localhost:3000"

passed = 0
failed = 0

PYTHON = sys.executable
TEST_DIR = os.path.dirname(__file__)


def section(title: str) -> None:
    print(f"\n{title}")
    print("-" * len(title))


def pass_test(label: str) -> None:
    global passed
    print(f"  PASS  {label}")
    passed += 1


def fail_test(label: str, reason: str = "") -> None:
    global failed
    print(f"  FAIL  {label}")
    if reason:
        for line in reason.splitlines():
            print(f"        {line}")
    failed += 1


# ── Subprocess helpers ────────────────────────────────────────────────────────

def _make_proc(script: str) -> subprocess.Popen:
    return subprocess.Popen(
        [PYTHON, "-u", os.path.join(TEST_DIR, script)],  # -u = unbuffered stdout/stderr
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=os.environ,
    )


def spawn_and_wait_for(
    script: str,
    ready_signal: str,
    timeout: float = 20.0,
) -> tuple[subprocess.Popen, list[str]]:
    """
    Spawn *script* and block until *ready_signal* appears in its output
    (or *timeout* seconds elapse, raising TimeoutError).

    Returns (proc, buf) where *buf* is the live shared list that the
    background reader thread continues to append to after this function
    returns.  Callers must NOT start a second reader on proc.stdout —
    use the returned buf to observe any further output.
    """
    proc = _make_proc(script)
    buf: list[str] = []
    ready = threading.Event()

    def reader() -> None:
        assert proc.stdout is not None
        for raw in proc.stdout:
            line = raw.decode(errors="replace")
            buf.append(line)
            if ready_signal in line:
                ready.set()
        ready.set()

    threading.Thread(target=reader, daemon=True).start()

    if not ready.wait(timeout=timeout):
        proc.kill()
        output = "".join(buf).strip()
        raise TimeoutError(
            f"Timed out after {timeout}s waiting for '{ready_signal}'\n"
            f"--- subprocess output ---\n{output or '(no output)'}\n--- end ---"
        )

    if ready_signal not in "".join(buf):
        output = "".join(buf).strip()
        raise TimeoutError(
            f"Process exited before ready signal '{ready_signal}'\n"
            f"--- subprocess output ---\n{output or '(no output)'}\n--- end ---"
        )

    return proc, buf


def spawn_and_wait_exit(
    script: str, timeout: float = 20.0
) -> tuple[int, str]:
    """
    Spawn *script*, wait for it to exit, and return (exit_code, output).
    """
    proc = _make_proc(script)
    buf: list[str] = []

    def reader() -> None:
        assert proc.stdout is not None
        for raw in proc.stdout:
            buf.append(raw.decode(errors="replace"))

    t = threading.Thread(target=reader, daemon=True)
    t.start()

    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise TimeoutError(f"Process timed out after {timeout}s")

    t.join(timeout=2)
    return proc.returncode, "".join(buf)


# ── Individual test suites ────────────────────────────────────────────────────

def test_pub_sub() -> None:
    section("Pub / Sub (topic bus)")

    sub_proc: subprocess.Popen | None = None

    try:
        sub_proc, sub_buf = spawn_and_wait_for("sub_test.py", "Subscribed to topic")

        code, output = spawn_and_wait_exit("pub_test.py")
        if code != 0:
            fail_test("pub_test.py — publish", output.strip())
            return
        pass_test("pub_test.py — published successfully")

        time.sleep(2)

        combined = "".join(sub_buf)
        if "news" in combined or "topic-news" in combined:
            pass_test("sub_test.py — received message on correct topic")
        else:
            fail_test(
                "sub_test.py — message not received",
                combined.strip() or "(no output)",
            )

    except TimeoutError as exc:
        fail_test("pub/sub — timeout", str(exc))
    finally:
        if sub_proc:
            sub_proc.kill()


def test_postbox_send_receive() -> None:
    section("Postbox send / listen")

    p2_proc: subprocess.Popen | None = None

    try:
        p2_proc, p2_buf = spawn_and_wait_for("postbox2.py", "Postbox 2 listening")

        code, output = spawn_and_wait_exit("postbox1.py")
        if code == 0 and "Message sent" in output:
            pass_test("postbox1.py — message sent")
        else:
            fail_test("postbox1.py — send failed", output.strip())

        time.sleep(2)

        combined = "".join(p2_buf)
        if "Received" in combined or "Hello" in combined:
            pass_test("postbox2.py — message received")
        else:
            fail_test(
                "postbox2.py — message not received",
                combined.strip() or "(no output)",
            )

    except TimeoutError as exc:
        fail_test("postbox send/listen — timeout", str(exc))
    finally:
        if p2_proc:
            p2_proc.kill()


def test_unauth_publish() -> None:
    section("Security — unauthorized cross-project publish")

    try:
        code, output = spawn_and_wait_exit("unauth_test.py", timeout=25.0)
        if code == 0 and "PASS" in output:
            pass_test("unauth_test.py — broker rejected unauthorized publish")
        else:
            fail_test(
                "unauth_test.py — unauthorized publish was NOT rejected",
                output.strip(),
            )
    except TimeoutError as exc:
        fail_test("unauth_test.py — timeout", str(exc))


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    print("CloudPostOffice Python SDK — Integration Tests")
    print(f"Base URL  : {os.environ.get('CPO_BASE_URL', 'https://cloudpostoffice.com (default)')}")
    print(f"Postbox 1 : {os.environ['CPO_TEST_POSTBOX_1_ID']}")
    print(f"Postbox 2 : {os.environ['CPO_TEST_POSTBOX_2_ID']}")

    try:
        test_pub_sub()
        test_postbox_send_receive()
        test_unauth_publish()
    except Exception as exc:
        fail_test("Unexpected error", str(exc))

    print(f"\nPassed: {passed}   Failed: {failed}\n")
    sys.exit(1 if failed > 0 else 0)


if __name__ == "__main__":
    main()
