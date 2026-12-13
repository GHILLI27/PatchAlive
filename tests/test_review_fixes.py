"""Focused tests for the two steward requests. No GenVM needed: pytest tests/test_review_fixes.py

1. Quote must support the agreed status, including adjacent conflicting headings.
2. A check is bound to the requester + model + source page that made it.
"""
import importlib.util
import json
import pathlib
import sys
import types

import pytest

CONTRACT = pathlib.Path(__file__).resolve().parents[1] / "contract" / "patch_alive.py"
URL = "https://support.google.com/pixelphone/answer/4457705?hl=en"
URL2 = "https://support.google.com/pixelphone/answer/9999999?hl=en"
H5 = "These phones will get updates for 5 years starting from when the device first became available."
H7 = "Pixel 8 and later phones will get updates for 7 years starting from when the device first became available."
OLD = "The following Pixel phones no longer receive Android version updates and security updates:"
PAD = "x" * 200


class Return:
    def __init__(self, calldata):
        self.calldata = calldata


class Env:
    """Tiny stand-in for the genlayer module: one web page, one model answer."""
    page = ""
    answer = {}
    sender = "0xAAAA"


def load_contract():
    gl = types.SimpleNamespace()
    gl.Contract = object
    gl.public = types.SimpleNamespace(write=lambda f: f, view=lambda f: f)

    def render(url, mode="text"):
        return Env.page
    gl.nondet = types.SimpleNamespace(
        web=types.SimpleNamespace(render=render),
        exec_prompt=lambda prompt, response_format="json": dict(Env.answer),
    )

    def run_nondet_unsafe(leader_fn, validator_fn):
        result = leader_fn()
        assert validator_fn(Return(result)) is True, "validators must agree"
        return result
    gl.vm = types.SimpleNamespace(Return=Return, run_nondet_unsafe=run_nondet_unsafe)
    gl.message_raw = {"datetime": "2026-12-11T06:00:00Z"}

    class Sender:
        @property
        def as_hex(self):
            return Env.sender
    gl.message = types.SimpleNamespace(sender_address=Sender())

    class TreeMap(dict):
        def __class_getitem__(cls, item):
            return cls
    mod = types.ModuleType("genlayer")
    mod.gl, mod.TreeMap, mod.u256 = gl, TreeMap, int
    sys.modules["genlayer"] = mod

    spec = importlib.util.spec_from_file_location("patch_alive", CONTRACT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    contract = module.PatchAlive()
    contract.records, contract.latest, contract.mine = {}, {}, {}
    return module, contract


@pytest.fixture
def world():
    module, contract = load_contract()
    Env.sender = "0xE90EeC8529b3A0F0433403d5b5dC62998483CbD9"
    return module, contract


def ask(contract, page, statement, quote, model, end="", url=URL, brand="google"):
    Env.page = page
    Env.answer = {"statement": statement, "end_date": end, "quote": quote}
    contract.check_device(brand, model, url)


def last(contract):
    return json.loads(contract.get_check(int(contract.get_total()) - 1))


# ---- 1. quote must support the agreed status --------------------------------

def test_supported_quote_under_conflicting_ended_heading_is_unknown(world):
    _, c = world
    # The 5-year sentence is near, but the heading right above Pixel 6 says ENDED.
    page = "\n".join(["About Pixel updates", PAD, H5, "Pixel 7a", OLD, "Pixel 6"])
    ask(c, page, "SUPPORTED", H5, "Pixel 6")
    r = last(c)
    assert r["status"] == "UNKNOWN" and r["quote"] == ""


def test_same_page_with_the_right_heading_is_still_accepted(world):
    _, c = world
    page = "\n".join(["About Pixel updates", PAD, H5, "Pixel 7a", "Pixel 6"])
    ask(c, page, "SUPPORTED", H5, "Pixel 6")
    assert last(c)["status"] == "SUPPORTED"


def test_ended_quote_under_supported_heading_is_unknown(world):
    _, c = world
    page = "\n".join(["About Pixel updates", PAD, OLD, "Pixel 4a", H5, "Pixel 7a"])
    ask(c, page, "ENDED", OLD, "Pixel 7a")
    assert last(c)["status"] == "UNKNOWN"


def test_status_must_match_what_the_quote_says(world):
    _, c = world
    page = "\n".join([PAD, H7, "Pixel 8"])
    ask(c, page, "ENDED", H7, "Pixel 8")      # quote says "will get updates"
    assert last(c)["status"] == "UNKNOWN"
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    assert last(c)["status"] == "SUPPORTED"


def test_model_listed_twice_under_opposite_headings_is_unknown(world):
    _, c = world
    page = "\n".join([PAD, H7, "Pixel 8", OLD, "Pixel 8"])
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    assert last(c)["status"] == "UNKNOWN"


def test_ended_heading_alone_still_works(world):
    _, c = world
    page = "\n".join([PAD, OLD, "Pixel 5a with 5G", "Pixel 5"])
    ask(c, page, "ENDED", OLD, "Pixel 5")
    assert last(c)["status"] == "ENDED"


def test_dated_rows_under_an_end_of_support_header_still_work(world):
    _, c = world
    table = "\n".join(["End of service", PAD, "Model", "End of support date",
                       "R7000", "March 31, 2025", "R8000", "December 31, 2030"])
    url = "https://www.netgear.com/about/eos/"
    ask(c, table, "ENDED", "March 31, 2025", "R7000", "2025-03-31", url, "netgear")
    assert last(c)["status"] == "ENDED"
    ask(c, table, "SUPPORTED", "December 31, 2030", "R8000", "2030-12-31", url, "netgear")
    assert last(c)["status"] == "SUPPORTED"


def test_microsoft_style_dated_sentence_still_works(world):
    _, c = world
    quote = "Windows 10 support has ended on October 14, 2025"
    page = "\n".join([PAD, quote, "Extended Security Updates are available until October 13, 2026."])
    ask(c, page, "ENDED", quote, "Windows 10", "2025-10-14",
        "https://support.microsoft.com/kb/5056949", "microsoft")
    r = last(c)
    assert r["status"] == "ENDED" and r["end_date"] == "2025-10-14"


def test_validator_rejects_a_quote_that_contradicts_its_status(world):
    module, c = world
    page = "\n".join(["About Pixel updates", PAD, H5, "Pixel 7a", OLD, "Pixel 6"])
    Env.page = page
    Env.answer = {"statement": "SUPPORTED", "end_date": "", "quote": H5}
    low = [module._norm(x) for x in module._page_lines(page)]
    hits = module._model_hits(low, module._norm("Pixel 6"))
    assert module._quote_supports(low, hits, module._norm(H5), "SUPPORTED", False) is False
    assert module._quote_supports(low, hits, module._norm(OLD), "ENDED", False) is True


# ---- 2. the shown result belongs to the requester's own check ----------------

def test_find_mine_returns_only_the_requesters_own_check(world):
    _, c = world
    page = "\n".join([PAD, H7, "Pixel 8"])
    me, other = "0xE90EeC8529b3A0F0433403d5b5dC62998483CbD9", "0x1111111111111111111111111111111111111111"

    Env.sender = me
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    mine_id = int(c.get_total()) - 1

    # Someone else checks the same model, even from another page, afterwards.
    Env.sender = other
    ask(c, page, "SUPPORTED", H7, "Pixel 8", url=URL2)
    assert json.loads(c.find_latest("google", "Pixel 8"))["requester"].lower() == other.lower()

    got = json.loads(c.find_mine(me.lower(), "google", "Pixel 8", URL))
    assert got["id"] == mine_id and got["requester"].lower() == me.lower() and got["url"] == URL
    theirs = json.loads(c.find_mine(other.lower(), "google", "Pixel 8", URL2))
    assert theirs["requester"].lower() == other.lower() and theirs["url"] == URL2


def test_find_mine_is_empty_for_a_source_the_requester_did_not_check(world):
    _, c = world
    page = "\n".join([PAD, H7, "Pixel 8"])
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    me = "0xe90eec8529b3a0f0433403d5b5dc62998483cbd9"
    assert c.find_mine(me, "google", "Pixel 8", URL2) == ""
    assert c.find_mine("0x2222222222222222222222222222222222222222", "google", "Pixel 8", URL) == ""
    assert c.find_mine(me, "google", "Pixel 8", "https://evil.example/x") == ""
    assert c.find_mine(me, "google", "Pixel 7a", URL) == ""


def test_repeat_check_by_the_same_requester_gets_the_newer_record(world):
    _, c = world
    page = "\n".join([PAD, H7, "Pixel 8"])
    me = "0xe90eec8529b3a0f0433403d5b5dc62998483cbd9"
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    before = int(c.get_total())
    ask(c, page, "SUPPORTED", H7, "Pixel 8")
    got = json.loads(c.find_mine(me, "google", "Pixel 8", URL))
    assert got["id"] >= before   # the website requires id >= total read before sending
