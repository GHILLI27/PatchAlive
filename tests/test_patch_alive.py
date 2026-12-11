"""Direct-mode tests:  pip install genlayer-test==0.29.0 pytest  then  pytest tests"""
import json

URL = "https://support.google.com/pixelphone/answer/4457705?hl=en"
H7 = "Pixel 8 and later phones will get updates for 7 years starting from when the device first became available on the Google Store in the US."
H5 = "These phones, including Pixel Fold, will get updates for 5 years starting from when the device first became available on the Google Store in the US."
OLD = "The following Pixel phones no longer receive Android version updates and security updates:"
PAGE = "\n".join(["About Pixel updates", "x" * 200, H7, "Pixel 9 Pro XL", "Pixel 9 Pro", "Pixel 9", "Pixel 8a",
                  "Pixel 8", H5, "Pixel 7a", "Pixel 6", "Pixel 6a", OLD, "Pixel 5a with 5G", "Pixel 5", "Pixel 4a"])
TABLE = "\n".join(["End of service", "y" * 200, "Model", "End of support date",
                   "R7000", "March 31, 2025", "R8000", "December 31, 2030"])
NET = "https://www.netgear.com/about/eos/"


def setup(vm, deploy, page, statement, quote, end=""):
    vm.clear_mocks()
    vm.mock_web(r".*", {"status": 200, "body": page})
    vm.mock_llm(r".*", json.dumps({"statement": statement, "end_date": end, "quote": quote}))
    vm.warp("2026-12-11T06:00:00Z")
    return deploy("contract/patch_alive.py")


def run(c, model, brand="google", url=URL):
    c.check_device(brand, model, url)
    return json.loads(c.find_latest(brand, model))


def test_supported_from_heading(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "SUPPORTED", H7)
    r = run(c, "Pixel 8")
    assert r["status"] == "SUPPORTED" and r["quote"] == H7
    assert direct_vm.run_validator() is True
    assert c.get_total() == 1 and json.loads(c.get_recent())[0]["model"] == "Pixel 8"


def test_ended_from_heading(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "ENDED", OLD)
    assert run(c, "Pixel 5")["status"] == "ENDED"
    assert direct_vm.run_validator() is True


def test_model_not_listed(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "SUPPORTED", H7)
    r = run(c, "Pixel 99")
    assert r["status"] == "UNKNOWN" and r["listed"] is False


def test_invented_quote_is_unknown(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "SUPPORTED", "Pixel 8 is supported until 2035")
    assert run(c, "Pixel 8")["status"] == "UNKNOWN"


def test_variant_is_not_the_model(direct_vm, direct_deploy):
    page = "\n".join(["z" * 200, H7, "Pixel 8 Pro", "Pixel 8a"])
    c = setup(direct_vm, direct_deploy, page, "SUPPORTED", H7)
    assert run(c, "Pixel 8")["listed"] is True  # heading "Pixel 8 and later"
    c.check_device("google", "Pixel 9", URL)
    assert json.loads(c.find_latest("google", "Pixel 9"))["listed"] is False


def test_past_date_means_ended(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, TABLE, "ENDED", "March 31, 2025", "2025-03-31")
    r = run(c, "R7000", "netgear", NET)
    assert r["status"] == "ENDED" and r["end_date"] == "2025-03-31"
    assert direct_vm.run_validator() is True


def test_future_date_means_supported(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, TABLE, "SUPPORTED", "December 31, 2030", "2030-12-31")
    assert run(c, "R8000", "netgear", NET)["status"] == "SUPPORTED"


def test_contradiction_is_unknown(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, TABLE, "SUPPORTED", "March 31, 2025", "2025-03-31")
    assert run(c, "R7000", "netgear", NET)["status"] == "UNKNOWN"


def test_date_must_be_in_quote(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, TABLE, "ENDED", "March 31, 2025", "2024-01-01")
    assert run(c, "R7000", "netgear", NET)["status"] == "UNKNOWN"


def test_validator_rejects_forged_results(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "SUPPORTED", H7)
    run(c, "Pixel 8")
    good = {"status": "SUPPORTED", "end_date": "", "quote": H7, "listed": True}
    assert direct_vm.run_validator(leader_result=good) is True
    assert direct_vm.run_validator(leader_result=dict(good, status="ENDED")) is False
    assert direct_vm.run_validator(leader_result=dict(good, quote="Made up sentence here")) is False
    assert direct_vm.run_validator(leader_error=Exception("[RETRYABLE] x")) is False


def test_bad_links_and_inputs_rejected(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, PAGE, "SUPPORTED", H7)
    bad = [
        "http://support.google.com/a",
        "https://evilgoogle.com/a",
        "https://support.google.com.evil.com/a",
        "https://sites.google.com/view/x",
        "https://support.google.com:444/a",
        "https://a@support.google.com/a",
        "https://support.google.com/pixelphone/thread/123",
        "https://support.google.com/pixelphone/community-guide",
        "https://store.google.com/product/pixel_8",
    ]
    for url in bad:
        with direct_vm.expect_revert():
            c.check_device("google", "Pixel 8", url)
    for model in ("8", "P", "Pixel <8>"):
        with direct_vm.expect_revert():
            c.check_device("google", model, URL)
    with direct_vm.expect_revert():
        c.check_device("nokia", "G42", URL)
    assert c.get_total() == 0 and c.get_check(0) == ""


def test_fetch_failure_saves_nothing(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, "blocked", "SUPPORTED", H7)
    with direct_vm.expect_revert():
        c.check_device("google", "Pixel 8", URL)
    assert c.get_total() == 0


def test_www_hosts_need_support_section(direct_vm, direct_deploy):
    c = setup(direct_vm, direct_deploy, TABLE, "SUPPORTED", "December 31, 2030", "2030-12-31")
    with direct_vm.expect_revert():
        c.check_device("samsung", "Galaxy S24", "https://www.samsung.com/in/smartphones/galaxy-s24/")
    assert run(c, "R8000", "netgear", "https://www.netgear.com/uk/about/eos/")["status"] == "SUPPORTED"
