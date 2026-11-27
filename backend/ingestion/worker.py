from __future__ import annotations

import logging
import base64
import hashlib
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

import requests
from sqlalchemy.exc import IntegrityError

from qie_node_manager import QIENodeManager

# Phase 2 ML scoring.
from ml.anomaly_model import AnomalyModel, get_model as get_anomaly_model

# Canonical 4-tier severity scale
from core.severity import (
    is_alerting_severity,
    severity_from_score as _canonical_severity_from_score,
)
from core.scoring import score_and_persist_transaction

# Phase 1 DB layer
from database.db import DatabaseManager, DatabaseConfig
from database.models import (
    Alert,
    Bridge,
    BridgeStatus,
    SeverityLevel,
    Transaction,
    TransactionStatus,
    Validator,
)

logger = logging.getLogger(__name__)


def _severity_from_score(score_0_100: float) -> str:
    """Map a 0-100 anomaly score to a canonical severity tier string."""
    return _canonical_severity_from_score(score_0_100)


def _severity_enum(severity_str: str) -> SeverityLevel:
    """Convert a severity string to the SeverityLevel enum."""
    mapping = {
        "low": SeverityLevel.LOW,
        "medium": SeverityLevel.MEDIUM,
        "high": SeverityLevel.HIGH,
        "critical": SeverityLevel.CRITICAL,
    }
    return mapping.get(severity_str, SeverityLevel.LOW)


def _coerce_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    """
    Convert RPC payload values (float, int, hex wei/aqie strings, or Cosmos
    coin dicts/lists) into a normalized float token amount.
    """
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, list):
        if not value:
            return default
        return _coerce_float(value[0], default=default)
    if isinstance(value, dict):
        amt = value.get("amount", value.get("value"))
        denom = str(value.get("denom", "")).lower()
        parsed = _coerce_float(amt, default=default)
        if parsed is not None:
            if denom == "aqie":
                return parsed / 1e18
            if denom == "uqie":
                return parsed / 1e6
        return parsed
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return default
        if s.startswith(("0x", "0X")):
            try:
                raw_int = int(s, 16)
                return float(raw_int) / 1e18
            except ValueError:
                return default
        lower = s.lower()
        for suffix, divisor in (
            ("aqie", 1e18),
            ("wei", 1e18),
            ("uqie", 1e6),
            ("qie", 1.0),
        ):
            if lower.endswith(suffix):
                num_part = lower[: -len(suffix)].strip()
                try:
                    val = float(num_part)
                    return val / divisor
                except ValueError:
                    return default
        try:
            return float(s)
        except ValueError:
            return default
    return default


