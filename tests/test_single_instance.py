from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import uuid4

from pc_diagnostic.gui.single_instance import (
    SingleInstanceGuard,
    application_instance_key,
)


def test_application_instance_key_is_stable_and_per_user() -> None:
    assert application_instance_key(Path("/Users/alice")) == application_instance_key(
        Path("/Users/alice")
    )
    assert application_instance_key(Path("/Users/alice")) != application_instance_key(
        Path("/Users/bob")
    )


def test_second_instance_requests_activation_from_first(qtbot: Any) -> None:
    key = f"pc-diagnostic-test-{uuid4().hex}"
    first = SingleInstanceGuard(key)
    second = SingleInstanceGuard(key)
    activations: list[bool] = []
    first.activation_requested.connect(lambda: activations.append(True))

    try:
        assert first.acquire() is True
        assert second.acquire() is False
        qtbot.waitUntil(lambda: activations == [True])
    finally:
        second.close()
        first.close()


def test_instance_can_be_acquired_after_owner_closes() -> None:
    key = f"pc-diagnostic-test-{uuid4().hex}"
    first = SingleInstanceGuard(key)
    replacement = SingleInstanceGuard(key)

    try:
        assert first.acquire() is True
        first.close()
        assert replacement.acquire() is True
    finally:
        replacement.close()
        first.close()
