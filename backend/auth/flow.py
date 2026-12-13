"""Secure OAuth transaction primitives (stdlib only).

This module prepares one-time OAuth/OIDC authorization transactions.
It does not perform token exchange or authenticate users by itself.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class OAuthTransaction:
    state: str
    nonce: str
    code_verifier: str
    created_at: int
    provider_id: str
    redirect_uri: str


class OAuthTransactionStore:
    """Short-lived, single-use transaction store.

    Production deployments must replace this process-local store with a
    shared, encrypted/secure datastore so multiple workers can validate
    callbacks consistently.
    """

    def __init__(self, ttl_seconds: int = 600, clock=time.time):
        if ttl_seconds < 60 or ttl_seconds > 900:
            raise ValueError("ttl_seconds must be between 60 and 900")
        self.ttl_seconds = ttl_seconds
        self._clock = clock
        self._items: Dict[str, OAuthTransaction] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _b64url(raw: bytes) -> str:
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    def create(self, provider_id: str, redirect_uri: str) -> tuple[OAuthTransaction, str]:
        if not provider_id or not redirect_uri.startswith("https://"):
            raise ValueError("provider_id and HTTPS redirect_uri are required")
        state = self._b64url(secrets.token_bytes(32))
        nonce = self._b64url(secrets.token_bytes(32))
        verifier = self._b64url(secrets.token_bytes(32))
        challenge = self._b64url(hashlib.sha256(verifier.encode("ascii")).digest())
        transaction = OAuthTransaction(
            state=state,
            nonce=nonce,
            code_verifier=verifier,
            created_at=int(self._clock()),
            provider_id=provider_id,
            redirect_uri=redirect_uri,
        )
        with self._lock:
            self._purge_expired()
            self._items[state] = transaction
        return transaction, challenge

    def consume(self, state: str) -> OAuthTransaction:
        if not state:
            raise ValueError("state is required")
        with self._lock:
            self._purge_expired()
            transaction = self._items.pop(state, None)
        if transaction is None:
            raise ValueError("unknown, expired, or already-used OAuth state")
        return transaction

    def _purge_expired(self) -> None:
        now = int(self._clock())
        expired = [
            state for state, item in self._items.items()
            if now - item.created_at > self.ttl_seconds
        ]
        for state in expired:
            self._items.pop(state, None)
