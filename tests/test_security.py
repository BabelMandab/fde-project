import time

from app.security import hash_api_key, sign_webhook, verify_api_key, verify_webhook


def test_api_keys_are_hashed_and_verified():
    raw = "high-entropy-secret"
    digest = hash_api_key(raw)
    assert raw not in digest
    assert verify_api_key(raw, digest)
    assert not verify_api_key("incorrect", digest)


def test_signed_webhook_accepts_valid_fresh_signature():
    secret, body = "webhook-secret", b'{"id":"evt-1"}'
    timestamp = str(int(time.time()))
    signature = sign_webhook(secret, timestamp, body)
    assert verify_webhook(secret, timestamp, body, signature)


def test_signed_webhook_rejects_tampering_and_replay():
    secret, body = "webhook-secret", b'{"id":"evt-1"}'
    timestamp = str(int(time.time()) - 1000)
    signature = sign_webhook(secret, timestamp, body)
    assert not verify_webhook(secret, timestamp, body, signature, max_skew_seconds=60)
    fresh = str(int(time.time()))
    signature = sign_webhook(secret, fresh, body)
    assert not verify_webhook(secret, fresh, body + b" ", signature)
