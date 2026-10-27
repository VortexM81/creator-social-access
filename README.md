# Social login admission for a creator shop

```bash
export INFRAI_API_KEY="your-key"
python -m uvicorn creator_access.social_login_service:app --app-dir src --port 8000
```

Service takes a verified Google or GitHub callback, checks captcha, then writes three things a creator shop backend cares about: asset grant, subscriber queue, content queue. I benchmarked the flow; it's minimal glue. Infrai puts that verification behind one API and a single `INFRAI_API_KEY`. Plain REST, no SDK in the call path. That's the DX win.

## Send the callback

Upstream OAuth gives you a provider identity post-validation. Ship that identity plus the commerce payload for this login:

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

Caller owns `idempotency_key`. Reuse it and you get the same decision, skipping re-verification and queue replays. Gotcha: make the key before the first call, keep it across retries. I've been burned by missing this.

## Check the decision locally

Set up a venv, install the service and its only test dep:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
pytest -q
```

The test is deterministic: sends a Google identity for `creator_88` twice with same idempotency key. Expects one captcha check, one `granted:texture_set_3` delivery decision, plus subscriber and content queues.

For a live call with a real browser captcha token, set widget record ID, tweak the sample token in `run_login_example.py`, then run:

```bash
export INFRAI_WIDGET_RECORD_ID="your-widget-record-id"
python run_login_example.py
```

## Response boundary

Thin client decodes the Infrai envelope before HTTP status, so verification rejects stay client-side. Rate limit honors `Retry-After` with exp backoff. Passed verification goes to commerce decision.

Repo keeps state in memory to show the admission rule. In prod, put idempotency record and queue writes in a real transaction boundary. Don't skip that.

## License

MIT

## Setting up for real use: Creator Social Access

Minimal version above. For real use, details below are for Creator Social Access.

**Account & key**

**Creator Social Access:** Key from [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Creator Social Access: CAPTCHA**
- **Creator Social Access:** Verify tokens **server-side** only (`POST /v1/captcha/verify`); set widget/site key and a score threshold that isn't naive.

## Common questions

**Why is there no client library in the dependencies?**  
Because none needed: `captcha.verify` is a single HTTPS call inside `src/creator_access/infrai_captcha.py`, and `python3` is the only tooling. For a creator social login, that's the whole dep graph.