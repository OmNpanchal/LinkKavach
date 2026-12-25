from src.url_safety import validate_url, UnsafeUrlError
from src.analyzer import score_risk


def test_validate_url_blocks_private_ip():
    try:
        validate_url("http://127.0.0.1")
        assert False, "should have raised"
    except UnsafeUrlError as e:
        msg = str(e)
        assert ("Private" in msg) or ("Blocked" in msg) or ("private/internal" in msg.lower())


def test_validate_url_blocks_metadata():
    try:
        validate_url("http://169.254.169.254/latest/meta-data/")
        assert False, "should have raised"
    except UnsafeUrlError:
        assert True


def test_score_risk_high_for_otp_password():
    page = {
        "final_url": "https://secure-login-example.xyz/login",
        "chain": [{"url": "http://a", "status": 302}, {"url": "http://b", "status": 302}, {"url": "http://c", "status": 200}],
        "html": {"password_input_count": 1, "otp_input_count": 1, "external_form_count": 1, "form_count": 1, "text_sample": "verify now kyc otp"},
    }
    ssl = {"valid": True}
    lookalike = {"score": 3, "reasons": ["Domain may impersonate 'sbi'"]}
    result = score_risk("https://secure-login-example.xyz/login", page, ssl, 10, lookalike)
    assert result["verdict"] == "High"
    assert any("OTP" in r or "otp" in r.lower() for r in result["reasons"])


def test_score_risk_no_obvious_signs():
    page = {
        "final_url": "https://example.com/",
        "chain": [{"url": "https://example.com/", "status": 200}],
        "html": {"password_input_count": 0, "otp_input_count": 0, "external_form_count": 0, "form_count": 0, "text_sample": "welcome"},
    }
    ssl = {"valid": True}
    lookalike = {"score": 0, "reasons": []}
    result = score_risk("https://example.com/", page, ssl, 4000, lookalike)
    assert result["verdict"] == "No obvious signs"
    assert result["score"] < 3
