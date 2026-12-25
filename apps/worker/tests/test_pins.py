from src.pins import collect_pins


class FakePage:
    def __init__(self, value):
        self._value = value
        self.script = None

    def evaluate(self, script):
        self.script = script
        return self._value


def test_collect_pins_returns_capped_valid_dicts():
    page = FakePage([
        {"label": "password", "x": 10.5, "y": 20.0, "w": 15.0, "h": 4.0, "text": "Password field"},
        {"label": "otp", "x": 10.5, "y": 30.0, "w": 15.0, "h": 4.0, "text": "OTP"},
        {"missing": True},
    ])
    result = collect_pins(page)
    assert len(result) == 2
    assert result[0]["label"] == "password"
    assert "getBoundingClientRect" in page.script
    assert "form_field" in page.script
    assert "seen.has(el)" in page.script


def test_collect_pins_handles_errors_and_bad_data():
    assert collect_pins(FakePage(None)) == []
    assert collect_pins(FakePage("not a list")) == []
