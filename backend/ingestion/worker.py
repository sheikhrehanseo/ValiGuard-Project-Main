from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial
import hashlib
from itertools import chain
import json
import logging
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Set, Tuple

from sqlalchemy.exc import IntegrityError

from qie_node_manager import (
    QIENodeManager,
    canonical_evm_hash,
    get_configured_bridge_contracts,
    is_pending_evm_transaction,
    token_log_index,
    token_movement_suffix,
)

# Phase 2 ML scoring.
from ml.anomaly_model import AnomalyModel, get_model as get_anomaly_model

# Canonical 4-tier severity scale & scoring
from core.scoring import rescore_unscored_transactions, score_and_persist_transaction
from core.severity import (
    is_alerting_severity,
    severity_from_score as _canonical_severity_from_score,
)

# Phase 1 DB layer
from database.db import DatabaseConfig, DatabaseManager
from database.models import (
    Bridge,
    BridgeStatus,
    SeverityLevel,
    Transaction,
    TransactionStatus,
    Validator,
)

logger = logging.getLogger(__name__)

TransactionFeed = Callable[[], Iterable[Dict[str, Any]]]


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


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
                return raw_int / 10**18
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


def _extract_cosmos_denom(raw_amt: Any) -> Optional[str]:
    """Extract raw denomination string from a Cosmos coin dict/list if present."""
    if isinstance(raw_amt, list):
        if not raw_amt:
            return None
        return _extract_cosmos_denom(raw_amt[0])
    if isinstance(raw_amt, dict):
        denom = str(raw_amt.get("denom") or "").strip()
        return denom or None
    return None


