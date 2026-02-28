"""Tests for event deduplication logic in the rules engine consumer."""

import hashlib
from unittest.mock import MagicMock, patch


# ---------------------------------------------------------------------------
# Helpers – mirror the functions under test so we can test them in isolation
# without importing engine.main (which connects to Kafka/Redis on import).
# ---------------------------------------------------------------------------

DEDUP_TTL_SECONDS = 86400


def event_fingerprint(event: dict) -> str:
    event_id = event.get("event_id")
    if event_id:
        return str(event_id)
    key = f"{event.get('user_session')}:{event.get('event_type')}:{event.get('event_time')}:{event.get('product_id')}"
    return hashlib.sha256(key.encode()).hexdigest()


def is_duplicate(redis_client, fingerprint: str) -> bool:
    dedup_key = f"processed:{fingerprint}"
    was_set = redis_client.set(dedup_key, "1", nx=True, ex=DEDUP_TTL_SECONDS)
    return was_set is None


# ---------------------------------------------------------------------------
# event_fingerprint tests
# ---------------------------------------------------------------------------

class TestEventFingerprint:
    def _base_event(self):
        return {
            "user_session": "abc123",
            "event_type": "view",
            "event_time": "2026-02-05T13:36:47.736Z",
            "product_id": 4,
        }

    def test_uses_event_id_when_present(self):
        event = {**self._base_event(), "event_id": "explicit-id-xyz"}
        assert event_fingerprint(event) == "explicit-id-xyz"

    def test_falls_back_to_hash_when_no_event_id(self):
        event = self._base_event()
        fp = event_fingerprint(event)
        # Should be a 64-char hex SHA-256
        assert len(fp) == 64
        assert all(c in "0123456789abcdef" for c in fp)

    def test_same_event_produces_same_fingerprint(self):
        event = self._base_event()
        assert event_fingerprint(event) == event_fingerprint(event)

    def test_different_sessions_produce_different_fingerprints(self):
        event_a = {**self._base_event(), "user_session": "session-A"}
        event_b = {**self._base_event(), "user_session": "session-B"}
        assert event_fingerprint(event_a) != event_fingerprint(event_b)

    def test_different_event_times_produce_different_fingerprints(self):
        event_a = {**self._base_event(), "event_time": "2026-02-05T10:00:00.000Z"}
        event_b = {**self._base_event(), "event_time": "2026-02-05T11:00:00.000Z"}
        assert event_fingerprint(event_a) != event_fingerprint(event_b)

    def test_different_product_ids_produce_different_fingerprints(self):
        event_a = {**self._base_event(), "product_id": 1}
        event_b = {**self._base_event(), "product_id": 2}
        assert event_fingerprint(event_a) != event_fingerprint(event_b)

    def test_missing_fields_do_not_raise(self):
        # Partial events should still produce a fingerprint without crashing
        fp = event_fingerprint({})
        assert isinstance(fp, str)
        assert len(fp) == 64


# ---------------------------------------------------------------------------
# is_duplicate tests
# ---------------------------------------------------------------------------

class TestIsDuplicate:
    def test_first_occurrence_is_not_duplicate(self):
        redis_mock = MagicMock()
        # SET NX returns True (or the string "OK") when the key is new
        redis_mock.set.return_value = True

        assert is_duplicate(redis_mock, "fp-new") is False
        redis_mock.set.assert_called_once_with(
            "processed:fp-new", "1", nx=True, ex=DEDUP_TTL_SECONDS
        )

    def test_second_occurrence_is_duplicate(self):
        redis_mock = MagicMock()
        # SET NX returns None when the key already exists
        redis_mock.set.return_value = None

        assert is_duplicate(redis_mock, "fp-seen") is True

    def test_dedup_key_uses_processed_prefix(self):
        redis_mock = MagicMock()
        redis_mock.set.return_value = True

        is_duplicate(redis_mock, "somefingerprint")
        call_args = redis_mock.set.call_args
        assert call_args[0][0] == "processed:somefingerprint"

    def test_ttl_is_set(self):
        redis_mock = MagicMock()
        redis_mock.set.return_value = True

        is_duplicate(redis_mock, "fp")
        call_kwargs = redis_mock.set.call_args[1]
        assert call_kwargs["ex"] == DEDUP_TTL_SECONDS

    def test_nx_flag_is_set(self):
        redis_mock = MagicMock()
        redis_mock.set.return_value = True

        is_duplicate(redis_mock, "fp")
        call_kwargs = redis_mock.set.call_args[1]
        assert call_kwargs["nx"] is True
