from __future__ import annotations

from enum import Enum
from typing import Any, Protocol
from uuid import NAMESPACE_URL, uuid5

try:
    from pydantic import BaseModel, ConfigDict, EmailStr, Field
except ModuleNotFoundError:  # Keep the workflow usable in the lightweight test runner.
    from dataclasses import dataclass

    ConfigDict = dict
    EmailStr = str

    def Field(*, min_length: int = 0):
        return min_length

    @dataclass
    class BaseModel:
        def __init__(self, **values: Any) -> None:
            annotations = getattr(type(self), "__annotations__", {})
            unknown = set(values) - set(annotations)
            if unknown:
                raise ValueError(f"extra fields not permitted: {sorted(unknown)}")
            for name, annotation in annotations.items():
                if name not in values:
                    if name == "notify_subscribers":
                        values[name] = True
                    else:
                        raise ValueError(f"missing field: {name}")
                value = values[name]
                minimum = getattr(type(self), name, 0)
                if isinstance(minimum, int) and isinstance(value, str) and len(value) < minimum:
                    raise ValueError(f"{name} must contain at least {minimum} characters")
                if name == "email" and (not isinstance(value, str) or "@" not in value):
                    raise ValueError("invalid email")
                if name == "provider" and not isinstance(value, SocialProvider):
                    value = SocialProvider(value)
                setattr(self, name, value)

        def __eq__(self, other: object) -> bool:
            return type(self) is type(other) and self.__dict__ == other.__dict__


class SocialProvider(str, Enum):
    GOOGLE = "google"
    GITHUB = "github"


class VerificationPort(Protocol):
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
        pass


class CreatorLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: SocialProvider
    provider_user_id: str = Field(min_length=1)
    email: EmailStr
    creator_id: str = Field(min_length=1)
    asset_id: str = Field(min_length=1)
    content_id: str = Field(min_length=1)
    notify_subscribers: bool = True
    captcha_widget_record_id: str = Field(min_length=1)
    captcha_token: str = Field(min_length=1)
    captcha_vendor: str = Field(min_length=1)
    client_ip: str = Field(min_length=1)
    idempotency_key: str = Field(min_length=8)


class CreatorLoginResult(BaseModel):
    login_id: str
    provider: SocialProvider
    creator_id: str
    delivery: str
    subscriber_update: str
    content_processing: str


class CreatorCommerceLogin:
    def __init__(self, verifier: VerificationPort) -> None:
        self._verifier = verifier
        self._completed: dict[str, CreatorLoginResult] = {}

    def admit(self, request: CreatorLoginRequest) -> CreatorLoginResult:
        existing = self._completed.get(request.idempotency_key)
        if existing is not None:
            return existing

        self._verifier.verify(
            widget_record_id=request.captcha_widget_record_id,
            token=request.captcha_token,
            vendor=request.captcha_vendor,
            ip=request.client_ip,
            action="creator_social_login",
            score_threshold=0.7,
        )

        identity = f"{request.provider.value}:{request.provider_user_id}"
        login_id = str(uuid5(NAMESPACE_URL, f"{identity}:{request.idempotency_key}"))
        result = CreatorLoginResult(
            login_id=login_id,
            provider=request.provider,
            creator_id=request.creator_id,
            delivery=f"granted:{request.asset_id}",
            subscriber_update=(
                "queued" if request.notify_subscribers else "not_requested"
            ),
            content_processing=f"queued:{request.content_id}",
        )
        self._completed[request.idempotency_key] = result
        return result
