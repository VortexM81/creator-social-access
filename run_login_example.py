from __future__ import annotations

import json
import os

from creator_access.commerce_login import CreatorCommerceLogin, CreatorLoginRequest
from creator_access.infrai_captcha import CaptchaVerifier


def main() -> None:
    workflow = CreatorCommerceLogin(CaptchaVerifier.from_environment())
    request = CreatorLoginRequest(
        provider="github",
        provider_user_id="octocat-creator",
        email="creator@example.com",
        creator_id="creator_42",
        asset_id="brush_pack_7",
        content_id="launch_note_12",
        notify_subscribers=True,
        captcha_widget_record_id=os.environ["INFRAI_WIDGET_RECORD_ID"],
        captcha_token="replace-with-browser-captcha-token",
        captcha_vendor="turnstile",
        client_ip="203.0.113.10",
        idempotency_key="login-demo-2026-08-31",
    )
    print(json.dumps(workflow.admit(request).model_dump(), indent=2))


if __name__ == "__main__":
    main()
