from typing import Any

from creator_access.commerce_login import CreatorCommerceLogin, CreatorLoginRequest


class RecordingVerifier:
    def __init__(self) -> None:
        self.calls = 0

    def verify(self, **request: Any) -> dict[str, Any]:
        self.calls += 1
        assert request["widget_record_id"] == "widget_record_88"
        assert request["action"] == "creator_social_login"
        assert request["score_threshold"] == 0.7
        return {"verified": True}


def test_verified_login_grants_asset_and_queues_creator_work_once() -> None:
    verifier = RecordingVerifier()
    workflow = CreatorCommerceLogin(verifier)
    request = CreatorLoginRequest(
        provider="google",
        provider_user_id="google-subject-88",
        email="artist@example.com",
        creator_id="creator_88",
        asset_id="texture_set_3",
        content_id="subscriber_post_9",
        notify_subscribers=True,
        captcha_widget_record_id="widget_record_88",
        captcha_token="captcha-response",
        captcha_vendor="turnstile",
        client_ip="198.51.100.8",
        idempotency_key="google-login-00088",
    )

    first = workflow.admit(request)
    repeated = workflow.admit(request)

    assert first == repeated
    assert first.delivery == "granted:texture_set_3"
    assert first.subscriber_update == "queued"
    assert first.content_processing == "queued:subscriber_post_9"
    assert verifier.calls == 1