def _iso_to_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 or hex epoch timestamp; return None on failure."""
    if not value:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.utcfromtimestamp(float(value))
        except (ValueError, OSError):
            return None
    if isinstance(value, str) and value.startswith(("0x", "0X")):
        try:
            return datetime.utcfromtimestamp(int(value, 16))
        except (ValueError, OSError):
            return None
    try:
        ts = str(value).rstrip("Z")
        if "+" in ts:
            ts = ts.split("+", 1)[0]
        if "." in ts:
            head, frac = ts.split(".", 1)
            ts = f"{head}.{frac[:6]}"
        return datetime.fromisoformat(ts)
    except (ValueError, TypeError):
        return None


def raw_entry_bytes(entry: Any) -> bytes:
    """Return the raw bytes represented by a Tendermint entry."""
    if isinstance(entry, bytes):
        return entry
    if isinstance(entry, bytearray):
        return bytes(entry)
    if isinstance(entry, str):
        try:
            return base64.b64decode(entry, validate=True)
        except Exception:
            return entry.encode("utf-8")
    return json.dumps(entry, sort_keys=True, separators=(",", ":")).encode("utf-8")


def deterministic_raw_hash(entry: Any) -> str:
    """Hash decoded raw transaction bytes consistently across RPC surfaces."""
    return hashlib.sha256(raw_entry_bytes(entry)).hexdigest()


_EVM_CHAIN_NAMES: Dict[int, str] = {
    1: "Ethereum",
    56: "BSC",
    137: "Polygon",
    43114: "Avalanche",
    1990: "QIE",
    1983: "QIE Testnet",
}


def _parse_evm_chain_id(raw_chain_id: Any) -> Optional[int]:
    if raw_chain_id is None:
        return None
    if isinstance(raw_chain_id, int):
        return raw_chain_id
    if isinstance(raw_chain_id, str):
        stripped = raw_chain_id.strip()
        if not stripped:
            return None
        try:
            return int(stripped, 16) if stripped.startswith(("0x", "0X")) else int(stripped)
        except ValueError:
            return None
    return None


def _decode_erc20_calldata(input_hex: Any) -> Optional[Dict[str, Any]]:
    """Pure parser for ERC-20 transfer(address,uint256) and transferFrom(address,address,uint256)."""
    if not isinstance(input_hex, str) or not input_hex.startswith(("0x", "0X")):
        return None
    hex_data = input_hex[2:]
    if len(hex_data) < 8:
        return None
    selector = hex_data[:8].lower()
    if selector == "a9059cbb" and len(hex_data) >= 8 + 64 + 64:
        to_word = hex_data[8 : 8 + 64]
        amt_word = hex_data[8 + 64 : 8 + 128]
        try:
            return {
                "method": "transfer",
                "receiver": "0x" + to_word[24:64].lower(),
                "raw_amount": int(amt_word, 16),
            }
        except ValueError:
            return None
    if selector == "23b872dd" and len(hex_data) >= 8 + 64 * 3:
        from_word = hex_data[8 : 8 + 64]
        to_word = hex_data[8 + 64 : 8 + 128]
        amt_word = hex_data[8 + 128 : 8 + 192]
        try:
            return {
                "method": "transferFrom",
                "sender": "0x" + from_word[24:64].lower(),
                "receiver": "0x" + to_word[24:64].lower(),
                "raw_amount": int(amt_word, 16),
            }
        except ValueError:
            return None
    return None


def _try_decode_ibc_packet_data(raw_packet_data: Any) -> Dict[str, Any]:
    """Decode Cosmos IBC packet data dict or base64 JSON payload safely."""
    if isinstance(raw_packet_data, dict):
        return raw_packet_data
    if isinstance(raw_packet_data, str):
        candidate = raw_packet_data.strip()
        if candidate.startswith("{"):
            try:
                parsed = json.loads(candidate)
                return parsed if isinstance(parsed, dict) else {}
            except ValueError:
                return {}
        try:
            decoded = base64.b64decode(candidate, validate=True).decode("utf-8")
            parsed = json.loads(decoded)
            return parsed if isinstance(parsed, dict) else {}
        except Exception:  # noqa: BLE001
            return {}
    return {}


def _try_decode_raw_entry(raw_entry: Any) -> Optional[Dict[str, Any]]:
    """
    Attempt to decode a raw Tendermint / Cosmos / EVM transaction entry into
    structured fields.
    """
    payload: Optional[Dict[str, Any]] = None
    if isinstance(raw_entry, dict):
        payload = raw_entry
    else:
        raw_bytes = raw_entry_bytes(raw_entry)
        try:
            text = raw_bytes.decode("utf-8").strip()
            if text.startswith("{") and text.endswith("}"):
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    payload = parsed
        except (UnicodeDecodeError, ValueError):
            payload = None

    if not payload:
        return None

    tx_val = payload.get("value") if isinstance(payload.get("value"), dict) else None
    body_val = payload.get("body") if isinstance(payload.get("body"), dict) else None
    msgs = []
    if tx_val and isinstance(tx_val.get("msg"), list):
        msgs = tx_val["msg"]
    elif body_val and isinstance(body_val.get("messages"), list):
        msgs = body_val["messages"]
    elif isinstance(payload.get("msgs"), list):
        msgs = payload["msgs"]

    if msgs and isinstance(msgs[0], dict):
        first_msg = msgs[0]
        msg_inner = first_msg.get("value") if isinstance(first_msg.get("value"), dict) else first_msg
        msg_type = str(first_msg.get("@type") or first_msg.get("type") or "").lower()
        packet = msg_inner.get("packet") if isinstance(msg_inner.get("packet"), dict) else {}
        packet_data = _try_decode_ibc_packet_data(packet.get("data")) if packet else {}

        sender = (
            msg_inner.get("from_address")
            or msg_inner.get("sender")
            or msg_inner.get("signer")
            or packet_data.get("sender")
        )
        receiver = (
            msg_inner.get("to_address")
            or msg_inner.get("receiver")
            or msg_inner.get("recipient")
            or packet_data.get("receiver")
        )
        raw_amt = (
            msg_inner["amount"]
            if "amount" in msg_inner
            else msg_inner.get("token", msg_inner.get("value"))
        )
        if raw_amt is None and packet_data:
            raw_amt = {
                "amount": packet_data.get("amount"),
                "denom": packet_data.get("denom", ""),
            }
        value = _coerce_float(raw_amt)

        src_ch = msg_inner.get("source_channel") or packet.get("source_channel")
        dst_ch = (
            msg_inner.get("destination_channel")
            or msg_inner.get("dest_channel")
            or packet.get("destination_channel")
        )
        is_ibc = bool(packet or src_ch or dst_ch or "ibc" in msg_type)

        source_chain = (
            msg_inner.get("source_chain")
            or msg_inner.get("sourceChain")
            or payload.get("source_chain")
        )
        destination_chain = (
            msg_inner.get("destination_chain")
            or msg_inner.get("destinationChain")
            or msg_inner.get("dest_chain")
            or payload.get("destination_chain")
        )
        if is_ibc:
            if not source_chain:
                source_chain = (
                    f"IBC ({src_ch})"
                    if ("recv" in msg_type or packet) and src_ch
                    else ("QIE" if "transfer" in msg_type else "IBC")
                )
            if not destination_chain:
                destination_chain = (
                    f"IBC ({dst_ch or src_ch})"
                    if "transfer" in msg_type and (dst_ch or src_ch)
                    else "QIE"
                )
        else:
            if not source_chain and (sender or receiver):
                source_chain = "QIE"
            if not destination_chain and (sender or receiver):
                destination_chain = "QIE"

        tx_hash = str(
            payload.get("hash")
            or payload.get("tx_hash")
            or payload.get("txHash")
            or deterministic_raw_hash(raw_entry)
        )
        if any(x is not None for x in (sender, receiver, value)):
            return {
                "tx_hash": tx_hash,
                "sender": sender,
                "receiver": receiver,
                "value": value,
                "source_chain": source_chain,
                "destination_chain": destination_chain,
            }

    sender = payload.get("sender") or payload.get("from") or payload.get("from_address")
    receiver = payload.get("receiver") or payload.get("to") or payload.get("to_address")
    raw_val = payload.get("value") if not isinstance(payload.get("value"), dict) else None
    if raw_val is None:
        raw_val = payload.get("amount")
    value = _coerce_float(raw_val)
    source_chain = (
        payload.get("source_chain")
        or payload.get("sourceChain")
        or ("QIE" if (sender or receiver) else None)
    )
    destination_chain = (
        payload.get("destination_chain")
        or payload.get("destinationChain")
        or payload.get("dest_chain")
        or ("QIE" if (sender or receiver) else None)
    )
    tx_hash = str(
        payload.get("hash")
        or payload.get("tx_hash")
        or payload.get("txHash")
        or deterministic_raw_hash(raw_entry)
    )

    if any(x is not None for x in (sender, receiver, value)):
        return {
            "tx_hash": tx_hash,
            "sender": sender,
            "receiver": receiver,
            "value": value,
            "source_chain": source_chain,
            "destination_chain": destination_chain,
        }

    return None


def _classify_evm_input_route(input_hex: str, value: Optional[float]) -> str:
    """Classify an EVM transaction by its 4-byte function selector and value."""
    selector = (input_hex or "0x")[:10].lower()
    if selector in ("0xa9059cbb", "0x23b872dd", "0x095ea7b3"):
        return "QIE Token Bridge"
    if selector in ("0x38ed1739", "0x7ff36ab5", "0x18cbafe5", "0xe8e33700"):
        return "QIEDEX Liquidity Pool"
    if selector and selector != "0x" and len(selector) >= 10:
        return "QIE Smart Contract"
    if (value or 0.0) > 0:
        return "QIE Native Bridge"
    return "QIE Smart Contract"


def normalize_transaction(
    raw_tx: Dict[str, Any],
    bridge_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Normalize a raw QIE Tendermint or EVM RPC transaction payload into the
    Transaction schema shape (with honest zero values for 0-QIE contract calls).
    """
    tx = raw_tx if isinstance(raw_tx, dict) else {}
    raw_entry = tx.get("_raw_entry")

    raw_erc20_amount: Optional[int] = None
    explicit_asset_address = tx.get("asset_address")
    explicit_asset_symbol = tx.get("asset_symbol")
    explicit_bridge_address = tx.get("bridge_address")

    if raw_entry is not None:
        decoded = _try_decode_raw_entry(raw_entry)
        if decoded is not None:
            tx_hash = decoded["tx_hash"]
            sender = decoded["sender"]
            receiver = decoded["receiver"]
            value = decoded["value"]
            source_chain = decoded["source_chain"]
            destination_chain = decoded["destination_chain"]
        else:
            tx_hash = deterministic_raw_hash(raw_entry)
            sender = None
            receiver = None
            value = None
            source_chain = None
            destination_chain = None
    else:
        tx_hash = str(
            tx.get("hash") or tx.get("tx_hash") or tx.get("txHash") or ""
        )
        sender = tx.get("sender") or tx.get("from") or tx.get("from_address")
        receiver = tx.get("receiver") or tx.get("to") or tx.get("to_address")
        raw_val = tx.get("value") if tx.get("value") is not None else tx.get("amount")
        value = _coerce_float(raw_val)
        source_chain = tx.get("source_chain") or tx.get("sourceChain")
        destination_chain = (
            tx.get("destination_chain")
            or tx.get("destinationChain")
            or tx.get("dest_chain")
        )

        is_evm_tx = "blockNumber" in tx or "chainId" in tx or "gasPrice" in tx
        chain_id_int = _parse_evm_chain_id(tx.get("chainId"))
        input_hex = str(tx.get("input") or "0x")

        if (value is None or value == 0.0) and receiver:
            erc20 = _decode_erc20_calldata(input_hex)
            if erc20 is not None:
                # Capture the ERC-20 token contract address BEFORE replacing receiver/sender.
                token_contract = str(receiver).lower()
                explicit_asset_address = explicit_asset_address or token_contract
                explicit_bridge_address = explicit_bridge_address or token_contract
                explicit_asset_symbol = explicit_asset_symbol or "ERC20"
                if "sender" in erc20:
                    sender = erc20["sender"]
                receiver = erc20["receiver"]

                raw_erc20_amount = erc20["raw_amount"]
                explicit_decimals = tx.get("decimals", tx.get("token_decimals"))
                if explicit_decimals is not None:
                    try:
                        dec_int = int(explicit_decimals)
                        if 0 <= dec_int <= 255:
                            value = round(raw_erc20_amount / (10 ** dec_int), 6)
                            raw_erc20_amount = None
                    except (ValueError, TypeError):
                        value = None
                else:
                    # Leave value None until IngestionWorker._handle_raw resolves decimals()
                    # or Explorer /token-transfers provides normalized token units.
                    value = None

        if (sender or receiver) and source_chain is None and is_evm_tx:
            if chain_id_int is not None and chain_id_int in _EVM_CHAIN_NAMES and chain_id_int != 1990:
                source_chain = _EVM_CHAIN_NAMES[chain_id_int]
            else:
                source_chain = _classify_evm_input_route(input_hex, value)
        if (sender or receiver) and destination_chain is None and is_evm_tx:
            destination_chain = "QIE"

    raw_ts = (
        tx.get("timestamp")
        or tx.get("time")
        or (tx.get("tx_result", {}) or {}).get("timestamp")
    )
    timestamp = _iso_to_datetime(raw_ts) or datetime.utcnow()

    if tx.get("status") in ("pending", "confirmed", "failed"):
        status = tx["status"]
    elif tx.get("_source") == "block" or tx.get("height") is not None or tx.get("blockNumber") is not None:
        status = "confirmed"
    elif tx.get("_source") == "mempool":
        status = "pending"
    else:
        status = "pending"

    bridge_chain_name = tx.get("bridge_chain_name") or source_chain
    bridge_address = explicit_bridge_address
    if not bridge_address and bridge_chain_name:
        if receiver and str(bridge_chain_name) != "QIE Native Transfer":
            bridge_address = str(receiver).lower()
        else:
            bridge_address = "bridge:qie:native-transfer"

    default_symbol = "QIE" if value is not None and sender else None
    result = {
        "tx_hash": tx_hash,
        "bridge_id": bridge_id,
        "source_chain": source_chain,
        "destination_chain": destination_chain,
        "value": value,
        "asset_symbol": explicit_asset_symbol if explicit_asset_symbol is not None else default_symbol,
        "asset_address": explicit_asset_address,
        "sender": sender,
        "receiver": receiver,
        "bridge_address": bridge_address,
        "bridge_chain_name": bridge_chain_name,
        "timestamp": timestamp,
        "status": status,
        "anomaly_score": None,
        "is_flagged": False,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    if raw_erc20_amount is not None:
        result["_raw_erc20_amount"] = raw_erc20_amount
    return result


class IngestionWorker:
    """
    Polls QIE mempool/blocks via QIENodeManager (Tendermint RPC, Standard EVM
    JSON-RPC, and QIE Mainnet Explorer API v2), normalizes each newly-seen
    transaction, scores it with the Isolation Forest anomaly model, and
    persists Transaction + AnomalyDetection + Alert rows to the database.
    """

    def __init__(
        self,
        node_manager: Optional[QIENodeManager] = None,
        db_manager: Optional[DatabaseManager] = None,
        anomaly_model: Optional[AnomalyModel] = None,
        poll_interval: float = 2.5,
        max_backoff: float = 10.0,
        bridge_id: Optional[int] = None,
        on_new_transaction: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        self.node_manager = node_manager or QIENodeManager()

        if db_manager is None:
            db_manager = DatabaseManager(DatabaseConfig())
            db_manager.init_db()
        self.db_manager = db_manager

        self.anomaly_model = anomaly_model or get_anomaly_model()

        self.poll_interval = poll_interval
        self.max_backoff = max_backoff
        self.mempool_enabled = os.getenv("MEMPOOL_ENABLED", "1").lower() not in {
            "0", "false", "no"
        }
        self.evm_rpc_enabled = os.getenv("QIE_EVM_RPC_ENABLED", "1").lower() not in {
            "0", "false", "no"
        }
        self.bridge_id = bridge_id
        self.on_new_transaction = on_new_transaction

        self._last_evm_block_height: Optional[int] = None
        self._last_tm_block_height: Optional[int] = None
        self._last_explorer_sync: float = 0.0
        self._last_validator_sync: float = 0.0
        self._erc20_metadata_cache: Dict[str, Tuple[Optional[int], Optional[str]]] = {}
        self._erc20_cache_lock = threading.Lock()
        self._missing_receipt_retries: Dict[int, int] = {}
        self._max_receipt_retries = 3

        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self, daemon: bool = True) -> None:
        """Start the polling loop in a background thread."""
        if self._thread is not None and self._thread.is_alive():
            logger.warning("IngestionWorker already running")
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self.run, name="valiguard-ingestion", daemon=daemon
        )
        self._thread.start()
        logger.info("Ingestion worker started in background thread")

    def stop(self, timeout: Optional[float] = 5.0) -> None:
        """Signal the polling loop to stop and wait briefly for it to exit."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None
        logger.info("Ingestion worker stopped")

    def run(self) -> None:
        """Continuous polling loop. Runs until `stop()` is called."""
        backoff = self.poll_interval
        while not self._stop_event.is_set():
            try:
                new_txs = self.poll_once()
                if new_txs:
                    logger.info("Ingested %d new transaction(s)", len(new_txs))
                backoff = self.poll_interval
            except Exception as exc:  # noqa: BLE001
                logger.error("Ingestion poll failed: %s — backing off %.1fs", exc, backoff)
                backoff = min(backoff * 2.0, self.max_backoff)

            self._stop_event.wait(backoff)

    def _is_tendermint_endpoint(self) -> bool:
        """Recognize local nodes and HTTPS Tendermint gateways alike."""
        if "_fast_rpc_call" in self.__dict__:
            return True
        if hasattr(self.node_manager, "uses_tendermint_rpc"):
            return self.node_manager.uses_tendermint_rpc()
        rpc_url = getattr(self.node_manager, "rpc_url", "") or ""
        return ":26657" in rpc_url or "localhost" in rpc_url or "127.0.0.1" in rpc_url

    def _is_public_qie_gateway(self) -> bool:
        """Return True when connected to a public QIE gateway (*.qie.digital)."""
        if hasattr(self.node_manager, "is_public_qie_gateway"):
            return bool(self.node_manager.is_public_qie_gateway())
        return False

    def poll_once(self) -> List[Dict[str, Any]]:
        """
        Execute a single polling iteration across Tendermint RPC, Standard
        EVM JSON-RPC, and QIE Mainnet Explorer REST API v2.
        """
        new_normalized: List[Dict[str, Any]] = []
        use_tendermint = self._is_tendermint_endpoint()
        use_public_qie = self._is_public_qie_gateway()

        now = time.time()
        if (use_public_qie or use_tendermint) and hasattr(self.db_manager, "get_session"):
            if now - self._last_validator_sync >= 30.0:
                self._sync_live_qie_validators()
                self._last_validator_sync = now

        if use_public_qie:
            if now - self._last_explorer_sync >= 10.0:
                for raw in self._fetch_explorer_recent_txs():
                    normalized = self._handle_raw(raw)
                    if normalized is not None:
                        new_normalized.append(normalized)
                self._last_explorer_sync = now

        # 1) Tendermint Mempool (unconfirmed txs).
        if self.mempool_enabled and use_tendermint:
            for raw in self._fetch_mempool_txs():
                normalized = self._handle_raw(raw)
                if normalized is not None:
                    new_normalized.append(normalized)

        # 2) Tendermint Latest block (confirmed txs).
        if use_tendermint:
            for raw in self._fetch_latest_block_txs():
                normalized = self._handle_raw(raw)
                if normalized is not None:
                    new_normalized.append(normalized)

        # 3) Standard EVM JSON-RPC Mempool (pending txs).
        if self.mempool_enabled and self.evm_rpc_enabled:
            for raw in self._fetch_evm_mempool_txs():
                normalized = self._handle_raw(raw)
                if normalized is not None:
                    new_normalized.append(normalized)

        # 4) Standard EVM JSON-RPC Latest blocks (confirmed txs).
        if self.evm_rpc_enabled:
            for raw in self._fetch_evm_latest_block_txs():
                normalized = self._handle_raw(raw)
                if normalized is not None:
                    new_normalized.append(normalized)

        return new_normalized

    def _sync_live_qie_validators(self) -> None:
        """
        Upsert real QIE network validators (online & offline) from the live
        validator directory or local Tendermint RPC and clean up placeholder rows.
        """
        if not hasattr(self.db_manager, "get_session"):
            return
        try:
            live_validators: List[Dict[str, Any]] = []
            if self._is_public_qie_gateway() and hasattr(self.node_manager, "get_live_network_validators"):
                live_validators = self.node_manager.get_live_network_validators()
            elif self._is_tendermint_endpoint() and hasattr(self.node_manager, "get_validator_set"):
                rpc_url = getattr(self.node_manager, "rpc_url", "") or ""
                if "localhost" in rpc_url or "127.0.0.1" in rpc_url:
                    val_set = self.node_manager.get_validator_set()
                    if isinstance(val_set, dict) and val_set.get("success"):
                        for item in val_set.get("validators") or []:
                            addr = item.get("address") or item.get("operator_address")
                            if not addr:
                                continue
                            try:
                                power = float(item.get("voting_power", item.get("power", 0.0)))
                            except (TypeError, ValueError):
                                power = 0.0
                            live_validators.append({
                                "address": str(addr),
                                "name": str(item.get("moniker") or addr[:16]),
                                "stake_amount": power,
                                "uptime_percentage": None,
                                "is_active": power > 0,
                            })
            if not live_validators:
                return
            with self.db_manager.get_session() as session:
                session.query(Validator).filter(
                    (Validator.address.like("qie1validator%"))
                    | (Validator.address.like("qie1valoper%"))
                    | (Validator.name.like("QIE Validator #%"))
                ).delete(synchronize_session=False)

                for v_data in live_validators:
                    addr = v_data["address"]
                    existing = session.query(Validator).filter_by(address=addr).first()
                    if existing is None:
                        session.add(Validator(
                            address=addr,
                            name=v_data["name"],
                            stake_amount=float(v_data["stake_amount"]),
                            uptime_percentage=v_data.get("uptime_percentage"),
                            is_active=bool(v_data["is_active"]),
                        ))
                    else:
                        existing.name = v_data["name"]
                        existing.stake_amount = float(v_data["stake_amount"])
                        existing.uptime_percentage = v_data.get("uptime_percentage")
                        existing.is_active = bool(v_data["is_active"])
        except Exception as exc:
            logger.debug(f"Live validator sync skipped: {exc}")

    def _fetch_explorer_recent_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch recent confirmed & pending transactions from QIE Explorer API v2."""
        if not hasattr(self.node_manager, "get_explorer_recent_transactions"):
            return []
        try:
            txs = self.node_manager.get_explorer_recent_transactions(limit=30)
            return list(reversed(txs))
        except Exception as exc:
            logger.debug(f"Explorer recent txs fetch failed: {exc}")
            return []

    def process_raw_transaction(
        self, raw_tx: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Process one externally supplied transaction through the worker path."""
        return self._handle_raw({**raw_tx, "_source": raw_tx.get("_source", "mempool")})

    @staticmethod
    def _decode_abi_string(raw_hex: Any) -> Optional[str]:
        """Decode an ABI-encoded string or bytes32 symbol returned by eth_call."""
        if not isinstance(raw_hex, str) or not raw_hex.startswith(("0x", "0X")):
            return None
        payload = raw_hex[2:]
        if not payload:
            return None
        try:
            raw_bytes = bytes.fromhex(payload)
        except ValueError:
            return None

        if len(raw_bytes) >= 64:
            try:
                offset = int.from_bytes(raw_bytes[:32], "big")
                if offset + 32 <= len(raw_bytes):
                    length = int.from_bytes(raw_bytes[offset : offset + 32], "big")
                    str_bytes = raw_bytes[offset + 32 : offset + 32 + length]
                    decoded = str_bytes.decode("utf-8", errors="ignore").strip("\x00 ").strip()
                    if decoded:
                        return decoded[:50]
            except Exception:  # noqa: BLE001
                pass

        if len(raw_bytes) >= 32:
            decoded = raw_bytes[:32].decode("utf-8", errors="ignore").strip("\x00 ").strip()
            if decoded and all(32 <= ord(ch) < 127 for ch in decoded):
                return decoded[:50]
        return None

    def _resolve_erc20_metadata(self, token_address: str) -> Tuple[Optional[int], Optional[str]]:
        """Query and cache ERC-20 decimals() and symbol() via evm_rpc_call."""
        key = token_address.lower()
        with self._erc20_cache_lock:
            if key in self._erc20_metadata_cache:
                return self._erc20_metadata_cache[key]

        decimals: Optional[int] = None
        symbol: Optional[str] = None
        if hasattr(self.node_manager, "evm_rpc_call"):
            dec_raw = self.node_manager.evm_rpc_call(
                "eth_call", [{"to": token_address, "data": "0x313ce567"}, "latest"], timeout=2
            )
            if isinstance(dec_raw, str) and dec_raw.startswith(("0x", "0X")) and len(dec_raw) > 2:
                try:
                    parsed_dec = int(dec_raw, 16)
                    if 0 <= parsed_dec <= 255:
                        decimals = parsed_dec
                except ValueError:
                    decimals = None

            sym_raw = self.node_manager.evm_rpc_call(
                "eth_call", [{"to": token_address, "data": "0x95d89b41"}, "latest"], timeout=2
            )
            symbol = self._decode_abi_string(sym_raw)

        with self._erc20_cache_lock:
            self._erc20_metadata_cache[key] = (decimals, symbol)
        return decimals, symbol

    def _handle_raw(self, raw_tx: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """De-duplicate by tx_hash, normalize, score, and persist a single raw tx."""
        if "_source" not in raw_tx:
            raw_tx = dict(raw_tx)
            raw_tx["_source"] = (
                "block"
                if (raw_tx.get("height") is not None or raw_tx.get("blockNumber") is not None)
                else "mempool"
            )

        normalized = normalize_transaction(raw_tx, bridge_id=self.bridge_id)
        raw_erc20_amount = normalized.pop("_raw_erc20_amount", None)
        if (
            raw_erc20_amount is not None
            and normalized.get("asset_address")
            and hasattr(self.node_manager, "evm_rpc_call")
        ):
            decimals, symbol = self._resolve_erc20_metadata(normalized["asset_address"])
            if decimals is not None:
                normalized["value"] = round(raw_erc20_amount / (10 ** decimals), 6)
            if symbol and normalized.get("asset_symbol") in (None, "ERC20"):
                normalized["asset_symbol"] = symbol

        tx_hash = normalized.get("tx_hash") or ""
        if not tx_hash:
            return None
        with self.db_manager.get_session() as session:
            existing = session.query(Transaction).filter_by(tx_hash=tx_hash).first()
            if existing is not None:
                if existing.status == TransactionStatus.FAILED and normalized["status"] == "confirmed":
                    return None  # Inclusion-only feeds cannot undo an observed execution failure.
                enriches_asset = (
                    (normalized.get("asset_address") and not existing.asset_address)
                    or (normalized.get("asset_symbol") and not existing.asset_symbol)
                    or (existing.value is None and normalized.get("value") is not None)
                    or (
                        existing.asset_symbol == "ERC20"
                        and normalized.get("asset_symbol") not in (None, "ERC20")
                    )
                )
                if existing.status.value == normalized["status"] and not enriches_asset:
                    return None
                if existing.asset_address and not normalized.get("asset_address"):
                    for key in ("value", "asset_symbol", "asset_address", "sender", "receiver", "source_chain", "destination_chain"):
                        normalized[key] = getattr(existing, key)
                if normalized["status"] == "pending":
                    return None  # Never regress a settled transaction to pending.
        normalized["is_update"] = existing is not None

        try:
            persisted = self._persist_transaction(normalized)
        except IntegrityError:
            logger.debug("Concurrent duplicate transaction skipped: %s", tx_hash)
            return None
        if persisted is None:
            return None
        scored = persisted["score"]
        normalized["anomaly_score"] = scored["risk_score"]
        normalized["risk_score"] = scored["risk_score"]
        normalized["confidence"] = scored.get("confidence")
        normalized["severity"] = scored["severity"]
        normalized["reason"] = scored.get("reason")
        normalized["inference_latency_ms"] = scored.get("inference_latency_ms")
        normalized["is_flagged"] = is_alerting_severity(scored["severity"])
        normalized["raw_entry"] = normalized.get("sender") is None
        if persisted.get("transaction") is not None:
            normalized["transaction_id"] = persisted["transaction"].id
        normalized.update(persisted.get("alert_state", {}))

        if self.on_new_transaction is not None:
            try:
                self.on_new_transaction(normalized)
            except Exception as exc:  # noqa: BLE001
                logger.error("on_new_transaction callback raised: %s", exc)

        return normalized

    def _persist_transaction(
        self, normalized: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Persist Transaction + AnomalyDetection + (optional) Alert rows."""
        try:
            with self.db_manager.get_session() as session:
                status_str = normalized.get("status") or "pending"
                status_enum = (
                    TransactionStatus.CONFIRMED if status_str == "confirmed"
                    else TransactionStatus.FAILED if status_str == "failed"
                    else TransactionStatus.PENDING
                )

                # Associate ONLY with pre-registered Bridge records; never auto-create synthetic bridges.
                bridge_id = normalized.get("bridge_id")
                bridge_addr = normalized.get("bridge_address")
                if bridge_id is None and bridge_addr:
                    existing_bridge = session.query(Bridge).filter_by(address=bridge_addr).first()
                    if existing_bridge is not None:
                        bridge_id = existing_bridge.id

                result = score_and_persist_transaction(
                    session=session,
                    anomaly_model=self.anomaly_model,
                    tx_hash=normalized["tx_hash"],
                    source_chain=normalized.get("source_chain"),
                    destination_chain=normalized.get("destination_chain"),
                    value=normalized.get("value"),
                    sender=normalized.get("sender"),
                    receiver=normalized.get("receiver"),
                    timestamp=normalized.get("timestamp") or datetime.utcnow(),
                    status=status_enum,
                    bridge_id=bridge_id,
                    asset_symbol=normalized.get("asset_symbol"),
                    asset_address=normalized.get("asset_address"),
                )

                alert = session.query(Alert).filter_by(transaction_id=result["transaction"].id).first()
                result["alert_state"] = {
                    "alert_id": alert.id if alert else None,
                    "is_resolved": alert.is_resolved if alert else False,
                    "resolved_at": alert.resolved_at.isoformat() if alert and alert.resolved_at else None,
                    "alert_created_at": alert.created_at.isoformat() if alert else None,
                }
            return result
        except IntegrityError as exc:
            logger.warning("Transaction write failed: %s", normalized.get("tx_hash"))
            raise

    def _fast_rpc_call(self, method: str) -> Dict[str, Any]:
        """Make a one-shot Tendermint worker RPC call."""
        return self.node_manager.rpc_call(method, timeout=3)

    def _fetch_mempool_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch unconfirmed transactions from the Tendermint mempool via QIENodeManager."""
        try:
            result = self._fast_rpc_call("unconfirmed_txs")
        except Exception as exc:
            logger.warning("Mempool RPC unavailable: %s", exc)
            return []
        if not result:
            return []
        txs = result.get("txs") or []
        out: List[Dict[str, Any]] = []
        for entry in txs:
            out.append({"_source": "mempool", "_raw_entry": entry})
        return out

    def _fetch_latest_block_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch transactions from the latest Tendermint block via QIENodeManager."""
        try:
            block = self._fast_rpc_call("block")
        except Exception as exc:
            logger.warning("Block RPC unavailable: %s", exc)
            return []
        block = block.get("block", {}) or {}
        if not block:
            return []
        current_height = int((block.get("header") or {}).get("height") or 0)
        if current_height <= 0:
            return
        start_height = self._last_tm_block_height + 1 if self._last_tm_block_height is not None else current_height
        for height in range(start_height, min(current_height, start_height + 99) + 1):
            candidate = block
            if height != current_height:
                candidate = (self.node_manager.rpc_call("block", params={"height": str(height)}, timeout=3) or {}).get("block")
            if not candidate or int(candidate.get("header", {}).get("height") or 0) != height:
                return
            header = candidate.get("header") or {}
            for entry in (candidate.get("data") or {}).get("txs") or []:
                yield {"_source": "block", "_raw_entry": entry,
                       "height": height, "timestamp": header.get("time")}
            self._last_tm_block_height = height

    def _fetch_evm_mempool_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch pending transactions from the EVM mempool via QIENodeManager."""
        if not hasattr(self.node_manager, "get_evm_pending_transactions"):
            return []
        try:
            txs = self.node_manager.get_evm_pending_transactions(timeout=2)
        except Exception as exc:
            logger.debug("EVM mempool RPC unavailable: %s", exc)
            return []
        out: List[Dict[str, Any]] = []
        for tx in txs or []:
            if isinstance(tx, dict):
                out.append({**tx, "_source": "mempool", "status": "pending"})
        return out

    def _fetch_evm_latest_block_txs(self) -> Iterable[Dict[str, Any]]:
        """
        Fetch confirmed transactions from recent EVM blocks via QIENodeManager,
        scanning any blocks missed since the previous poll iteration.
        """
        if not hasattr(self.node_manager, "get_evm_latest_block"):
            return []
        try:
            latest_info = self.node_manager.get_evm_latest_block(
                full_transactions=True, timeout=2
            )
        except Exception as exc:
            logger.debug("EVM block RPC unavailable: %s", exc)
            return []
        if not isinstance(latest_info, dict) or not latest_info.get("found"):
            return []

        current_height = int(latest_info.get("height") or 0)
        start_height = (self._last_evm_block_height + 1
                        if self._last_evm_block_height is not None else current_height)
        # Bound each poll's work without dropping the rest of the backlog.
        for height in range(start_height, min(current_height, start_height + 99) + 1):
            try:
                block = latest_info if height == current_height else self.node_manager.get_evm_block_by_number(
                    height, full_transactions=True, timeout=3
                )
            except Exception:
                return
            if not isinstance(block, dict) or not block.get("found") or int(block.get("height") or 0) != height:
                return  # Retry the missing block on the next poll.
            block_txs = [tx for tx in (block.get("transactions") or []) if isinstance(tx, dict)]
            receipts: Dict[str, Any] = {}
            if block_txs and hasattr(self.node_manager, "get_evm_transaction_receipt"):
                hashes = [tx["hash"] for tx in block_txs if tx.get("hash")]
                if hashes:
                    with ThreadPoolExecutor(max_workers=min(8, len(hashes))) as pool:
                        fetched = list(
                            pool.map(
                                lambda tx_hash: (
                                    tx_hash,
                                    self.node_manager.get_evm_transaction_receipt(tx_hash, timeout=3),
                                ),
                                hashes,
                            )
                        )
                    receipts = dict(fetched)

                missing = any(
                    not isinstance(receipts.get(tx.get("hash")), dict)
                    or receipts[tx["hash"]].get("status") is None
                    for tx in block_txs
                )
                if missing:
                    attempts = self._missing_receipt_retries.get(height, 0) + 1
                    self._missing_receipt_retries[height] = attempts
                    if attempts < self._max_receipt_retries:
                        return  # Retry this block until its execution results are available.
                    logger.warning(
                        "EVM block %s still missing receipt(s) after %d attempts; proceeding with observed payloads",
                        height,
                        attempts,
                    )

            self._missing_receipt_retries.pop(height, None)
            for tx in block_txs:
                status = "confirmed"
                receipt = receipts.get(tx.get("hash"))
                if isinstance(receipt, dict) and receipt.get("status") in (0, "0x0", "0x00"):
                    status = "failed"
                yield {
                    **tx,
                    "_source": "block",
                    "status": status,
                    "height": height,
                    "timestamp": tx.get("timestamp") or block.get("timestamp"),
                }
            # The caller has persisted every yielded transaction before advancing.
            self._last_evm_block_height = height
