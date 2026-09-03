from __future__ import annotations

from fastapi import FastAPI, HTTPException

from .commerce_login import CreatorCommerceLogin, CreatorLoginRequest, CreatorLoginResult
from .infrai_captcha import CaptchaVerifier, InfraiError, InfraiTransportError


def create_service(verifier: CaptchaVerifier | None = None) -> FastAPI:
    app = FastAPI(title="Creator social access")
    workflow = CreatorCommerceLogin(verifier or CaptchaVerifier.from_environment())

    @app.post("/creator/social-login", response_model=CreatorLoginResult)
    def social_login(request: CreatorLoginRequest) -> CreatorLoginResult:
        try:
            return workflow.admit(request)
        except InfraiError as exc:
            client_status = exc.status_code if 400 <= exc.status_code < 500 else 400
            raise HTTPException(
                status_code=client_status,
                detail={"code": exc.code, "error": exc.detail},
            ) from exc
        except InfraiTransportError as exc:
            raise HTTPException(status_code=503, detail="verification unavailable") from exc

    return app


app = create_service()

