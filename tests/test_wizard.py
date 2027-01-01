import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from garuda import wizard


def test_capital_verdicts():
    assert wizard.capital_verdict(100, "donchian")[0] == "too-small"
    assert wizard.capital_verdict(500, "donchian")[0] == "aggressive"
    assert wizard.capital_verdict(1000, "donchian")[0] == \
        "reasonable-for-demo"
    # Martingale is never called safe, at any tested capital.
    for capital in (100, 500, 1000, 5000, 50000):
        for strategy in ("scalp", "both"):
            level, message = wizard.capital_verdict(capital, strategy)
            assert level == "very-high-risk"
            assert "34,987" in message


def test_capital_verdict_rejects_bad_input():
    for capital, strategy in ((0, "donchian"), (-5, "scalp"),
                              (100, "nope")):
        try:
            wizard.capital_verdict(capital, strategy)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_explain_options_covers_everything():
    text = wizard.explain_options()
    for needle in ("$100", "$500", "$1,000", "custom", "scalp",
                   "donchian", "both", "38.1", "36", "99.69",
                   "34,987", "Demo only", "real money"):
        assert needle.lower() in text.lower(), needle


def test_save_and_load_setup_no_secrets(monkeypatch):
    with tempfile.TemporaryDirectory() as folder:
        monkeypatch.chdir(folder)
        path = os.path.join("state", "setup.json")
        data = wizard.save_setup(1000, "donchian", path)
        assert data["demo_only"] is True
        assert data["dry_run_default"] is True
        loaded = wizard.load_setup(path)
        assert loaded["capital_usd"] == 1000
        assert loaded["strategy"] == "donchian"
        raw = open(path, encoding="utf-8").read().lower()
        for secret_word in ("password", "login", "token", "api_key"):
            assert secret_word not in raw
        assert json.loads(raw)["capital_verdict"] == \
            "reasonable-for-demo"


def test_wizard_interactive_flow(monkeypatch):
    answers = iter(["3", "1", "y"])  # $1,000, scalp, confirm
    with tempfile.TemporaryDirectory() as folder:
        monkeypatch.chdir(folder)
        path = "setup.json"
        data = wizard.run_wizard(
            input_fn=lambda prompt: next(answers),
            print_fn=lambda *args: None, path=path)
        assert data["capital_usd"] == 1000
        assert data["strategy"] == "scalp"
        assert os.path.exists(path)


def test_wizard_custom_capital_and_cancel():
    answers = iter(["4", "250", "2", "n"])  # custom $250, donchian, no
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "setup.json")
        data = wizard.run_wizard(
            input_fn=lambda prompt: next(answers),
            print_fn=lambda *args: None, path=path)
        assert data is None
        assert not os.path.exists(path)


def test_wizard_flag_driven(monkeypatch):
    with tempfile.TemporaryDirectory() as folder:
        monkeypatch.chdir(folder)
        path = "setup.json"
        data = wizard.run_wizard(
            input_fn=lambda prompt: "unused",
            print_fn=lambda *args: None, path=path,
            capital=500, strategy="both", assume_yes=True)
        assert data["strategy"] == "both"
        assert data["capital_verdict"] == "very-high-risk"


def test_save_setup_rejects_path_outside_cwd():
    for bad in (os.path.join("..", "evil.json"),
                os.path.join(tempfile.gettempdir(), "evil.json")):
        try:
            wizard.save_setup(1000, "donchian", bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad}")
