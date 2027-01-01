"""The answer prompt carries today's date, so a closed window is not described as open."""
from __future__ import annotations

from datetime import date

import pytest

from app.agents import synthesiser_node


@pytest.mark.parametrize("language", ["bm", "en", "zh"])
def test_system_prompt_states_today(monkeypatch: pytest.MonkeyPatch, language: str) -> None:
    monkeypatch.setattr(synthesiser_node, "_malaysia_today", lambda: date(2027, 1, 1))

    prompt = synthesiser_node._build_system_prompt(language)

    assert "Today is 2027-01-01" in prompt
    assert "has ended" in prompt
    assert "only closes that cycle" in prompt
