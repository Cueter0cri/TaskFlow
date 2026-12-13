import pytest


@pytest.mark.parametrize("path", ["/", "/login", "/register", "/docs", "/redoc"])
def test_html_pages(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_openapi(client):
    schema = client.get("/openapi.json").json()
    assert len(schema["paths"]) == 9
    assert schema["components"]["securitySchemes"]["HTTPBearer"]["bearerFormat"] == "JWT"
    assert "password_hash" not in schema["components"]["schemas"]["UserRead"]["properties"]
