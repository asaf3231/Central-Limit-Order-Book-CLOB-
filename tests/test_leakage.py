"""Anti-leakage & packaging — LEAK1..LEAK4, PKG1, PKG3 (the task-specific leakage classes, CLAUDE.md §5).

Leakage here = (1) Appendix-A / sample-answer values baked into the engine, (2) fabricated/transcribed
outputs, (3) determinism leaks (clock/random/network on the deterministic path), (4) secrets in tracked
files. Each is grep/AST-enforced so it stays enforced.
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# Appendix-A example values — sample answers that must never be engine logic or a hardcoded result.
APPENDIX_PRICE_QTY = [
    "4.0000000", "431.0000000", "4.0000020", "0.0024000", "0.0026000",
    "100.0000000", "12.0000000", "10.0000000",
]
APPENDIX_IDS = {157, 158, 160}
PURE_MODULES = ["config.py", "events.py", "book.py", "sync.py", "render.py"]  # no clock/random/network


def _engine_sources() -> list[Path]:
    return list((REPO / "clob").glob("*.py")) + list((REPO / "scripts").glob("*.py"))


def _git_tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True).stdout
    return out.split()


# --- LEAK1: no Appendix-A / sample values in the engine ---

def test_no_appendix_price_qty_literals():
    for path in _engine_sources():
        src = path.read_text()
        for lit in APPENDIX_PRICE_QTY:
            assert lit not in src, f"Appendix-A value {lit!r} hardcoded in {path.name}"


def test_no_appendix_update_ids_as_constants():
    for path in _engine_sources():
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, int):
                assert node.value not in APPENDIX_IDS, f"Appendix-A id {node.value} hardcoded in {path.name}"


# --- LEAK2: no fabricated outputs (the print/metrics are computed, not transcribed) ---

def test_print_and_render_have_no_literal_book():
    # render builds tables from book state; print_book applies real events. Neither embeds a book/metric.
    for name in ("clob/render.py", "scripts/print_book.py", "scripts/replay.py"):
        src = (REPO / name).read_text()
        for lit in APPENDIX_PRICE_QTY:
            assert lit not in src


# --- LEAK3: no determinism leak on the pure path ---

def test_no_clock_random_or_network_on_pure_path():
    # monitor.py (injectable wall-clock default) and feed.py (gated network egress) are excluded by design.
    banned = ("time.time", "datetime.now", "time.sleep", "random.", "socket", "httpx", "websockets")
    for name in PURE_MODULES:
        src = (REPO / "clob" / name).read_text()
        for token in banned:
            assert token not in src, f"{token!r} on the pure path: {name}"


# --- LEAK4: no secrets in tracked files; OS-agnostic paths ---

def test_no_secrets_in_tracked_files():
    secret = re.compile(
        r"(sk-[A-Za-z0-9]{20})|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
        r"|(api[_-]?key|secret|token|password)['\" ]*[:=]['\" ]*[^'\"\s#]{8,}",
        re.I,
    )
    for f in _git_tracked():
        if f.endswith(".md"):
            continue  # the spine docs describe the rules (e.g. the SEC1 pattern) — not actual secrets
        text = (REPO / f).read_text(errors="ignore")
        assert not secret.search(text), f"secret-like content in {f}"


def test_os_agnostic_paths():
    for path in _engine_sources():
        src = path.read_text()
        assert "/Users/" not in src and "C:\\" not in src, f"absolute path in {path.name}"


def test_symbol_validation_blocks_traversal_and_injection():  # security hardening (Stage 8)
    import pytest

    from clob import config

    assert config.validate_symbol("BTCUSDT") == "BTCUSDT"
    for bad in ("../../etc/passwd", "BTC USDT", "BTC/USDT", "BTC&limit=1", "", "x" * 21):
        with pytest.raises(ValueError):
            config.validate_symbol(bad)
    with pytest.raises(ValueError):
        config.depth_snapshot_url("../evil")
    with pytest.raises(ValueError):
        config.diff_stream_url("../evil")


# --- PKG1: every third-party import pinned ---

def test_all_third_party_imports_pinned():
    stdlib = set(sys.stdlib_module_names)
    pinned = {
        line.split("==")[0].strip()
        for line in (REPO / "requirements.txt").read_text().splitlines()
        if "==" in line and not line.strip().startswith("#")
    }
    imported: set[str] = set()
    for path in _engine_sources():
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                imported.add(node.module.split(".")[0])
    third_party = {m for m in imported if m not in stdlib and m != "clob"}
    unpinned = third_party - pinned
    assert not unpinned, f"unpinned third-party imports: {unpinned}"


# --- PKG3: .gitignore correctness ---

def test_gitignore_excludes_secrets_and_venv_keeps_fixtures():
    def ignored(p: str) -> bool:
        return subprocess.run(["git", "check-ignore", "-q", p], cwd=REPO).returncode == 0

    assert ignored(".venv") and ignored(".env") and ignored("REFERENCE")
    tracked = set(_git_tracked())
    assert "data/fixtures/btcusdt.snapshot.json" in tracked   # the committed capture IS tracked
    assert ".env.example" in tracked                          # placeholders tracked
    assert ".env" not in tracked
