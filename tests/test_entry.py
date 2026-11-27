#!/usr/bin/env python3
"""Tests for the excuse entry.

Standard library only. Run from the repo root:

    python3 tests/test_entry.py

Checks the sealed gate, determinism (two runs, byte-identical
output), pool validity, and that the winner beats every other
candidate under compare().
"""

import importlib.util
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_main():
    spec = importlib.util.spec_from_file_location(
        "excuse_main", os.path.join(ROOT, "main.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_gate(main):
    """The winner passes the sealed gate: 1-200 UTF-8 chars, non-blank."""
    winner = main.select_winner()
    line = winner["line"]
    assert isinstance(line, str), "winner is not text"
    assert 1 <= len(line) <= main.MAX_LINE_CHARS, (
        "winner is %d chars, outside the 1-200 gate" % len(line)
    )
    assert line.strip() != "", "winner is blank"
    assert "\n" not in line and "\r" not in line, "winner is not one line"
    line.encode("utf-8")  # raises if not valid UTF-8 text
    for candidate in main.CANDIDATES:
        main.validate(candidate["line"])
    for bad in ("", "   ", "a" * 201, "one\ntwo"):
        try:
            main.validate(bad)
        except ValueError:
            continue
        raise AssertionError("validate() accepted %r" % bad)


def test_pool_valid(main):
    """The pool passes its own rules: unique lines, 0-5 scores, notes."""
    assert main.assert_pool_valid() is True
    lines = [c["line"] for c in main.CANDIDATES]
    assert len(lines) == len(set(lines)), "duplicate lines in the pool"
    assert len(main.CANDIDATES) >= 10, "pool too small to choose from"
    for candidate in main.CANDIDATES:
        assert set(candidate["scores"]) == set(main.CRITERIA)
        assert set(candidate["notes"]) == set(main.CRITERIA)
        for score in candidate["scores"].values():
            assert isinstance(score, int) and 0 <= score <= 5


def test_winner_beats_all(main):
    """The winner beats every other candidate under compare()."""
    winner = main.select_winner()
    for candidate in main.CANDIDATES:
        if candidate is winner:
            continue
        assert main.beats(winner, candidate), (
            "winner does not beat %r" % candidate["line"]
        )


def test_ranking_is_total(main):
    """The ranking is a strict total order with no cycles."""
    ranked = main.rank_candidates(main.CANDIDATES)
    assert len(ranked) == len(main.CANDIDATES)
    assert len({c["line"] for c in ranked}) == len(main.CANDIDATES)
    for first, second in zip(ranked, ranked[1:]):
        assert main.compare(first, second) < 0, (
            "%r should rank above %r" % (first["line"], second["line"])
        )


def test_determinism():
    """Two runs write byte-identical output with no trailing newline."""
    with tempfile.TemporaryDirectory() as tmp:
        first_path = os.path.join(tmp, "first.txt")
        second_path = os.path.join(tmp, "second.txt")
        env = dict(os.environ)
        for path in (first_path, second_path):
            env["OUTPUT_PATH"] = path
            result = subprocess.run(
                [sys.executable, os.path.join(ROOT, "main.py")],
                env=env, capture_output=True, text=True, check=True,
            )
            assert result.returncode == 0
        with open(first_path, "rb") as handle:
            first = handle.read()
        with open(second_path, "rb") as handle:
            second = handle.read()
        assert first == second, "two runs produced different bytes"
        text = first.decode("utf-8")
        assert 1 <= len(text) <= 200, "output is %d chars" % len(text)
        assert text.strip() != "", "output is blank"
        assert not text.endswith("\n"), "output has a trailing newline"


def test_output_matches_winner(main):
    """What main.py writes is exactly the winner line, nothing else."""
    winner = main.select_winner()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "entry.txt")
        env = dict(os.environ, OUTPUT_PATH=path)
        subprocess.run(
            [sys.executable, os.path.join(ROOT, "main.py")],
            env=env, capture_output=True, text=True, check=True,
        )
        with open(path, "r", encoding="utf-8") as handle:
            written = handle.read()
        assert written == winner["line"], (
            "written output %r is not the winner %r" % (written, winner["line"])
        )


def main():
    module = load_main()
    test_gate(module)
    test_pool_valid(module)
    test_winner_beats_all(module)
    test_ranking_is_total(module)
    test_determinism()
    test_output_matches_winner(module)
    winner = module.select_winner()
    print("All tests passed.")
    print("Winner (%d chars): %s" % (len(winner["line"]), winner["line"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
