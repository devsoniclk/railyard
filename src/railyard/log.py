"""
Transition log — JSONL audit trail of every state change.

Each entry::

    {
        "timestamp": "2024-01-15T10:30:00.000Z",
        "from": "draft",
        "to": "review",
        "action": "submit",
        "context_snapshot": {"author": "alice"}
    }
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


class TransitionLog:
    """Append-only log of transitions, serialisable to JSONL."""

    def __init__(self) -> None:
        self._entries: List[Dict[str, Any]] = []

    def append(
        self,
        *,
        from_state: str,
        to_state: str,
        action: str,
        context_snapshot: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Record a transition."""
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "from": from_state,
            "to": to_state,
            "action": action,
            "context_snapshot": context_snapshot or {},
        }
        self._entries.append(entry)

    def get_history(self) -> List[Dict[str, Any]]:
        """Return a copy of the full history."""
        return list(self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries)

    # -- persistence --------------------------------------------------------

    def save(self, path: str | Path) -> None:
        """Write the log to *path* as JSONL.

        Every entry is serialised before anything is written, and the file is
        replaced in one step, so an entry that cannot be stored as JSON raises
        ``TypeError`` and leaves any existing file at *path* untouched.
        """
        p = Path(path)
        lines = []
        for index, entry in enumerate(self._entries):
            try:
                lines.append(json.dumps(entry) + "\n")
            except (TypeError, ValueError) as exc:
                raise TypeError(
                    f"transition {index} ({entry.get('action')!r}) cannot be "
                    f"saved as JSON: {exc}"
                ) from exc
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f".{p.name}.{uuid.uuid4().hex}.tmp")
        try:
            with tmp.open("x") as f:
                f.writelines(lines)
            if p.exists():
                os.chmod(tmp, p.stat().st_mode & 0o7777)
            os.replace(tmp, p)
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

    @classmethod
    def load(cls, path: str | Path) -> "TransitionLog":
        """Load a log from a JSONL file."""
        log = cls()
        p = Path(path)
        if not p.exists():
            return log
        with p.open() as f:
            for line in f:
                line = line.strip()
                if line:
                    log._entries.append(json.loads(line))
        return log
