from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _csrf_headers(**headers: str) -> dict[str, str]:
    return {
        "X-Requested-With": "XMLHttpRequest",
        **headers,
    }


def test_mutating_request_requires_csrf_header() -> None:
    response = client.post("/auth/logout")

    assert response.status_code == 403
    assert response.json()["detail"] == "Missing CSRF request header"


def test_mutating_request_rejects_untrusted_origin() -> None:
    response = client.post(
        "/auth/logout",
        headers=_csrf_headers(Origin="https://attacker.example"),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Request origin is not allowed"


def test_mutating_request_accepts_configured_same_origin() -> None:
    response = client.post(
        "/auth/logout",
        headers=_csrf_headers(Origin="http://localhost:3000"),
    )

    assert response.status_code == 204


def test_mutating_request_rejects_untrusted_referer_without_origin() -> None:
    response = client.post(
        "/auth/logout",
        headers=_csrf_headers(Referer="https://attacker.example/form"),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Request referer is not allowed"


def test_mutating_request_accepts_csrf_header_when_origin_is_not_sent() -> None:
    response = client.post(
        "/auth/logout",
        headers=_csrf_headers(),
    )

    assert response.stat¶»§q«^