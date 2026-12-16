"""Tests for railyard.log."""

import json
import tempfile
from pathlib import Path

from railyard.log import TransitionLog


class TestTransitionLog:
    def test_append_and_history(self):
        log = TransitionLog()
        log.append(from_state="a", to_state="b", action="go")
        log.append(from_state="b", to_state="c", action="finish", context_snapshot={"x": 1})
        assert len(log) == 2
        history = log.get_history()
        assert history[0]["from"] == "a"
        assert history[1]["context_snapshot"] == {"x": 1}

    def test_iter(self):
        log = TransitionLog()
        log.append(from_state="a", to_state="b", action="go")
        entries = list(log)
        assert len(entries) == 1

    def test_save_and_load(self, tmp_path):
        log = TransitionLog()
        log.append(from_state="a", to_state="b", action="go")
        log.append(from_state="b", to_state="c", action="finish")

        path = tmp_path / "transitions.jsonl"
        log.save(path)

        assert path.exists()
        loaded = TransitionLog.load(path)
        assert len(loaded) == 2
        assert loaded.get_history()[0]["from"] == "a"
        assert loaded.get_history()[1]["to"] == "c"

    def test_load_nonexistent(self, tmp_path):
        log = TransitionLog.load(tmp_path / "nope.jsonl")
        assert len(log) == 0

    def test_jsonl_format(self, tmp_path):
        log = TransitionLog()
        log.append(from_state="x", to_state="y", action="move")
        path = tmp_path / "test.jsonl"
        log.save(path)

        lines = path.read_text().strip().split("\n")
        assert len(lines) == 1
        data = json.loads(lines[0])
        assert data["from"] == "x"
        assert "timestamp" in data

    def test_save_rejects_non_json_without_touching_existing_file(self, tmp_path):
        from datetime import datetime

        path = tmp_path / "transitions.jsonl"
        good = TransitionLog()
        good.append(from_state="a", to_state="b", action="go")
        good.save(path)
        before = path.read_text()

        bad = TransitionLog()
        bad.append(from_state="a", to_state="b", action="go")
        bad.append(
            from_state="b",
            to_state="c",
            action="finish",
            context_snapshot={"when": datetime(2024, 1, 1)},
        )
        try:
            bad.save(path)
        except TypeError as exc:
            assert "finish" in str(exc)
        else:
            raise AssertionError("expected TypeError")

        assert path.read_text() == before
        assert [p.name for p in tmp_path.iterdir()] == ["transitions.jsonl"]

    def test_save_keeps_file_mode(self, tmp_path):
        import os
        import stat

        path = tmp_path / "transitions.jsonl"
        path.write_text("")
        os.chmod(path, 0o640)
        log = TransitionLog()
        log.append(from_state="a", to_state="b", action="go")
        log.save(path)
        assert stat.S_IMODE(path.stat().st_mode) == 0o640
        assert len(TransitionLog.load(path)) == 1
