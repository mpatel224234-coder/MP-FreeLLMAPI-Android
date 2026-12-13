import hashlib
import unittest

from backend.auth.flow import OAuthTransactionStore


class OAuthTransactionStoreTests(unittest.TestCase):
    def test_creates_pkce_s256_challenge(self):
        store = OAuthTransactionStore()
        tx, challenge = store.create("google-sign-in", "https://hub.example/callback")
        expected = OAuthTransactionStore._b64url(
            hashlib.sha256(tx.code_verifier.encode("ascii")).digest()
        )
        self.assertEqual(challenge, expected)
        self.assertGreaterEqual(len(tx.state), 40)
        self.assertGreaterEqual(len(tx.nonce), 40)

    def test_state_is_single_use(self):
        store = OAuthTransactionStore()
        tx, _ = store.create("google-sign-in", "https://hub.example/callback")
        self.assertEqual(store.consume(tx.state), tx)
        with self.assertRaises(ValueError):
            store.consume(tx.state)

    def test_rejects_non_https_redirect(self):
        store = OAuthTransactionStore()
        with self.assertRaises(ValueError):
            store.create("google-sign-in", "http://hub.example/callback")

    def test_expired_state_is_rejected(self):
        now = [1000]
        store = OAuthTransactionStore(ttl_seconds=60, clock=lambda: now[0])
        tx, _ = store.create("google-sign-in", "https://hub.example/callback")
        now[0] += 61
        with self.assertRaises(ValueError):
            store.consume(tx.state)


if __name__ == "__main__":
    unittest.main()
