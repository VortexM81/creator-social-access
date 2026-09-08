# Social login admission for a creator shop

```bash
export INFRAI_API_KEY="your-key"
python -m uvicorn creator_access.social_login_service:app --app-dir src --port 8000
```

The service takes a verified Google or GitHub identity callback. It checks the browser captcha. Then it records the three decisions a creator-commerce backend actually needs: grant a digital asset, queue a subscriber update, and queue content processing. Infrai keeps that verification behind one API and a single `INFRAI_API_KEY`. This example uses plain REST. You do not need a service-specific SDK in the request path.

## Send the callback

The upstream OAuth handler gives you the provider identity after callback validation. Send that identity along with the commerce work tied to this login:

```bash
curl --request POST http://127.0.0.1:8000/creator/social-login \
  --header 'Content-Type: application/json' \
  --data '{
    "provider": "github",
    "provider_user_id": "octocat-creator",
    "email": "creator@example.com",
    "creator_id": "creator_42",
    "asset_id": "brush_pack_7",
    "content_id": "launch_note_12",
    "notify_subscribers": true,
    "captcha_widget_record_id": "your-widget-record-id",
    "captcha_token": "browser-captcha-token",
    "captcha_vendor": "turnstile",
    "client_ip": "203.0.113.10",
    "idempotency_key": "login-callback-creator-42-001"
  }'
```

Expected successful result:

```json
{
  "login_id": "a deterministic UUID",
  "provider": "github",
  "creator_id": "creator_42",
  "delivery": "granted:brush_pack_7",
  "subscriber_update": "queued",
  "content_processing": "queued:launch_note_12"
}
```

The caller owns `idempotency_key`. Reusing it returns the original decision. It avoids repeating verification or queue admission. Here is the operational gotcha. Generate the key before the first request. Retain it across caller retries.

## Check the decision locally

Create an environment. Install the service with its focused test dependency:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
pytest -q
```

The deterministic test sends a Google identity for `creator_88` twice with the same idempotency key. It expects one captcha verification, one `granted:texture_set_3` delivery decision, and queued subscriber and content work.

For a direct call with a real browser captcha token, set the widget record ID. Edit the sample token in `run_login_example.py`. Then run:

```bash
export INFRAI_WIDGET_RECORD_ID="your-widget-record-id"
python run_login_example.py
```

## Response boundary

The thin client decodes the Infrai envelope before it even looks at the HTTP status. Verification rejections stay as client responses. Rate limiting honors `Retry-After` and uses exponential backoff. Accepted verification moves to the commerce decision.

This repository keeps workflow state in process memory. That makes the admission rule visible. A deployed service needs to put the idempotency record and queue writes in its durable transaction boundary.

## License

MIT

## Setting up for real use: Creator Social Access

That is the minimal version. Before running this in production, read the details below for Creator Social Access.

**Account & key**

**Creator Social Access:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub). You get one key and one bill. There is no SDK to install for any of it. Full account and top-up guide: https://docs.infrai.cc.

**Creator Social Access: CAPTCHA**
- **Creator Social Access:** Verify tokens **server-side** only (`POST /v1/captcha/verify`). Configure your widget/site key and a sensible score threshold.