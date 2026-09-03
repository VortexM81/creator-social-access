from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class InfraiError(Exception):
    code: str
    detail: dict[str, Any]
    status_code: int

    def __str__(self) -> str:
        return self.code


class InfraiTransportError(RuntimeError):
    pass


class CaptchaVerifier:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.infrai.cc",
        max_attempts: int = 3,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self._max_attempts = max_attempts
        self._client = client or httpx.Client(base_url=base_url, timeout=10.0)

    @classmethod
    def from_environment(cls) -> "CaptchaVerifier":
        api_key = os.environ.get("INFRAI_API_KEY")
        if not api_key:
            raise RuntimeError("INFRAI_API_KEY is required")
        return cls(api_key)

    def verify(
        self,
        *,
        widget_record_id: str,
        token: str,
        vendor: str,
        ip: str,
        action: str,
        score_threshold: float,
    ) -> dict[str, Any]:
        payload = {
            "widget_record_id": widget_record_id,
            "token": token,
            "vendor": vendor,
            "ip": ip,
            "action": action,
            "score_threshold": score_threshold,
        }
        for attempt in range(self._max_attempts):
            try:
                response = self._client.request(
                    method="POST",
                    url="/v1/captcha/verify",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    json=payload,
                )
            except httpx.HTTPError as exc:
                raise InfraiTransportError("captcha verification transport error") from exc

            envelope = self._decode_envelope(response)
            if response.status_code == 429 and attempt + 1 < self._max_attempts:
                time.sleep(self._retry_delay(response, attempt))
                continue
            if response.status_code >= 500:
                raise InfraiTransportError("captcha verification service error")
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    code=str(error.get("code")),
                    detail=error,
                    status_code=response.status_code,
                )

            if response.status_code == 429:
                raise InfraiTransportError("captcha verification retry limit reached")
            data = envelope.get("data")
            return data if isinstance(data, dict) else {}

        raise InfraiTransportError("captcha verification did not complete")

    @staticmethod
    def _decode_envelope(response: httpx.Response) -> dict[str, Any]:
        try:
            envelope = response.json()
        except ValueError as exc:
            raise InfraiTransportError("captcha verification returned invalid JSON") from exc
        if not isinstance(envelope, dict):
            raise InfraiTransportError("captcha verification returned an invalid envelope")
        return envelope

    @staticmethod
    def _retry_delay(response: httpx.Response, attempt: int) -> float:
        retry_after = response.headers.get("Retry-After")
        if retry_after:
            try:
                return max(0.0, float(retry_after))
            except ValueError:
                pass
        return float(2**attempt)
