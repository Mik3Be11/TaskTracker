from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _csrf_headers(**headers: str) -> dict[str, str]:
    return {"X-Requested-With": "XMLHttpRequest", **headers}


def test_mutating_request_requires_csrf_header() -> None:
    response = client.post("/auth/logout")
    assert response.status_code == 403
    assert response.json()["detail"] == "Missing CSRF request header"


def test_mutating_request_rejects_untrusted_origin() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers(Origin="https://attacker.example"))
    assert response.status_code == 403
    assert response.json()["detail"] == "Request origin is not allowed"


def test_mutating_request_accepts_configured_origin() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers(Origin="http://localhost:3000"))
    assert response.status_code == 204


def test_mutating_request_accepts_current_preview_origin() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers(Origin="http://testserver"))
    assert response.status_code == 204


def test_mutating_request_rejects_untrusted_referer_without_origin() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers(Referer="https://attacker.example/form"))
    assert response.status_code == 403
    assert response.json()["detail"] == "Request referer is not allowed"


def test_mutating_request_accepts_configured_referer_without_origin() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers(Referer="http://localhost:3000/settings"))
    assert response.status_code == 204


def test_mutating_request_without_origin_or_referer_accepts_csrf_header() -> None:
    response = client.post("/auth/logout", headers=_csrf_headers())
    assert response.status_code == 204


def test_read_request_does_not_require_csrf_header() -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200


def test_security_headers_are_present() -> None:
    response = client.get("/openapi.json")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=()"


def test_https_response_receives_hsts_header() -> None:
    https_client = TestClient(app, base_url="https://testserver")
    response = https_client.get("/openapi.json")
    assert response.headers["strict-transport-security"] == "max-age=31536000"
