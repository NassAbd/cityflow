import json

import pytest

from src.agent.policy import choose
from src.schema import Choice

A = Choice(name="extract_official", target="123", reason="horaire absent")
B = Choice(name="next_page", target="2", reason="candidats insuffisants")


class Model:
    def search(self, query: str) -> dict:
        raise AssertionError

    def extract(self, url: str) -> dict:
        raise AssertionError

    def __init__(self, args):
        self.args = args
        self.usage: dict = {}

    def chat(self, messages, *, tools=None, **kwargs):
        assert tools is not None and len(tools) >= 2
        return {
            "choices": [
                {
                    "message": {
                        "tool_calls": [
                            {
                                "function": {
                                    "name": "extract_official",
                                    "arguments": json.dumps(self.args),
                                }
                            }
                        ]
                    }
                }
            ]
        }


def test_reject_modified_constraints():
    for args in [
        {"target": "123", "max_eur": 5},
        {"target": "456"},
        {"target": 123},
        {},
    ]:
        with pytest.raises(ValueError):
            choose(Model(args), [A, B], {"blocked": ["culture"]})
    assert choose(Model({"target": "123"}), [A, B], {}) == A


def test_no_agent_for_single_transition():
    assert choose(Model({}), [A], {}) == A
