from __future__ import annotations
import logging
import requests
from requests import Response
from typing import Any, Dict, Tuple

from .config import settings

logger = logging.getLogger(__name__)


class RRFBClient:
    def __init__(self, status_url: str, accept_header: str):
        self.status_url = status_url
        self.headers = {
            "Accept": accept_header,
            "Content-Type": "application/json",
        }

    def _req(self, method: str, json: Dict[str, Any] | None = None) -> Dict[str, Any]:
        logger.info("RRFB %s %s json=%s", method, self.status_url, json)
        resp: Response = requests.request(method, self.status_url, headers=self.headers, json=json, timeout=5)
        resp.raise_for_status()
        logger.info("RRFB response status=%s body=%s", resp.status_code, resp.text[:200])
        body = resp.text.strip()
        if not body:
            return {}
        try:
            return resp.json()
        except ValueError:
            raise RuntimeError(f"Non-JSON response (status {resp.status_code}): {body[:200]}")

    def _extract_state(self, data: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
        try:
            relays = data["io"]["relay"]
            # keys may be strings like "0"
            first_key = next(iter(relays))
            status = relays[first_key]["relayStatus"]
            return int(status), data
        except Exception as exc:
            raise RuntimeError(f"Unexpected RRFB payload shape: {exc}; body={data}")

    def get_status(self) -> bool:
        data = self._req("GET")
        state, _ = self._extract_state(data)
        return bool(state)

    def get_status_detail(self) -> Dict[str, Any]:
        data = self._req("GET")
        state, payload = self._extract_state(data)
        return {"relay_status": state, "raw_status": payload}

    def set_status(self, on: bool) -> bool:
        data = self._req("GET")
        state, payload = self._extract_state(data)
        relays = payload["io"]["relay"]
        first_key = next(iter(relays))
        relays[first_key]["relayStatus"] = 1 if on else 0
        updated = self._req("PUT", json=payload)
        new_state, _ = self._extract_state(updated if updated else payload)
        return bool(new_state)

    def toggle(self) -> bool:
        data = self._req("GET")
        state, payload = self._extract_state(data)
        relays = payload["io"]["relay"]
        first_key = next(iter(relays))
        relays[first_key]["relayStatus"] = 0 if state else 1
        updated = self._req("PUT", json=payload)
        new_state, _ = self._extract_state(updated if updated else payload)
        return bool(new_state)


rrfb_client = RRFBClient(settings.rrfb_status_url, settings.rrfb_accept_header)