def _resolve_cosmos_asset(denom: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Map Cosmos coin denom onto (asset_symbol, asset_address) without mislabeling foreign coins as QIE."""
    if not denom:
        return None, None
    lower = denom.lower()
    if lower in {"aqie", "uqie", "qie"}:
        return "QIE", None
    return denom[:50], f"cosmos:{denom}"[:255]


def _iso_to_datetime(value: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 or hex epoch timestamp into naive UTC; return None on failure."""
    if not value:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(float(value), tz=timezone.utc).replace(tzinfo=None)
        except (ValueError, OSError):
            return None
    if isinstance(value, str) and value.startswith(("0x", "0X")):
        try:
            return datetime.fromtimestamp(int(value, 16), tz=timezone.utc).replace(tzinfo=None)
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


# --- Minimal Cosmos SDK protobuf wire decoder (no external .proto deps) ---

def _read_varint(buf: bytes, pos: int) -> Tuple[int, int]:
    result = 0
    shift = 0
    end = len(buf)
    while pos < end and shift < 70:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7
    raise ValueError("Invalid or truncated protobuf varint")


def _parse_protobuf_fields(buf: bytes) -> List[Tuple[int, int, Any]]:
    """Strictly parse a protobuf message into (field_number, wire_type, value) tuples."""
    fields: List[Tuple[int, int, Any]] = []
    pos = 0
    end = len(buf)
    while pos < end:
        tag, pos = _read_varint(buf, pos)
        field_num = tag >> 3
        wire_type = tag & 0x07
        if field_num <= 0:
            raise ValueError("Invalid protobuf field number")
        if wire_type == 0:
            val, pos = _read_varint(buf, pos)
            fields.append((field_num, wire_type, val))
        elif wire_type == 1:
            if pos + 8 > end:
                raise ValueError("Truncated 64-bit protobuf field")
            fields.append((field_num, wire_type, buf[pos : pos + 8]))
            pos += 8
        elif wire_type == 2:
            length, pos = _read_varint(buf, pos)
            if length < 0 or pos + length > end:
                raise ValueError("Truncated length-delimited protobuf field")
            fields.append((field_num, wire_type, buf[pos : pos + length]))
            pos += length
        elif wire_type == 5:
            if pos + 4 > end:
                raise ValueError("Truncated 32-bit protobuf field")
            fields.append((field_num, wire_type, buf[pos : pos + 4]))
            pos += 4
        else:
            raise ValueError(f"Unsupported protobuf wire type: {wire_type}")
    return fields


def _decode_proto_coin(coin_bytes: bytes) -> Optional[Dict[str, str]]:
    denom = ""
    amount = ""
    for fnum, wtype, val in _parse_protobuf_fields(coin_bytes):
        if wtype == 2 and fnum == 1:
            denom = val.decode("utf-8")
        elif wtype == 2 and fnum == 2:
            amount = val.decode("utf-8")
    if denom or amount:
        return {"denom": denom, "amount": amount}
    return None


def _decode_proto_cosmos_any(type_url: str, value_bytes: bytes) -> Optional[Dict[str, Any]]:
    """Decode supported Cosmos SDK / IBC protobuf Any messages into standard dict shape."""
    if type_url == "/ethermint.evm.v1.MsgEthereumTx":
        for field, wire, value in _parse_protobuf_fields(value_bytes):
            if field == 3 and wire == 2 and re.fullmatch(rb"0x[0-9a-fA-F]{64}", value):
                return {"@type": type_url, "hash": value.decode("ascii").lower()}
        return {"@type": type_url}

    if type_url.endswith("ibc.applications.transfer.v1.MsgTransfer"):
        msg: Dict[str, Any] = {"@type": type_url}
        for fnum, wtype, val in _parse_protobuf_fields(value_bytes):
            if wtype != 2:
                continue
            if fnum == 1:
                msg["source_port"] = val.decode("utf-8")
            elif fnum == 2:
                msg["source_channel"] = val.decode("utf-8")
            elif fnum == 3:
                coin = _decode_proto_coin(val)
                if coin:
                    msg["token"] = coin
            elif fnum == 4:
                msg["sender"] = val.decode("utf-8")
            elif fnum == 5:
                msg["receiver"] = val.decode("utf-8")
        return msg if any(k in msg for k in ("sender", "receiver", "token")) else None

    if type_url.endswith("ibc.core.channel.v1.MsgRecvPacket"):
        msg = {"@type": type_url}
        for fnum, wtype, val in _parse_protobuf_fields(value_bytes):
            if wtype != 2:
                continue
            if fnum == 1:
                packet: Dict[str, Any] = {}
                for pfnum, pwtype, pval in _parse_protobuf_fields(val):
                    if pwtype != 2:
                        continue
                    if pfnum == 2:
                        packet["source_port"] = pval.decode("utf-8")
                    elif pfnum == 3:
                        packet["source_channel"] = pval.decode("utf-8")
                    elif pfnum == 4:
                        packet["destination_port"] = pval.decode("utf-8")
                    elif pfnum == 5:
                        packet["destination_channel"] = pval.decode("utf-8")
                    elif pfnum == 6:
                        try:
                            packet["data"] = pval.decode("utf-8")
                        except UnicodeDecodeError:
                            packet["data"] = base64.b64encode(pval).decode("ascii")
                if packet:
                    msg["packet"] = packet
            elif fnum == 5:
                msg["signer"] = val.decode("utf-8")
        return msg if "packet" in msg else None

    if type_url.endswith("cosmos.bank.v1beta1.MsgSend"):
        msg = {"@type": type_url}
        coins: List[Dict[str, str]] = []
        for fnum, wtype, val in _parse_protobuf_fields(value_bytes):
            if wtype != 2:
                continue
            if fnum == 1:
                msg["from_address"] = val.decode("utf-8")
            elif fnum == 2:
                msg["to_address"] = val.decode("utf-8")
            elif fnum == 3:
                coin = _decode_proto_coin(val)
                if coin:
                    coins.append(coin)
        if coins:
            msg["amount"] = coins
        return msg if any(k in msg for k in ("from_address", "to_address", "amount")) else None

    return None


def _try_decode_cosmos_protobuf(raw_bytes: bytes) -> Optional[List[Dict[str, Any]]]:
    """Attempt strict decoding of a Cosmos SDK protobuf Tx into message dicts."""
    if not raw_bytes:
        return None
    try:
        tx_fields = _parse_protobuf_fields(raw_bytes)
        body_blobs = [val for fnum, wtype, val in tx_fields if fnum == 1 and wtype == 2]
        if not body_blobs:
            return None

        decoded_msgs: List[Dict[str, Any]] = []
        for body_bytes in body_blobs:
            body_fields = _parse_protobuf_fields(body_bytes)
            messages = (value for field, wire, value in body_fields if field == 1 and wire == 2)
            for index, any_bytes in enumerate(messages):
                type_url = ""
                val_bytes = b""
                for afnum, awtype, aval in _parse_protobuf_fields(any_bytes):
                    if afnum == 1 and awtype == 2:
                        type_url = aval.decode("utf-8")
                    elif afnum == 2 and awtype == 2:
                        val_bytes = aval
                if type_url.startswith("/") and val_bytes:
                    parsed_msg = _decode_proto_cosmos_any(type_url, val_bytes)
                    if parsed_msg is not None:
                        parsed_msg["_message_index"] = index
                        decoded_msgs.append(parsed_msg)
        return decoded_msgs or None
    except (ValueError, UnicodeDecodeError):
        return None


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


_ERC20_TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"


def _receipt_transfers(receipt: Dict[str, Any], parent: str) -> Iterable[Dict[str, Any]]:
    """Decode standard ERC-20 Transfer(address,address,uint256) events once per log."""
    seen = set()
    for log in receipt.get("logs") or []:
        if not isinstance(log, dict) or log.get("removed"):
            continue
        if log.get("transactionHash") and str(log["transactionHash"]).lower() != parent.lower():
            continue
        topics = log.get("topics")
        if not isinstance(topics, list) or len(topics) != 3 or str(topics[0]).lower() != _ERC20_TRANSFER_TOPIC:
            continue  # ERC-721 uses a fourth topic for the token ID.
        token = str(log.get("address")).lower()
        data = str(log.get("data")).lower()
        if not re.fullmatch(r"0x[0-9a-f]{40}", token) or not re.fullmatch(r"0x[0-9a-f]{64}", data):
            continue
        addresses = [str(topic).lower() for topic in topics[1:]]
        if not all(re.fullmatch(r"0x0{24}[0-9a-f]{40}", addr) for addr in addresses):
            continue
        index = token_log_index(log.get("logIndex"))
        if index is not None:
            if index in seen:
                continue
            seen.add(index)
        yield {
            "asset_address": token, "log_index": index, "raw_amount": int(data, 16),
            "sender": "0x" + addresses[0][-40:], "receiver": "0x" + addresses[1][-40:],
        }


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


def _extract_cosmos_message(msg: Dict[str, Any], payload: Dict[str, Any]) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """Extract normalized fields from one Cosmos SDK message; return (is_ibc, fields)."""
    msg_inner = msg.get("value") if isinstance(msg.get("value"), dict) else msg
    msg_type = str(msg.get("@type") or msg.get("type") or "").lower()
    packet = msg_inner.get("packet") if isinstance(msg_inner.get("packet"), dict) else {}
    packet_data = _try_decode_ibc_packet_data(packet.get("data")) if packet else {}

    # On receipt the envelope signer is the relayer. The packet identifies
    # the wallet whose activity and watchlist status we need to evaluate.
    origin = packet_data.get("sender") if msg_type.endswith("msgrecvpacket") else None
    sender = (
        origin
        or msg_inner.get("from_address")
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
    denom = _extract_cosmos_denom(raw_amt)
    asset_symbol, asset_address = _resolve_cosmos_asset(denom)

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

    if any(x is not None for x in (sender, receiver, value)):
        return is_ibc, {
            "sender": sender,
            "receiver": receiver,
            "value": value,
            "asset_symbol": asset_symbol,
            "asset_address": asset_address,
            "source_chain": source_chain,
            "destination_chain": destination_chain,
        }
    return is_ibc, None


def _decode_tm_movements(raw_entry: Any) -> List[Dict[str, Any]]:
    """Expand a JSON or protobuf entry into EVM/IBC movements, or one ordinary transaction."""
    payload: Optional[Dict[str, Any]] = None
    proto_msgs: Optional[List[Dict[str, Any]]] = None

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

        if payload is None:
            proto_msgs = _try_decode_cosmos_protobuf(raw_bytes)
            if proto_msgs:
                payload = {"msgs": proto_msgs}

    if not payload:
        return [{"hash": deterministic_raw_hash(raw_entry)}]

    tx_val = payload.get("value") if isinstance(payload.get("value"), dict) else None
    body_val = payload.get("body") if isinstance(payload.get("body"), dict) else None
    msgs = []
    if tx_val and isinstance(tx_val.get("msg"), list):
        msgs = tx_val["msg"]
    elif body_val and isinstance(body_val.get("messages"), list):
        msgs = body_val["messages"]
    elif isinstance(payload.get("msgs"), list):
        msgs = payload["msgs"]

    tx_hash = str(
        payload.get("hash")
        or payload.get("tx_hash")
        or payload.get("txHash")
        or deterministic_raw_hash(raw_entry)
    )

    if msgs:
        first_valid: Optional[Dict[str, Any]] = None
        movements = []
        first_ibc = True
        for index, msg in enumerate(msgs):
            if not isinstance(msg, dict):
                continue
            index = msg.get("_message_index", index)
            if msg.get("@type") == "/ethermint.evm.v1.MsgEthereumTx":
                movements.append({"hash": msg.get("hash"), "_evm_message_index": index})
                continue
            is_ibc, extracted = _extract_cosmos_message(msg, payload)
            if extracted is None:
                continue
            if is_ibc:
                key = tx_hash if first_ibc else f"{tx_hash}#msg{index}"
                movements.append({"hash": key, "_ibc": True, **extracted})
                first_ibc = False
            elif first_valid is None:
                first_valid = extracted
        if movements:
            return movements
        if first_valid is not None:
            return [{"hash": tx_hash, **first_valid}]

    sender = payload.get("sender") or payload.get("from") or payload.get("from_address")
    receiver = payload.get("receiver") or payload.get("to") or payload.get("to_address")
    raw_val = payload.get("value") if not isinstance(payload.get("value"), dict) else None
    if raw_val is None:
        raw_val = payload.get("amount")
    value = _coerce_float(raw_val)
    denom = _extract_cosmos_denom(raw_val) or (
        str(payload.get("denom")).strip() if payload.get("denom") else None
    )
    asset_symbol, asset_address = _resolve_cosmos_asset(denom)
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

    if any(x is not None for x in (sender, receiver, value)):
        return [{
            "hash": tx_hash,
            "sender": sender,
            "receiver": receiver,
            "value": value,
            "asset_symbol": asset_symbol,
            "asset_address": asset_address,
            "source_chain": source_chain,
            "destination_chain": destination_chain,
        }]

    return [{"hash": tx_hash}]


def _classify_evm_input_route(
    input_hex: str,
    value: Optional[float],
    receiver: Optional[str] = None,
    bridge_contracts: Optional[Set[str]] = None,
) -> str:
    """
    Classify an EVM transaction honestly without inventing bridge labels for
    ordinary native QIE transfers or standard ERC-20 approvals/transfers.
    """
    verified_bridges = (
        bridge_contracts
        if bridge_contracts is not None
        else get_configured_bridge_contracts()
    )
    if receiver and receiver.lower() in verified_bridges:
        return "QIE Bridge Contract"

    selector = (input_hex or "0x")[:10].lower()
    if selector == "0x095ea7b3":
        return "QIE ERC-20 Approval"
    if selector in ("0xa9059cbb", "0x23b872dd"):
        return "QIE ERC-20 Transfer"
    if selector in ("0x38ed1739", "0x7ff36ab5", "0x18cbafe5", "0xe8e33700"):
        return "QIEDEX Liquidity Pool"
    if selector and selector != "0x" and len(selector) >= 10:
        return "QIE Smart Contract"
    if (value or 0.0) > 0:
        return "QIE Native Transfer"
    return "QIE Smart Contract"


def normalize_transaction(
    raw_tx: Dict[str, Any],
    bridge_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Normalize a raw QIE Tendermint or EVM RPC transaction payload into the
    Transaction schema shape (with honest zero values for 0-QIE contract calls,
    preserved foreign denominations, and honest route labels).
    """
    tx = raw_tx if isinstance(raw_tx, dict) else {}
    if tx.get("_raw_entry") is not None:
        # Single-record consumers use the primary movement. Ingestion processes the full list.
        tx = {**tx, **_decode_tm_movements(tx["_raw_entry"])[0]}
    configured_bridges = get_configured_bridge_contracts()

    raw_erc20_amount: Optional[int] = None
    explicit_asset_address = tx.get("asset_address")
    explicit_asset_symbol = tx.get("asset_symbol")
    explicit_bridge_address = tx.get("bridge_address")
    original_to: Optional[str] = None

    tx_hash = canonical_evm_hash(str(
        tx.get("hash") or tx.get("tx_hash") or tx.get("txHash") or ""
    ))
    sender = tx.get("sender") or tx.get("from") or tx.get("from_address")
    receiver = tx.get("receiver") or tx.get("to") or tx.get("to_address")
    original_to = receiver
    raw_val = tx.get("value") if tx.get("value") is not None else tx.get("amount")
    value = _coerce_float(raw_val)
    if explicit_asset_symbol is None:
        raw_denom = _extract_cosmos_denom(raw_val) or (
            str(tx.get("denom")).strip() if tx.get("denom") else None
        )
        sym_from_denom, addr_from_denom = _resolve_cosmos_asset(raw_denom)
        if sym_from_denom is not None:
            explicit_asset_symbol = sym_from_denom
        if explicit_asset_address is None and addr_from_denom is not None:
            explicit_asset_address = addr_from_denom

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
            token_contract = str(receiver).lower()
            explicit_asset_address = explicit_asset_address or token_contract
            if token_contract in configured_bridges:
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
                value = None

    if (sender or receiver) and source_chain is None and is_evm_tx:
        if (
            chain_id_int is not None
            and chain_id_int in _EVM_CHAIN_NAMES
            and chain_id_int not in (1990, 1983)
        ):
            source_chain = _EVM_CHAIN_NAMES[chain_id_int]
        else:
            source_chain = _classify_evm_input_route(
                input_hex,
                value,
                receiver=original_to or receiver,
                bridge_contracts=configured_bridges,
            )
    if (sender or receiver) and destination_chain is None and is_evm_tx:
        destination_chain = "QIE"

    raw_ts = (
        tx.get("timestamp")
        or tx.get("time")
        or (tx.get("tx_result", {}) or {}).get("timestamp")
    )
    timestamp = _iso_to_datetime(raw_ts) or _utc_now_naive()

    if tx.get("status") in ("pending", "confirmed", "failed"):
        status = tx["status"]
    elif tx.get("_ibc") or "_evm_message_index" in tx:
        status = "pending"  # Inclusion alone cannot settle a decoded movement.
    elif tx.get("_source") == "block" or tx.get("height") is not None or tx.get("blockNumber") is not None:
        status = "confirmed"
    elif tx.get("_source") == "mempool":
        status = "pending"
    else:
        status = "pending"

    bridge_chain_name = tx.get("bridge_chain_name") or source_chain
    bridge_address = explicit_bridge_address
    if not bridge_address:
        for candidate in (original_to, receiver, sender):
            if candidate and str(candidate).lower() in configured_bridges:
                bridge_address = str(candidate).lower()
                break

    default_symbol = "QIE" if value is not None and sender else None
    now = _utc_now_naive()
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
        "created_at": now,
        "updated_at": now,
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

    Persists block-height checkpoints to disk so restarts resume from the last
    fully committed block without skipping downtime intervals, and reconciles
    delayed EVM execution receipts for pending transactions.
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
        checkpoint_path: Optional[str] = None,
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
        self._last_bridge_sync: float = 0.0
        self._last_recovery_sync: float = 0.0
        self._erc20_metadata_cache: Dict[str, Tuple[Optional[int], Optional[str]]] = {}
        self._erc20_cache_lock = threading.Lock()
        self._missing_receipt_retries: Dict[int, int] = {}
        self._max_receipt_retries = 3
        self.feed_health: Dict[str, str] = {
            "tendermint_mempool": "unknown",
            "evm_mempool": "unknown",
            "evm_receipts": "unknown",
        }

        self._checkpoint_lock = threading.Lock()
        self._checkpoint_key: Optional[str] = self._resolve_checkpoint_key()
        self._checkpoint_path: Optional[Path] = self._resolve_checkpoint_path(checkpoint_path)
        self._load_checkpoint()

        self._stop_event = threading.Event()
        self._lifecycle_lock = threading.Lock()
        self._transaction_lock = threading.RLock()
        self._thread: Optional[threading.Thread] = None
        self._mempool_threads: List[threading.Thread] = []

    def _resolve_checkpoint_key(self) -> Optional[str]:
        config = getattr(self.db_manager, "config", None)
        db_url = getattr(config, "db_url", None)
        return str(db_url) if db_url else None

    def _resolve_checkpoint_path(self, explicit_path: Optional[str]) -> Optional[Path]:
        if explicit_path:
            return Path(explicit_path)
        env_path = os.getenv("VALIGUARD_CHECKPOINT_PATH", "").strip()
        if not env_path or not self._checkpoint_key:
            return None
        lower_url = self._checkpoint_key.lower()
        # Keep ephemeral pytest/in-memory DBs isolated from local runtime checkpoints.
        if ":memory:" in lower_url or "pytest" in lower_url or "valiguard_test" in lower_url:
            return None
        candidate = Path(env_path)
        if not candidate.is_absolute():
            candidate = Path(__file__).resolve().parents[2] / candidate
        return candidate

    def _load_checkpoint(self) -> None:
        if self._checkpoint_path is None or not self._checkpoint_path.exists():
            return
        try:
            with self._checkpoint_lock:
                raw = json.loads(self._checkpoint_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return
            entry = raw.get(self._checkpoint_key or "default")
            if not isinstance(entry, dict) and ("evm_block_height" in raw or "tm_block_height" in raw):
                entry = raw
            if isinstance(entry, dict):
                if entry.get("evm_block_height") is not None:
                    self._last_evm_block_height = int(entry["evm_block_height"])
                if entry.get("tm_block_height") is not None:
                    self._last_tm_block_height = int(entry["tm_block_height"])
        except Exception as exc:  # noqa: BLE001
            logger.debug("Could not load ingestion checkpoint: %s", exc)

    def _save_checkpoint(self) -> None:
        if self._checkpoint_path is None:
            return
        try:
            with self._checkpoint_lock:
                self._checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
                store: Dict[str, Any] = {}
                if self._checkpoint_path.exists():
                    try:
                        loaded = json.loads(self._checkpoint_path.read_text(encoding="utf-8"))
                        if isinstance(loaded, dict):
                            store = loaded
                    except Exception:  # noqa: BLE001
                        store = {}
                key = self._checkpoint_key or "default"
                store[key] = {
                    "evm_block_height": self._last_evm_block_height,
                    "tm_block_height": self._last_tm_block_height,
                    "updated_at": _utc_now_naive().isoformat(),
                }
                tmp_path = self._checkpoint_path.with_suffix(".tmp")
                tmp_path.write_text(json.dumps(store, indent=2), encoding="utf-8")
                tmp_path.replace(self._checkpoint_path)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Could not persist ingestion checkpoint: %s", exc)

    def start(self, daemon: bool = True) -> None:
        """Start live ingestion only after any previous worker has exited."""
        with self._lifecycle_lock:
            if self._thread is not None and self._thread.is_alive():
                logger.warning("IngestionWorker already running")
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self.run, name="valiguard-ingestion", daemon=daemon
            )
            self._thread.start()
        logger.info("Ingestion worker started")

    def stop(self, timeout: Optional[float] = 5.0) -> None:
        """Signal all feeds. The chain thread waits for its readers on exit."""
        with self._lifecycle_lock:
            self._stop_event.set()
            thread = self._thread
        if thread is None or self._stopping():
            return
        thread.join(timeout=timeout)
        if thread.is_alive():
            logger.warning("Ingestion worker still stopping")
            return
        with self._lifecycle_lock:
            if self._thread is thread:
                self._thread = None
        logger.info("Ingestion worker stopped")

    def run(self) -> None:
        """Each enabled mempool polls independently of the other RPC and block backfill."""
        try:
            for name, fetch in self._mempool_feeds():
                reader = threading.Thread(
                    target=self._poll_loop,
                    args=(partial(self._ingest_feed, fetch),),
                    kwargs={"fixed_interval": True},
                    name=f"valiguard-{name}-mempool",
                )
                self._mempool_threads.append(reader)
                reader.start()
            self._poll_loop(self._poll_chain_once)
        finally:
            self._stop_event.set()
            for reader in self._mempool_threads:
                if reader.ident is not None:
                    reader.join()
            self._mempool_threads.clear()

    def _poll_loop(
        self, poll: Callable[[], List[Dict[str, Any]]], *, fixed_interval: bool = False
    ) -> None:
        backoff = self.poll_interval
        while not self._stop_event.is_set():
            started = time.monotonic()
            try:
                new_txs = poll()
                if new_txs:
                    logger.info("Ingested %d new transaction(s)", len(new_txs))
                delay = backoff = self.poll_interval
                if fixed_interval:
                    # Count RPC and scoring time toward the next pending sample.
                    delay = max(0.0, delay - (time.monotonic() - started))
            except Exception as exc:  # noqa: BLE001
                delay = backoff = min(backoff * 2.0, self.max_backoff)
                logger.error("%s failed: %s — backing off %.1fs", threading.current_thread().name, exc, delay)

            self._stop_event.wait(delay)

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

    def recover_unscored_transactions(self, limit: int = 100) -> int:
        """Score any persisted transactions with NULL anomaly_score once the model is ready."""
        if not hasattr(self.db_manager, "get_session"):
            return 0
        is_loaded_fn = getattr(self.anomaly_model, "is_loaded", None)
        if not callable(is_loaded_fn) or not is_loaded_fn():
            return 0

        recovered_events: List[Dict[str, Any]] = []
        try:
            with self.db_manager.get_session() as session:
                recovered = rescore_unscored_transactions(
                    session=session,
                    anomaly_model=self.anomaly_model,
                    limit=limit,
                )
                for item in recovered:
                    tx = item["transaction"]
                    scored = item["score"]
                    alert = item.get("alert")
                    recovered_events.append({
                        **tx.to_dict(),
                        "transaction_id": tx.id,
                        "is_update": True,
                    "status_history": item["status_history"],
                        "risk_score": scored.get("risk_score"),
                        "severity": scored.get("severity"),
                        "reason": scored.get("reason"),
                        "initial_reason": scored.get("initial_reason"),
                        "confidence": scored.get("confidence"),
                        "inference_latency_ms": scored.get("inference_latency_ms"),
                        "model_unavailable": False,
                        "alert_id": alert.id if alert else None,
                        "is_resolved": alert.is_resolved if alert else False,
                        "resolved_at": alert.resolved_at.isoformat() if alert and alert.resolved_at else None,
                        "alert_created_at": alert.created_at.isoformat() if alert else None,
                    })
        except Exception as exc:  # noqa: BLE001
            logger.debug("Unscored transaction recovery skipped: %s", exc)
            return 0

        if self.on_new_transaction is not None:
            for event in recovered_events:
                try:
                    self.on_new_transaction(event)
                except Exception as exc:  # noqa: BLE001
                    logger.error("on_new_transaction callback raised during recovery: %s", exc)
        return len(recovered_events)

    def _reconcile_via_tendermint_tx_search(
        self, tx_hash: str
    ) -> Tuple[Optional[str], Optional[int]]:
        """Look up settled Ethermint tx status via Tendermint tx_search when EVM RPC is unavailable."""
        if not self._is_tendermint_endpoint() or not hasattr(self.node_manager, "rpc_call"):
            return None, None
        try:
            reply = self.node_manager.rpc_call(
                "tx_search",
                params={
                    "query": f"\"ethereum_tx.ethereumTxHash='{tx_hash}'\"",
                    "per_page": "1",
                },
                timeout=3,
            )
        except Exception:  # noqa: BLE001
            return None, None
        if not isinstance(reply, dict):
            return None, None
        txs = reply.get("txs") or []
        if not isinstance(txs, list) or not txs:
            return None, None
        entry = txs[0] if isinstance(txs[0], dict) else None
        if entry is None:
            return None, None
        tx_result = entry.get("tx_result") if isinstance(entry.get("tx_result"), dict) else {}
        final_status = self._tm_execution_status(
            {"hash": tx_hash, "_evm_message_index": 0},
            tx_result,
            single=True,
        )
        if final_status not in ("confirmed", "failed"):
            return None, None
        raw_height = entry.get("height")
        height = None
        if isinstance(raw_height, int):
            height = raw_height
        elif isinstance(raw_height, str) and raw_height.isdecimal():
            height = int(raw_height)
        return final_status, height

    def reconcile_pending_evm_receipts(self, limit: int = 25) -> List[Dict[str, Any]]:
        """
        Re-check persisted PENDING EVM transactions via eth_getTransactionReceipt
        (with Tendermint tx_search fallback) so transactions settle cleanly to
        `confirmed` or `failed`.
        """
        has_evm_receipts = (
            self.evm_rpc_enabled
            and hasattr(self.node_manager, "get_evm_transaction_receipt")
        )
        has_tm_search = (
            self._is_tendermint_endpoint()
            and hasattr(self.node_manager, "rpc_call")
        )
        if (
            not hasattr(self.db_manager, "get_session")
            or (not has_evm_receipts and not has_tm_search)
        ):
            return []

        pending_snapshots: List[Dict[str, Any]] = []
        try:
            with self.db_manager.get_session() as session:
                rows = (
                    session.query(Transaction)
                    .filter(
                        Transaction.status == TransactionStatus.PENDING,
                        Transaction.tx_hash.like("0x%"),
                    )
                    .order_by(Transaction.timestamp.desc(), Transaction.id.desc())
                    .limit(limit)
                    .all()
                )
                for row in rows:
                    if "#" in (row.tx_hash or ""):
                        continue
                    pending_snapshots.append({
                        "hash": row.tx_hash,
                        "sender": row.sender,
                        "receiver": row.receiver,
                        "value": row.value,
                        "source_chain": row.source_chain,
                        "destination_chain": row.destination_chain,
                        "asset_symbol": row.asset_symbol,
                        "asset_address": row.asset_address,
                        "timestamp": row.timestamp.isoformat() if row.timestamp else None,
                    })
        except Exception as exc:  # noqa: BLE001
            logger.debug("Pending EVM receipt query skipped: %s", exc)
            return []

        reconciled: List[Dict[str, Any]] = []
        for snap in pending_snapshots:
            if self._stopping():
                break
            final_status: Optional[str] = None
            height: Optional[int] = None
            receipt = None

            if has_evm_receipts:
                try:
                    receipt = self.node_manager.get_evm_transaction_receipt(
                        snap["hash"], timeout=2
                    )
                except Exception:  # noqa: BLE001
                    receipt = None
                if isinstance(receipt, dict):
                    receipt_status = receipt.get("status")
                    if receipt_status in (0, "0x0", "0x00", False):
                        final_status = "failed"
                    elif receipt_status in (1, "0x1", "0x01", True):
                        final_status = "confirmed"

                    raw_block = receipt.get("blockNumber")
                    if isinstance(raw_block, str) and raw_block.startswith(("0x", "0X")):
                        try:
                            height = int(raw_block, 16)
                        except ValueError:
                            height = None
                    elif isinstance(raw_block, int):
                        height = raw_block

            if final_status is None and has_tm_search:
                final_status, height = self._reconcile_via_tendermint_tx_search(
                    snap["hash"]
                )

            if final_status not in ("confirmed", "failed"):
                continue

            settled = {
                **snap,
                "_source": "block",
                "status": final_status,
                "height": height if height is not None else 1,
            }
            # Settle the pending parent last so a restart can retry its remaining logs.
            movements = iter(self._evm_movements(settled, receipt))
            parent = next(movements)
            for movement in chain(movements, (parent,)):
                updated = self._handle_raw(movement)
                if updated is not None:
                    reconciled.append(updated)
        return reconciled

    def poll_once(self) -> List[Dict[str, Any]]:
        """Synchronously sample all enabled feeds once for manual callers."""
        events = []
        for _, fetch in self._mempool_feeds():
            events.extend(self._ingest_feed(fetch))
        events.extend(self._poll_chain_once())
        return events

    def _mempool_feeds(self) -> Iterable[Tuple[str, TransactionFeed]]:
        if not self.mempool_enabled:
            return
        if self._is_tendermint_endpoint():
            yield "tendermint", self._fetch_mempool_txs
        if self.evm_rpc_enabled:
            yield "evm", self._fetch_evm_mempool_txs

    def _stopping(self) -> bool:
        return self._stop_event.is_set() and (
            threading.current_thread() is self._thread
            or threading.current_thread() in self._mempool_threads
        )

    def _ingest_feed(self, fetch: TransactionFeed) -> List[Dict[str, Any]]:
        events = []
        if self._stopping():
            return events
        for raw in fetch():
            if self._stopping():
                break  # Leave the partially consumed block's checkpoint unchanged.
            event = self._handle_raw(raw)
            if event is not None:
                events.append(event)
        return events

    def _poll_chain_once(self) -> List[Dict[str, Any]]:
        events = []
        use_tendermint = self._is_tendermint_endpoint()
        use_public_qie = self._is_public_qie_gateway()
        now = time.time()
        if hasattr(self.db_manager, "get_session") and now - self._last_recovery_sync >= 30.0:
            with self._transaction_lock:
                self.recover_unscored_transactions(limit=50)
            self._last_recovery_sync = now

        if (use_public_qie or use_tendermint) and hasattr(self.db_manager, "get_session"):
            if now - self._last_validator_sync >= 30.0:
                self._sync_live_qie_validators()
                self._last_validator_sync = now
            if not self._stopping() and now - self._last_bridge_sync >= 30.0:
                self._sync_live_qie_bridges()
                self._last_bridge_sync = now

        if use_public_qie and now - self._last_explorer_sync >= 10.0:
            events.extend(self._ingest_feed(self._fetch_explorer_recent_txs))
            self._last_explorer_sync = now

        if use_tendermint:
            events.extend(self._ingest_feed(self._fetch_latest_block_txs))
        if self.evm_rpc_enabled:
            events.extend(self._ingest_feed(self._fetch_evm_latest_block_txs))
        if (self.evm_rpc_enabled or use_tendermint) and not self._stopping():
            events.extend(self.reconcile_pending_evm_receipts(limit=25))
        return events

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

    def _sync_live_qie_bridges(self) -> None:
        """
        Upsert real live QIE bridges (Cosmos IBC channels and verified EVM bridge
        contracts with live RPC health checks) and retire/clean stale rows.
        """
        if (
            not hasattr(self.db_manager, "get_session")
            or not hasattr(self.node_manager, "get_live_network_bridges")
        ):
            return
        try:
            configured = get_configured_bridge_contracts()
            known_evm: Set[str] = set(configured)
            with self.db_manager.get_session() as session:
                for row in session.query(Bridge).all():
                    addr = (row.address or "").strip().lower()
                    if addr.startswith("0x") and (
                        addr in configured or "bridge" in (row.chain_name or "").lower()
                    ):
                        known_evm.add(addr)

            result = self.node_manager.get_live_network_bridges(known_addresses=known_evm)
            if not isinstance(result, dict):
                return
            live_bridges = result.get("bridges") or []
            ibc_checked = bool(result.get("ibc_checked"))
            evm_checked = bool(result.get("evm_checked"))
            explorer_checked = bool(result.get("explorer_checked"))
            if not live_bridges and not ibc_checked and not evm_checked and not explorer_checked:
                return

            status_map = {
                "active": BridgeStatus.ACTIVE,
                "paused": BridgeStatus.PAUSED,
                "inactive": BridgeStatus.INACTIVE,
            }
            now_naive = _utc_now_naive()
            synced_addrs: Set[str] = set()

            with self.db_manager.get_session() as session:
                for b_data in live_bridges:
                    addr = str(b_data.get("address") or "").strip().lower()
                    if not addr:
                        continue
                    synced_addrs.add(addr)
                    chain_name = str(b_data.get("chain_name") or "QIE Bridge").strip()
                    b_status = status_map.get(
                        str(b_data.get("status") or "").lower(), BridgeStatus.INACTIVE
                    )

                    existing = session.query(Bridge).filter_by(address=addr).first()
                    if existing is None:
                        session.add(Bridge(
                            address=addr,
                            chain_name=chain_name,
                            status=b_status,
                            last_verified_at=now_naive,
                        ))
                    else:
                        existing.status = b_status
                        existing.last_verified_at = now_naive
                        if chain_name and (
                            not chain_name.startswith("QIE Bridge (")
                            or not existing.chain_name
                        ):
                            existing.chain_name = chain_name

                for existing in session.query(Bridge).all():
                    ex_addr = (existing.address or "").strip().lower()
                    if ex_addr in synced_addrs:
                        continue
                    has_txs = (
                        session.query(Transaction.id).filter_by(bridge_id=existing.id).first()
                        is not None
                    )
                    if ex_addr == "bridge:qie:native-transfer" and not has_txs:
                        session.delete(existing)
                    elif ex_addr.startswith("ibc:") and ibc_checked:
                        existing.status = BridgeStatus.INACTIVE
                        existing.last_verified_at = now_naive
                    elif ex_addr.startswith("0x") and evm_checked and explorer_checked and ex_addr not in configured:
                        if not has_txs and "bridge" not in (existing.chain_name or "").lower():
                            session.delete(existing)
                        else:
                            existing.status = BridgeStatus.INACTIVE
                            existing.last_verified_at = now_naive
        except Exception as exc:  # noqa: BLE001
            logger.debug(f"Live bridge sync skipped: {exc}")

    def _fetch_explorer_recent_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch recent confirmed & pending transactions from QIE Explorer API v2."""
        if not hasattr(self.node_manager, "get_explorer_recent_transactions"):
            return []
        try:
            txs = self.node_manager.get_explorer_recent_transactions(limit=None)
            return list(reversed(txs))
        except Exception as exc:
            logger.debug(f"Explorer recent txs fetch failed: {exc}")
            return []

    def process_raw_transaction(
        self, raw_tx: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Persist every movement; keep the single-event return contract for callers."""
        raw = {**raw_tx, "_source": raw_tx.get("_source", "mempool")}
        entry = raw.pop("_raw_entry", None)
        if entry is None:
            return self._handle_raw(raw)
        first_event = None
        for movement in _decode_tm_movements(entry):
            event = self._handle_raw({**raw, **movement})
            if first_event is None:
                first_event = event
        return first_event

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

        # Only cache once metadata is resolved so transient RPC failures can retry later.
        if decimals is not None:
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

        if "_evm_message_index" in raw_tx:
            canonical_hash = raw_tx.get("hash")
            if not canonical_hash:
                return None  # Wait for the indexed execution event to supply its EVM identity.
            if self.evm_rpc_enabled and hasattr(self.node_manager, "get_evm_transaction"):
                response = self.node_manager.get_evm_transaction(canonical_hash, timeout=2)
                details = (response or {}).get("data") or {}
                if str(details.get("hash", "")).lower() == canonical_hash.lower():
                    raw_tx = {**details, **raw_tx}
        normalized = normalize_transaction(raw_tx, bridge_id=self.bridge_id)
        decimals = raw_tx.get("token_decimals")
        if normalized["asset_address"] and isinstance(decimals, int) and 0 <= decimals <= 255:
            # The Explorer already supplied the units used by this token's receipt logs.
            key = normalized["asset_address"].lower()
            with self._erc20_cache_lock:
                self._erc20_metadata_cache[key] = (decimals, normalized["asset_symbol"])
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

        # Finish RPC lookups first. Serialize the status check, commit and callback
        # so a pending observation cannot overwrite or follow a settled event.
        with self._transaction_lock:
            return self._persist_and_publish(normalized, raw_tx)

    def _persist_and_publish(
        self, normalized: Dict[str, Any], raw_tx: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        tx_hash = normalized.get("tx_hash") or ""
        if not tx_hash:
            return None
        try:
            persisted = self._persist_transaction(normalized, raw_tx)
        except IntegrityError:
            logger.debug("Concurrent duplicate transaction skipped: %s", tx_hash)
            return None
        if persisted is None:
            return None
        moved = persisted.get("moved_token")
        if moved and hasattr(self.anomaly_model, "rename_history_entry"):
            self.anomaly_model.rename_history_entry(*moved)
        scored = persisted["score"]
        model_unavailable = bool(
            scored.get("model_unavailable") or scored.get("risk_score") is None
        )
        normalized["anomaly_score"] = scored["risk_score"]
        normalized["status_history"] = persisted["status_history"]
        normalized["risk_score"] = scored["risk_score"]
        normalized["confidence"] = scored.get("confidence")
        normalized["severity"] = scored["severity"] if not model_unavailable else None
        normalized["reason"] = scored.get("reason")
        normalized["initial_reason"] = scored.get("initial_reason")
        normalized["inference_latency_ms"] = scored.get("inference_latency_ms")
        normalized["model_unavailable"] = model_unavailable
        normalized["is_flagged"] = (
            False if model_unavailable else is_alerting_severity(scored["severity"])
        )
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

    @staticmethod
    def _match_movement(
        session, tx: Dict[str, Any], raw: Dict[str, Any]
    ) -> Tuple[Optional[Transaction], Optional[Tuple[str, str, str]]]:
        """Resolve a shared EVM hash before applying ordinary status/asset updates."""
        parent, _, suffix = tx["tx_hash"].partition("#")
        rows = session.query(Transaction)
        token = bool(tx["asset_address"]) and not tx["asset_address"].startswith("cosmos:")
        native = not tx["asset_address"] and tx["asset_symbol"] == "QIE" and (tx["value"] or 0) > 0
        if not (token or native) or (suffix and not token):
            return rows.filter_by(tx_hash=tx["tx_hash"]).first(), None

        def matches_unindexed_first(row):
            # A token stored before a log index was available (including during
            # model outages) retains its ordinal key on subsequent snapshots.
            return (
                row is not None and raw.get("token_ordinal", 0) == 0
                and row.asset_address == tx["asset_address"] and row.value == tx["value"]
                and row.sender == tx["sender"] and row.receiver == tx["receiver"]
            )

        existing = rows.filter_by(tx_hash=parent).first()
        if token and existing and not existing.asset_address and (existing.value or 0) > 0:
            # Native RPC arrived first. Never enrich a positive QIE transfer into a token.
            suffix = suffix or token_movement_suffix(raw.get("log_index"))
            tx["tx_hash"] = f"{parent}#{suffix}"
            movement = rows.filter_by(tx_hash=tx["tx_hash"]).first()
            if movement is None and suffix.startswith("log") and raw.get("token_ordinal", 0) == 0:
                fallback = rows.filter_by(tx_hash=f"{parent}#tt0").first()
                if matches_unindexed_first(fallback):
                    tx["tx_hash"] = fallback.tx_hash
                    return fallback, None
            return movement, None

        if existing and existing.asset_address and not existing.asset_address.startswith("cosmos:"):
            # Explorer initially saw only the first token, so it owns the bare
            # hash. Its detection records the log index even across restarts.
            detection = existing.anomalies[0] if existing.anomalies else None
            features = (detection.features_used or {}) if detection else {}
            original = token_movement_suffix(features.get("token_log_index"))
            if token and (suffix == original or (original == "tt0" and matches_unindexed_first(existing))):
                # A repeat Explorer snapshot already knows about the native leg.
                tx["tx_hash"] = parent
                return existing, None
            if token and not suffix and original.startswith("log") and raw.get("log_index") is not None:
                # A later page can start with a different log from the same parent.
                incoming = token_movement_suffix(raw["log_index"])
                if incoming != original:
                    suffix = incoming
                    tx["tx_hash"] = f"{parent}#{suffix}"
            if native:
                # Keep the same row ID and all foreign keys. Flush before inserting
                # the parent so both writes commit (or roll back) together.
                existing.tx_hash = f"{parent}#{original}"
                session.flush()
                return None, (existing.asset_address, parent, existing.tx_hash)
        if suffix:
            existing = rows.filter_by(tx_hash=tx["tx_hash"]).first()
        return existing, None

    @staticmethod
    def _needs_update(existing: Transaction, tx: Dict[str, Any], raw_tx: Dict[str, Any]) -> bool:
        if existing.status == TransactionStatus.FAILED and tx["status"] == "confirmed":
            return False  # Inclusion alone cannot undo an observed failure.
        if tx["status"] == "pending" and existing.status != TransactionStatus.PENDING:
            return False
        enriches_asset = (
            (tx["asset_address"] and not existing.asset_address)
            or (tx["asset_symbol"] and not existing.asset_symbol)
            or (existing.value is None and tx["value"] is not None)
            or (existing.asset_symbol == "ERC20" and tx["asset_symbol"] not in (None, "ERC20"))
        )
        if existing.status.value == tx["status"] and not enriches_asset:
            return False
        if (existing.asset_address and not tx["asset_address"]) or (
            "_evm_message_index" in raw_tx and tx["sender"] is None
        ):
            for key in ("value", "asset_symbol", "asset_address", "sender", "receiver", "source_chain", "destination_chain"):
                tx[key] = getattr(existing, key)
        return True

    def _persist_transaction(
        self, normalized: Dict[str, Any], raw_tx: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Persist Transaction + AnomalyDetection + (optional) Alert rows."""
        try:
            with self.db_manager.get_session() as session:
                log_index = raw_tx.get("log_index")
                existing, moved_token = self._match_movement(session, normalized, raw_tx)
                if existing is not None and not self._needs_update(existing, normalized, raw_tx):
                    return None
                normalized["is_update"] = existing is not None
                status_str = normalized.get("status") or "pending"
                status_enum = (
                    TransactionStatus.CONFIRMED if status_str == "confirmed"
                    else TransactionStatus.FAILED if status_str == "failed"
                    else TransactionStatus.PENDING
                )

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
                    timestamp=normalized.get("timestamp") or _utc_now_naive(),
                    status=status_enum,
                    bridge_id=bridge_id,
                    asset_symbol=normalized.get("asset_symbol"),
                    asset_address=normalized.get("asset_address"),
                )
                result["moved_token"] = moved_token
                detection = result["detection"]
                if detection and normalized["asset_address"] and log_index is not None:
                    detection.features_used = {**detection.features_used, "token_log_index": log_index}

                alert = result["automatic_alert"]
                result["alert_state"] = {
                    "alert_id": alert.id if alert else None,
                    "is_resolved": alert.is_resolved if alert else False,
                    "resolved_at": alert.resolved_at.isoformat() if alert and alert.resolved_at else None,
                    "alert_created_at": alert.created_at.isoformat() if alert else None,
                }
            return result
        except IntegrityError:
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
            self.feed_health["tendermint_mempool"] = "unavailable"
            return []
        if not result:
            self.feed_health["tendermint_mempool"] = "unavailable"
            return []
        txs = result.get("txs") or []
        self.feed_health["tendermint_mempool"] = "available" if txs else "empty"
        return [
            {**movement, "_source": "mempool", "status": "pending"}
            for entry in txs for movement in _decode_tm_movements(entry)
        ]

    @staticmethod
    def _tm_execution_status(movement: Dict[str, Any], result: Dict[str, Any], single: bool) -> str:
        """Use the ABCI outcome for IBC and the matching execution event for Ethermint."""
        code = result.get("code")
        if not str(code).isdecimal():
            return "pending"
        if "_evm_message_index" not in movement:
            return "failed" if int(code) else "confirmed"

        status = "failed" if int(code) else "pending"
        for event in result.get("events") or []:
            if event.get("type") != "ethereum_tx":
                continue
            attrs = {a["key"]: a.get("value") for a in event.get("attributes", []) if "key" in a}
            event_hash = str(attrs.get("ethereumTxHash", "")).lower()
            if not re.fullmatch(r"0x[0-9a-f]{64}", event_hash):
                continue
            if movement["hash"]:
                if movement["hash"].lower() != event_hash:
                    continue
            elif not single and str(attrs.get("msg_index")) != str(movement["_evm_message_index"]):
                continue
            movement["hash"] = event_hash
            if int(code) or attrs.get("ethereumTxFailed") not in (None, "", "false", "0"):
                return "failed"
            if "txGasUsed" in attrs:
                status = "confirmed"
        return status

    def _fetch_latest_block_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch transactions from the latest Tendermint block(s), checkpointing each block."""
        try:
            block = self._fast_rpc_call("block")
        except Exception as exc:
            logger.warning("Block RPC unavailable: %s", exc)
            return
        block = block.get("block", {}) or {}
        if not block:
            return
        current_height = int((block.get("header") or {}).get("height") or 0)
        if current_height <= 0:
            return
        start_height = (
            self._last_tm_block_height + 1
            if self._last_tm_block_height is not None
            else current_height
        )
        end_height = min(current_height, start_height + 99)
        prefetched_blocks: Dict[int, Optional[Dict[str, Any]]] = {}
        if end_height - start_height >= 2 and hasattr(self.node_manager, "rpc_call"):
            heights_to_fetch = [
                h for h in range(start_height, end_height + 1) if h != current_height
            ]
            if heights_to_fetch:
                def _fetch_tm_block(target_height: int) -> Tuple[int, Optional[Dict[str, Any]]]:
                    try:
                        reply = (
                            self.node_manager.rpc_call(
                                "block", params={"height": str(target_height)}, timeout=3
                            )
                            or {}
                        )
                        return target_height, reply.get("block")
                    except Exception:  # noqa: BLE001
                        return target_height, None

                with ThreadPoolExecutor(max_workers=min(8, len(heights_to_fetch))) as pool:
                    prefetched_blocks = dict(pool.map(_fetch_tm_block, heights_to_fetch))

        for height in range(start_height, end_height + 1):
            if self._stopping():
                return
            candidate = block
            if height != current_height:
                if height in prefetched_blocks:
                    candidate = prefetched_blocks[height]
                else:
                    candidate = (
                        self.node_manager.rpc_call("block", params={"height": str(height)}, timeout=3)
                        or {}
                    ).get("block")
            if not candidate or int(candidate.get("header", {}).get("height") or 0) != height:
                return
            header = candidate.get("header") or {}
            entries = [_decode_tm_movements(entry) for entry in (candidate.get("data") or {}).get("txs") or []]
            needs_results = any(m.get("_ibc") or "_evm_message_index" in m for group in entries for m in group)
            results = []
            if needs_results:
                if self._last_tm_block_height is None:
                    # A restart must retry this first block even if the head has advanced.
                    self._last_tm_block_height = height - 1
                    self._save_checkpoint()
                reply = self.node_manager.rpc_call("block_results", params={"height": str(height)}, timeout=3) or {}
                outcomes = reply.get("txs_results")
                if str(reply.get("height")) == str(height) and isinstance(outcomes, list) and len(outcomes) == len(entries):
                    results = outcomes
            retry = False
            for index, movements in enumerate(entries):
                for movement in movements:
                    if movement.get("_ibc") or "_evm_message_index" in movement:
                        result = (results[index] if results else None) or {}
                        status = self._tm_execution_status(movement, result, len(movements) == 1)
                        movement["status"] = status
                        if not movement["hash"] or (status == "pending" and (movement.get("_ibc") or not results)):
                            retry = True
                    yield {**movement, "_source": "block", "height": height, "timestamp": header.get("time")}
            if retry:
                return
            self._last_tm_block_height = height
            self._save_checkpoint()

    def _fetch_evm_mempool_txs(self) -> Iterable[Dict[str, Any]]:
        """Fetch pending transactions from the EVM mempool, tracking availability honestly."""
        try:
            if hasattr(self.node_manager, "get_evm_pending_transactions_status"):
                status = self.node_manager.get_evm_pending_transactions_status(timeout=2)
                if not status.get("available"):
                    self.feed_health["evm_mempool"] = "unavailable"
                    return []
                txs = status.get("transactions")
            elif hasattr(self.node_manager, "get_evm_pending_transactions"):
                txs = self.node_manager.get_evm_pending_transactions(timeout=2)
            else:
                return []
        except Exception as exc:
            logger.debug("EVM mempool RPC unavailable: %s", exc)
            self.feed_health["evm_mempool"] = "unavailable"
            return []

        # Apply the same inclusion check to custom and legacy node clients.
        out = [
            {**tx, "_source": "mempool", "status": "pending"}
            for tx in txs or [] if is_pending_evm_transaction(tx)
        ]
        if out:
            self.feed_health["evm_mempool"] = "available"
        else:
            self.feed_health["evm_mempool"] = "empty" if txs == [] else "unavailable"
        return out

    def _evm_movements(
        self, tx: Dict[str, Any], receipt: Optional[Dict[str, Any]]
    ) -> Iterable[Dict[str, Any]]:
        """Expand successful executions using the same movement keys as Explorer."""
        if (
            tx["status"] != "confirmed" or not tx.get("hash")
            or not isinstance(receipt, dict) or receipt.get("status") not in (1, "0x1", "0x01")
        ):
            yield tx
            return

        parent = canonical_evm_hash(tx["hash"])
        native = not tx.get("asset_address") and (_coerce_float(tx.get("value")) or 0) > 0
        bridges = get_configured_bridge_contracts()
        found = False
        for ordinal, transfer in enumerate(_receipt_transfers(receipt, parent)):
            if native and ordinal == 0:
                yield tx
            found = True
            token = transfer["asset_address"]
            decimals, symbol = self._resolve_erc20_metadata(token)
            amount = transfer.pop("raw_amount")
            suffix = token_movement_suffix(transfer["log_index"], ordinal)
            bridge = next((addr for addr in (token, transfer["sender"], transfer["receiver"])
                           if addr in bridges), None)
            symbol = symbol or "ERC20"
            route = f"{symbol} Bridge" if bridge else f"{symbol} Token Transfer"
            yield {
                **transfer,
                "hash": f"{parent}#{suffix}" if native or ordinal else parent,
                "parent_tx_hash": parent, "token_ordinal": ordinal,
                "value": round(amount / (10 ** decimals), 6) if decimals is not None else None,
                "asset_symbol": symbol, "bridge_address": bridge,
                "source_chain": route[:50], "destination_chain": "QIE",
                "height": tx["height"], "timestamp": tx.get("timestamp"),
                "_source": "block", "status": "confirmed",
            }
        if not found:
            yield tx

    def _fetch_evm_latest_block_txs(self) -> Iterable[Dict[str, Any]]:
        """
        Fetch transactions from recent EVM blocks via QIENodeManager, scanning
        blocks missed since the last persisted checkpoint and never marking a
        transaction `confirmed` when its execution receipt is missing.
        """
        if not hasattr(self.node_manager, "get_evm_latest_block"):
            return
        try:
            latest_info = self.node_manager.get_evm_latest_block(
                full_transactions=True, timeout=2
            )
        except Exception as exc:
            logger.debug("EVM block RPC unavailable: %s", exc)
            return
        if not isinstance(latest_info, dict) or not latest_info.get("found"):
            return

        current_height = int(latest_info.get("height") or 0)
        start_height = (
            self._last_evm_block_height + 1
            if self._last_evm_block_height is not None
            else current_height
        )
        for height in range(start_height, min(current_height, start_height + 99) + 1):
            if self._stopping():
                return
            try:
                block = (
                    latest_info
                    if height == current_height
                    else self.node_manager.get_evm_block_by_number(
                        height, full_transactions=True, timeout=3
                    )
                )
            except Exception:
                return
            if not isinstance(block, dict) or not block.get("found") or int(block.get("height") or 0) != height:
                return  # Retry the missing block on the next poll.
            block_txs = [tx for tx in (block.get("transactions") or []) if isinstance(tx, dict)]
            if block_txs and self._last_evm_block_height is None:
                # Keep this first block replayable if interrupted between its movements.
                self._last_evm_block_height = height - 1
                self._save_checkpoint()
            receipts: Dict[str, Any] = {}
            has_receipt_client = hasattr(self.node_manager, "get_evm_transaction_receipt")
            if block_txs and has_receipt_client:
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
                    self.feed_health["evm_receipts"] = "degraded"
                    attempts = self._missing_receipt_retries.get(height, 0) + 1
                    self._missing_receipt_retries[height] = attempts
                    if attempts < self._max_receipt_retries:
                        return  # Retry this block until execution receipts arrive.
                    logger.warning(
                        "EVM block %s still missing receipt(s) after %d attempts; "
                        "persisting unverified transactions as pending rather than confirmed",
                        height,
                        attempts,
                    )
                else:
                    self.feed_health["evm_receipts"] = "available"

            self._missing_receipt_retries.pop(height, None)
            for tx in block_txs:
                receipt = receipts.get(tx.get("hash"))
                if has_receipt_client:
                    receipt_status = receipt.get("status") if isinstance(receipt, dict) else None
                    if receipt_status in (0, "0x0", "0x00", False):
                        status = "failed"
                    elif receipt_status in (1, "0x1", "0x01", True):
                        status = "confirmed"
                    else:
                        # Never fabricate confirmation when execution receipt is missing.
                        status = "pending"
                else:
                    status = "confirmed"

                yield from self._evm_movements({
                    **tx,
                    "_source": "block",
                    "status": status,
                    "height": height,
                    "timestamp": tx.get("timestamp") or block.get("timestamp"),
                }, receipt)

            # Caller has persisted every yielded transaction before advancing.
            self._last_evm_block_height = height
            self._save_checkpoint()
