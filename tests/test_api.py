from base64 import b64encode
from fastapi import status

from dms.message_store import MessageStore


def _auth_header(username: str = "admin", password: str = "changeme"):
    token = b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {token}"}


def test_get_image_initial(client):
    res = client.get("/image", headers=_auth_header())
    assert res.status_code == status.HTTP_200_OK
    data = res.json()
    assert "image" in data
    assert len(data["image"]) > 0


def test_set_and_get_text(client):
    res = client.post("/message/text", json={"text": "Hello"}, headers=_auth_header())
    assert res.status_code == status.HTTP_200_OK
    res = client.get("/message/text", headers=_auth_header())
    assert res.json()["text"].startswith("Hello")


def test_set_large_text_layout(client):
    res = client.post(
        "/message/text",
        json={"text": "WALK", "layout": "large"},
        headers=_auth_header(),
    )
    assert res.status_code == status.HTTP_200_OK
    assert res.json()["text"] == "WALK"


def test_format_sanitization(client):
    payload = {"html": "<span style='color:#ff0000'>Hi</span><script>bad()</script>"}
    res = client.post("/message/format", json=payload, headers=_auth_header())
    assert res.status_code == status.HTTP_200_OK
    body = res.json()
    assert "script" not in body["html"]
    res2 = client.get("/message/format", headers=_auth_header())
    assert "script" not in res2.json()["html"]


def test_set_large_format_layout(client):
    payload = {"html": "<b>WALK</b><br>NOW", "layout": "large"}
    res = client.post("/message/format", json=payload, headers=_auth_header())
    assert res.status_code == status.HTTP_200_OK
    text = client.get("/message/text", headers=_auth_header()).json()["text"]
    assert "\n" not in text


def test_auth_required(client):
    res = client.get("/message/text")
    assert res.status_code == status.HTTP_401_UNAUTHORIZED
