"""Flagged wallet watchlist for ValiGuard AI anomaly scoring."""

from __future__ import annotations

import json
import logging
import os
from threading import RLock
from typing import Any, Dict, Iterable, Optional

logger = logging.getLogger(__name__)

_SENTINEL_ADDRESSES = {"", "unknown", "none", "null"}


def _normalize_address(address: Optional[str]) -> Optional[str]:
    if not address or not isinstance(address, str):
        return None
    cleaned = address.strip().lower()
    if cleaned in _SENTINEL_ADDRESSES:
        return None
    return cleaned


class WalletWatchlist:
    """Instance-scoped, thread-safe watchlist for flagged sender/receiver wallets."""

    def __init__(
        self,
        initial_addresses: Optional[Iterable[str]] = None,
        env_var: str = "VALIGUARD_FLAGGED_WALLETS",
        watchlist_path_env: str = "VALIGUARD_WATCHLIST_PATH",
    ) -> None:
        self._lock = RLock()
        self._entries: Dict[str, str] = {}

        if initial_addresses:
            for addr in initial_addresses:
                self.flag_address(addr, reason="Flagged wallet interaction (watchlist)")

        self._load_from_env(env_var)
        self._load_from_file_env(watchlist_path_env)

    def _load_from_env(self, env_var: str) -> None:
        raw = os.getenv(env_var, "")
        if not raw:
            return
        for item in raw.split(","):
            self.flag_address(item, reason="Flagged wallet interaction (watchlist)")

    def _load_from_file_env(self, watchlist_path_env: str) -> None:
        path = os.getenv(watchlist_path_env, "").strip()
        if not path or not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, ValueError) as exc:
            logger.warning("Failed to load wallet watchlist from %s: %s", path, exc)
            return

        if isinstance(payload, dict) and "flagged_wallets" in payload:
            payload = payload["flagged_wallets"]

        if isinstance(payload, list):
            for entry in payload:
                if isinstance(entry, str):
                    self.flag_address(entry, reason="Flagged wallet interaction (watchlist)")
                elif isinstance(entry, dict) and entry.get("address"):
                    self.flag_address(
                        entry["address"],
                        reason=str(entry.get("reason") or "Flagged wallet interaction (watchlist)"),
                    )
        elif isinstance(payload, dict):
            for addr, reason in payload.items():
                self.flag_address(
                    str(addr),
                    reason=str(reason or "Flagged wallet interaction (watchlist)"),
                )

    def flag_address(
        self,
        address: str,
        reason: str = "Flagged wallet interaction (watchlist)",
    ) -> bool:
        """Add or update a flagged wallet address on this watchlist instance."""
        normalized = _normalize_address(address)
        if normalized is None:
            return False
        cleaned_reason = (reason or "Flagged wallet interaction (watchlist)").strip()
        with self._lock:
            self._entries[normalized] = cleaned_reason
        return True

    def unflag_address(self, address: str) -> bool:
        """Remove a wallet address from this watchlist instance if present."""
        normalized = _normalize_address(address)
        if normalized is None:
            return False
        with self._lock:
            return self._entries.pop(normalized, None) is not None

    def check_address(self, address: Optional[str]) -> Optional[str]:
        """Return the watchlist reason if `address` is flagged, else None."""
        normalized = _normalize_address(address)
        if normalized is None:
            return None
        with self._lock:
            return self._entries.get(normalized)

    def is_flagged(self, address: Optional[str]) -> bool:
        """Return True if `address` is present on this watchlist."""
        return self.check_address(address) is not None

    def list_addresses(self) -> Dict[str, str]:
        """Return a snapshot mapping of flagged addresses to reasons."""
        with self._lock:
            return dict(self._entries)

    def match_transaction(self, transaction: Any) -> Optional[Dict[str, str]]:
        """Check whether a transaction's sender or receiver matches the watchlist."""
        sender = _normalize_address(getattr(transaction, "sender", None))
        receiver = _normalize_address(getattr(transaction, "receiver", None))

        with self._lock:
            sender_reason = self._entries.get(sender) if sender else None
            receiver_reason = self._entries.get(receiver) if receiver else None

        if sender_reason and receiver_reason:
            return {
                "address": sender,  # type: ignore[dict-item]
                "role": "both",
                "reason": sender_reason,
            }
        if sender_reason:
            return {
                "address": sender,  # type: ignore[dict-item]
                "role": "sender",
                "reason": sender_reason,
            }
        if receiver_reason:
            return {
                "address": receiver,  # type: ignore[dict-item]
                "role": "receiver",
                "reason": receiver_reason,
            }
        return None
