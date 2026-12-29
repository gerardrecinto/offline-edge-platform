import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "server"))

import assist  # noqa: E402


def test_cites_the_matching_runbook():
    out = assist.answer("why is there a low voltage alert on the battery")
    assert out["mode"] == "runbook" and out["sources"][0].endswith("Low voltage alert")


def test_says_unknown_instead_of_guessing():
    assert assist.answer("how do I bake sourdough bread")["mode"] == "unknown"


def test_falls_back_when_the_model_fails():
    def broken(question, context):
        raise OSError("model down")
    assert assist.answer("station stopped reporting readings", broken)["mode"] == "runbook"


def test_model_is_never_asked_without_evidence():
    def never(question, context):
        raise AssertionError("asked")
    assert assist.answer("zebra", never)["mode"] == "unknown"
