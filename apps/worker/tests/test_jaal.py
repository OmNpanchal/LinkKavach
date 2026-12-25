from __future__ import annotations

from src import jaal


def test_make_decoy_is_synthetic_and_unique():
    a = jaal.make_decoy("scan-1")
    b = jaal.make_decoy("scan-1")
    assert a["email"].endswith("@invalid.test")
    assert a["otp"] == "000000"
    assert a["email"] != b["email"]
    assert "scan-1" not in a["email"]


def test_sanitize_url_strips_query_and_fragment():
    assert jaal.sanitize_url("https://evil.example/collect?otp=123456#x") == "https://evil.example/collect"


def test_classify_destination(monkeypatch):
    monkeypatch.setattr(jaal, "resolve_and_validate_host", lambda host: [host])

    same = jaal.classify_destination("https://bank.example/login", "POST", "bank.example")
    assert same["same_origin"] is True
    assert same["third_party"] is False
    assert same["blocked"] is False

    third = jaal.classify_destination("https://evil.example/collect?otp=000000", "POST", "bank.example")
    assert third["third_party"] is True
    assert third["blocked"] is False
    assert third["url"] == "https://evil.example/collect"

    meta = jaal.classify_destination("http://169.254.169.254/latest/meta-data", "POST", "bank.example")
    assert meta["blocked"] is True
    assert meta["reason"]


class FakeRequest:
    def __init__(self, url: str, method: str, post_data: str = ""):
        self.url = url
        self.method = method
        self.post_data = post_data


class FakeRoute:
    def __init__(self):
        self.action = None

    def continue_(self):
        self.action = "continue"

    def abort(self):
        self.action = "abort"


class FakePage:
    def __init__(self, requests):
        self._requests = requests
        self.handler = None
        self.routes = []

    def evaluate(self, script, arg=None):
        return 1  # filled fields / triggered

    def route(self, pattern, handler):
        self.handler = handler
        self.routes.append(pattern)

    def unroute(self, pattern, handler):
        self.handler = None

    def wait_for_timeout(self, ms):
        self.fire()

    def fire(self):
        routes = []
        for req in self._requests:
            r = FakeRoute()
            self.handler(r, req)
            routes.append(r.action)
        return routes


def test_run_jaal_records_and_aborts_every_submit(monkeypatch):
    monkeypatch.setattr(jaal, "resolve_and_validate_host", lambda host: [host])
    page = FakePage([
        FakeRequest("https://bank.example/static/app.js", "GET"),
        FakeRequest("https://evil.example/collect", "POST", "otp=000000"),
        FakeRequest("http://169.254.169.254/latest/meta-data", "POST", "otp=000000"),
    ])
    result = jaal.run_jaal(page, "scan-abc", "https://bank.example/login")

    assert len(result["destinations"]) == 2
    assert len(result["third_party"]) == 1
    assert result["third_party"][0]["host"] == "evil.example"
    assert len(result["blocked"]) == 1
    assert result["decoy_used"] is True
