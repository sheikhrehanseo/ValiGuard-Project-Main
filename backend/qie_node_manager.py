"""
qie_node_manager.py
Manager for QIE blockchain node interactions via Tendermint RPC, Standard EVM JSON-RPC,
and the QIE Mainnet Explorer REST API v2.

Reference: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3
"""

from concurrent.futures import ThreadPoolExecutor
import json
import logging
import os
import re
import signal
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

QIE_EXPLORER_API_BASE = os.getenv(
    "QIE_EXPLORER_API_URL", "https://mainnet.qie.digital/api/v2"
)
QIE_COSMOS_REST_URL = os.getenv(
    "QIE_COSMOS_REST_URL", "https://rest.cosmos.directory/qie"
)
QIE_VALIDATOR_DIRECTORY_URL = os.getenv(
    "QIE_VALIDATOR_DIRECTORY_URL", "https://validators.cosmos.directory/chains/qie"
)


def get_configured_bridge_contracts() -> Set[str]:
    """Return normalized lowercase bridge contract addresses from VALIGUARD_BRIDGE_CONTRACTS."""
    raw = os.getenv("VALIGUARD_BRIDGE_CONTRACTS", "")
    return {
        item.strip().lower()
        for item in raw.split(",")
        if item.strip()
    }


def canonical_evm_hash(tx_hash: str) -> str:
    """Normalize the EVM parent without changing Cosmos hashes or movement suffixes."""
    parent, separator, suffix = tx_hash.partition("#")
    if re.fullmatch(r"0[xX][0-9a-fA-F]{64}", parent):
        return parent.lower() + separator + suffix
    return tx_hash


def _has_rpc_value(value: Any) -> bool:
    """Some RPCs use all-zero hex placeholders for missing hashes and heights."""
    return bool(value) and not re.fullmatch(r"(?:0[xX])?0+", str(value))


def is_pending_evm_transaction(tx: Any) -> bool:
    """Reject mined transactions even when a gateway labels its latest block pending."""
    if not isinstance(tx, dict) or not (tx.get("hash") or tx.get("tx_hash") or tx.get("txHash")):
        return False
    if _has_rpc_value(tx.get("blockHash")) or tx.get("status") not in (None, "", "pending", "unconfirmed"):
        return False
    # A proposed height alone is valid. Index zero is a real position in a block.
    return not (_has_rpc_value(tx.get("blockNumber")) and tx.get("transactionIndex") is not None)


def token_log_index(value: Any) -> Optional[int]:
    """Explorer uses decimal indices and RPC receipts use hex quantities."""
    if isinstance(value, str) and re.fullmatch(r"0[xX][0-9a-fA-F]+", value):
        return int(value, 16)
    return int(value) if str(value).isdecimal() else None


def token_movement_suffix(log_index: Any, occurrence: int = 0) -> str:
    """Use the log's position on-chain, falling back to its Explorer ordinal."""
    index = token_log_index(log_index)
    return f"log{index}" if index is not None else f"tt{occurrence}"


def _explorer_native_value(item: Dict[str, Any]) -> float:
    try:
        return int(str(item.get("value"))) / 10**18
    except (TypeError, ValueError, OverflowError):
        return 0.0


_BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _bech32_polymod(values: List[int]) -> int:
    generator = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    chk = 1
    for value in values:
        top = chk >> 25
        chk = ((chk & 0x1FFFFFF) << 5) ^ value
        for i in range(5):
            chk ^= generator[i] if ((top >> i) & 1) else 0
    return chk


def _bech32_hrp_expand(hrp: str) -> List[int]:
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _convert_bits(data: Iterable[int], from_bits: int, to_bits: int, pad: bool = True) -> Optional[List[int]]:
    acc = 0
    bits = 0
    ret: List[int] = []
    maxv = (1 << to_bits) - 1
    max_acc = (1 << (from_bits + to_bits - 1)) - 1
    for value in data:
        if value < 0 or (value >> from_bits):
            return None
        acc = ((acc << from_bits) | value) & max_acc
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            ret.append((acc >> bits) & maxv)
    if pad:
        if bits:
            ret.append((acc << (to_bits - bits)) & maxv)
    elif bits >= from_bits or ((acc << (to_bits - bits)) & maxv):
        return None
    return ret


def _bech32_encode(hrp: str, data_5bit: List[int]) -> str:
    combined = data_5bit + [0] * 6
    polymod = _bech32_polymod(_bech32_hrp_expand(hrp) + combined) ^ 1
    checksum = [(polymod >> 5 * (5 - i)) & 31 for i in range(6)]
    return hrp + "1" + "".join(_BECH32_CHARSET[d] for d in data_5bit + checksum)


def derive_validator_addresses(address: Optional[str]) -> Dict[str, Optional[str]]:
    """
    Verify and decode a valid 20-byte Cosmos Bech32 address (qievaloper1... / qie1...)
    into its matching valoper, account (qie1...), and EVM (0x...) forms.
    Returns None values for synthetic or non-Bech32 inputs.
    """
    empty = {"valoper": None, "account": None, "evm": None}
    if not address or not isinstance(address, str):
        return empty
    bech = address.strip().lower()
    if any(ord(x) < 33 or ord(x) > 126 for x in bech):
        return empty
    pos = bech.rfind("1")
    if pos < 1 or pos + 7 > len(bech):
        return empty
    hrp = bech[:pos]
    if hrp not in ("qievaloper", "qie"):
        return empty
    data = [_BECH32_CHARSET.find(ch) for ch in bech[pos + 1 :]]
    if any(d < 0 for d in data):
        return empty
    if _bech32_polymod(_bech32_hrp_expand(hrp) + data) != 1:
        return empty
    raw_bytes = _convert_bits(data[:-6], 5, 8, pad=False)
    if raw_bytes is None or len(raw_bytes) != 20:
        return empty
    payload_5bit = data[:-6]
    return {
        "valoper": _bech32_encode("qievaloper", payload_5bit),
        "account": _bech32_encode("qie", payload_5bit),
        "evm": "0x" + bytes(raw_bytes).hex(),
    }


class QIENodeManager:
    """Manager for QIE node operations, Tendermint RPC, and Standard EVM JSON-RPC interactions."""

    def __init__(
        self,
        rpc_url: Optional[str] = None,
        chain_id: Optional[str] = None,
        moniker: Optional[str] = None,
        qie_home: Optional[str] = None,
        qied_binary: str = "qied",
        evm_rpc_url: Optional[str] = None,
    ):
        self.rpc_url = rpc_url or os.getenv("QIE_RPC_URL", "http://localhost:26657")
        self.evm_rpc_url = evm_rpc_url or os.getenv("QIE_EVM_RPC_URL", "http://localhost:8545")
        self.rpc_protocol = os.getenv("QIE_RPC_PROTOCOL", "auto").lower()
        if self.rpc_protocol not in {"auto", "tendermint", "evm"}:
            raise ValueError("QIE_RPC_PROTOCOL must be auto, tendermint, or evm")
        self.chain_id = chain_id or os.getenv("QIE_CHAIN_ID", "qie_1990-1")
        self.moniker = moniker or os.getenv("QIE_MONIKER", "valiguard-ai-validator")
        self.qie_home = qie_home or os.getenv("QIE_HOME", os.path.expanduser("~/.qieMainnetNode"))
        self.qied_binary = qied_binary
        self.explorer_api_url = QIE_EXPLORER_API_BASE.rstrip("/")

        self.node_process: Optional[subprocess.Popen] = None
        self.is_running = False
        self._validator_set_cache: Dict[str, Any] = {"result": None, "fetched_at": 0.0}
        self._live_validators_cache: Dict[str, Any] = {"result": None, "fetched_at": 0.0}
        self._validator_activity_cache: Dict[str, Any] = {"key": None, "result": {}, "fetched_at": 0.0}
        self.last_evm_mempool_status: Dict[str, Any] = {
            "available": None,
            "source": "unknown",
            "count": 0,
        }

        self.session = self._create_session()

        logger.info(
            f"QIE Node Manager initialized: rpc_url={self.rpc_url}, "
            f"evm_rpc_url={self.evm_rpc_url}, chain_id={self.chain_id}, moniker={self.moniker}"
        )

    def _create_session(self) -> requests.Session:
        """Create a requests session with retries and verified TLS."""
        session = requests.Session()
        session.verify = True
        retry_strategy = Retry(
            total=2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
            backoff_factor=0.5,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def uses_tendermint_rpc(self) -> bool:
        """Identify the configured RPC protocol, independently of its port."""
        if self.rpc_protocol != "auto":
            return self.rpc_protocol == "tendermint"
        hostname = urlparse(self.rpc_url).hostname or ""
        legacy_evm_hosts = {
            f"rpc{number}{network}.qie.digital"
            for number in range(1, 7)
            for network in ("mainnet", "testnet")
        }
        return hostname not in legacy_evm_hosts

    def is_public_qie_gateway(self) -> bool:
        """Return True when configured against a live QIE public gateway (*.qie.digital)."""
        hosts = [urlparse(url).hostname or "" for url in (self.rpc_url, self.evm_rpc_url)]
        return any(host == "qie.digital" or host.endswith(".qie.digital") for host in hosts)

    def _rpc_call(self, method: str, params: Optional[Dict] = None, timeout: int = 10) -> Dict[str, Any]:
        """Make a JSON-RPC call to the Tendermint RPC endpoint."""
        try:
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": method,
                "params": params or {},
            }

            try:
                response = self.session.post(
                    self.rpc_url,
                    json=payload,
                    timeout=timeout,
                )
                response.raise_for_status()

                data = response.json()
                if "error" in data and data["error"]:
                    logger.debug(f"RPC error for {method}: {data['error']}")
                    return {}

                return data.get("result", {})

            except Exception as inner_e:
                logger.debug(f"RPC Connection failed for {method} (running in offline mode): {inner_e}")
                return {}

        except Exception as e:
            logger.error(f"Unexpected RPC error: {e}")
            return {}

    def rpc_call(
        self,
        method: str,
        params: Optional[Dict] = None,
        timeout: int = 3,
    ) -> Dict[str, Any]:
        """Expose a bounded Tendermint RPC call for ingestion and other runtime services."""
        return self._rpc_call(method, params=params, timeout=timeout)

    def _evm_rpc_call(
        self,
        method: str,
        params: Optional[List[Any]] = None,
        timeout: int = 3,
        use_session: bool = False,
    ) -> Any:
        """Make a standard Ethereum JSON-RPC 2.0 call to the QIE EVM RPC endpoint."""
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params if params is not None else [],
        }
        http_client = self.session if use_session else requests
        try:
            response = http_client.post(
                self.evm_rpc_url, json=payload, timeout=timeout,
            )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict):
                if data.get("error"):
                    logger.debug(f"EVM RPC error for {method}: {data['error']}")
                    return None
                return data.get("result")
            return None
        except Exception as exc:
            logger.debug(f"EVM RPC connection failed for {method}: {exc}")
            return None

    def evm_rpc_call(
        self,
        method: str,
        params: Optional[List[Any]] = None,
        timeout: int = 3,
    ) -> Any:
        """Expose a bounded one-shot EVM JSON-RPC call for runtime services."""
        return self._evm_rpc_call(method, params=params, timeout=timeout, use_session=False)

    def get_evm_block_number(self, timeout: int = 3) -> Optional[int]:
        """Query the latest block height via standard EVM eth_blockNumber."""
        result = self.evm_rpc_call("eth_blockNumber", [], timeout=timeout)
        if isinstance(result, str) and result.startswith(("0x", "0X")):
            try:
                return int(result, 16)
            except ValueError:
                return None
        if isinstance(result, int):
            return result
        return None

    def get_evm_sync_info(self, timeout: int = 3) -> Dict[str, Any]:
        height = self.get_evm_block_number(timeout=timeout)
        if height is None:
            return {}
        reply = self.evm_rpc_call("eth_syncing", [], timeout=timeout)
        catching_up = None
        if reply is False:
            catching_up = False
        elif isinstance(reply, dict) and "currentBlock" in reply and "highestBlock" in reply:
            catching_up = True
        return {"latest_block_height": str(height), "catching_up": catching_up}

    def get_evm_block_by_number(
        self, block_identifier: Any = "latest", full_transactions: bool = True, timeout: int = 3
    ) -> Dict[str, Any]:
        """Get a specific or latest block via standard EVM eth_getBlockByNumber."""
        if isinstance(block_identifier, int):
            block_param = hex(block_identifier)
        else:
            block_param = str(block_identifier)

        block = self.evm_rpc_call(
            "eth_getBlockByNumber", [block_param, full_transactions], timeout=timeout
        )
        if not isinstance(block, dict):
            return {
                "found": False,
                "message": "Failed to retrieve EVM block",
                "data": {},
                "height": 0,
                "transactions": [],
            }

        raw_number = block.get("number")
        try:
            height = int(raw_number, 16) if isinstance(raw_number, str) else int(raw_number or 0)
        except (ValueError, TypeError):
            height = 0

        raw_ts = block.get("timestamp")
        iso_ts: Optional[str] = None
        if raw_ts is not None:
            try:
                ts_int = int(raw_ts, 16) if isinstance(raw_ts, str) else int(raw_ts)
                iso_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts_int))
            except (ValueError, TypeError, OSError):
                iso_ts = None

        txs = block.get("transactions") or []
        return {
            "found": True,
            "message": "EVM block retrieved successfully",
            "data": block,
            "height": height,
            "miner": block.get("miner"),
            "timestamp": iso_ts,
            "transactions": txs if isinstance(txs, list) else [],
        }

    def get_evm_latest_block(
        self, full_transactions: bool = True, timeout: int = 3
    ) -> Dict[str, Any]:
        """Get the latest block and its transactions via standard EVM eth_getBlockByNumber."""
        return self.get_evm_block_by_number(
            block_identifier="latest", full_transactions=full_transactions, timeout=timeout
        )

    def get_explorer_recent_transactions(
        self, limit: Optional[int] = 30, timeout: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Fetch real pending transactions, token transfers (/token-transfers),
        and native/contract transactions (/transactions) from QIE Explorer API v2.

        Reserve the parent hash for a nonzero native transfer. For token-only
        transactions the first token retains the parent hash as before.
        With limit=None return all movements in the fetched pages.
        """
        tx_items: List[Dict[str, Any]] = []
        token_transfer_items: List[Dict[str, Any]] = []
        configured_bridges = get_configured_bridge_contracts()

        for path in (
            "/transactions?filter=pending",
            "/main-page/transactions",
            "/transactions",
        ):
            url = f"{self.explorer_api_url}{path}"
            try:
                resp = requests.get(url, timeout=timeout)
                if not resp.ok:
                    continue
                payload = resp.json()
                if isinstance(payload, list):
                    tx_items.extend(payload)
                elif isinstance(payload, dict) and isinstance(payload.get("items"), list):
                    tx_items.extend(payload["items"])
            except Exception as exc:
                logger.debug(f"QIE explorer transactions fetch failed ({url}): {exc}")

        try:
            tt_resp = requests.get(
                f"{self.explorer_api_url}/token-transfers", timeout=timeout
            )
            if tt_resp.ok:
                tt_payload = tt_resp.json()
                if isinstance(tt_payload, list):
                    token_transfer_items = tt_payload
                elif isinstance(tt_payload, dict) and isinstance(tt_payload.get("items"), list):
                    token_transfer_items = tt_payload["items"]
        except Exception as exc:
            logger.debug(f"QIE explorer token-transfers fetch failed: {exc}")

        # The general and token feeds are independent snapshots. A payable
        # contract call can carry QIE and emit one or more token transfers.
        embedded_parents: Dict[str, Dict[str, Any]] = {}
        native_parents: Dict[str, Dict[str, Any]] = {}
        for item in tx_items:
            if isinstance(item, dict) and item.get("hash"):
                parent_hash = canonical_evm_hash(item["hash"])
                if item.get("token_transfers"):
                    embedded_parents[parent_hash] = item
                if _explorer_native_value(item) > 0:
                    native_parents[parent_hash] = item

        # A recent transaction may have embedded logs before the transfer
        # endpoint lists them. Use each log once across both responses.
        token_transfer_items = list(token_transfer_items)
        for parent_hash, item in embedded_parents.items():
            height = item.get("block") or item.get("block_number")
            states = {str(item.get(key)).lower() for key in ("status", "result")}
            if height is None or states & {"pending", "error", "failed", "reverted"}:
                continue
            for ordinal, transfer in enumerate(item.get("token_transfers") or []):
                if isinstance(transfer, dict):
                    token_transfer_items.append({
                        "timestamp": item.get("timestamp"), "block_number": height,
                        **transfer, "tx_hash": parent_hash, "_embedded_ordinal": ordinal,
                    })

        seen_record_hashes: Set[str] = set()
        seen_logs: Set[Tuple[str, str]] = set()
        tt_hash_counts: Dict[str, int] = {}
        mixed_parents: Dict[str, Dict[str, Any]] = {}
        normalized_list: List[Dict[str, Any]] = []

        # Process token transfers first, preserving multiple movements per tx_hash
        for tt in token_transfer_items:
            if not isinstance(tt, dict):
                continue
            base_hash = canonical_evm_hash(tt.get("tx_hash") or tt.get("transaction_hash") or "")
            if not base_hash:
                continue
            if base_hash in native_parents:
                mixed_parents[base_hash] = native_parents[base_hash]
            # Reserve room for the native parent even on a page full of logs.
            if limit is not None and len(normalized_list) + len(mixed_parents) >= limit:
                break

            count = tt_hash_counts.get(base_hash, 0)
            occurrence = tt.get("_embedded_ordinal", count)
            # Both endpoints can report the same log with only one supplying
            # its index. Match those copies by their position within the parent.
            if occurrence < count and (
                tt.get("log_index") is None or (base_hash, f"tt{occurrence}") in seen_logs
            ):
                continue
            suffix = token_movement_suffix(tt.get("log_index"), occurrence)
            # A second feed can start at a different log. Only the first unique
            # token gets the bare hash, regardless of its position on that feed.
            record_hash = f"{base_hash}#{suffix}" if base_hash in native_parents or count else base_hash
            if record_hash in seen_record_hashes or (base_hash, suffix) in seen_logs:
                continue
            seen_logs.add((base_hash, suffix))
            tt_hash_counts[base_hash] = count + 1
            seen_record_hashes.add(record_hash)

            from_obj = tt.get("from") if isinstance(tt.get("from"), dict) else {}
            to_obj = tt.get("to") if isinstance(tt.get("to"), dict) else {}
            token_obj = tt.get("token") if isinstance(tt.get("token"), dict) else {}
            total_obj = tt.get("total") if isinstance(tt.get("total"), dict) else {}

            sender = from_obj.get("hash") or "0x0000000000000000000000000000000000000000"
            receiver = to_obj.get("hash") or "0x0000000000000000000000000000000000000000"

            decimals = None
            try:
                raw_decimals = total_obj.get("decimals")
                if raw_decimals is None:
                    raw_decimals = token_obj.get("decimals")
                decimals = int(raw_decimals) if raw_decimals is not None else None
            except (ValueError, TypeError):
                pass

            value_amount = None
            raw_val = total_obj.get("value")
            if raw_val is not None and decimals is not None and 0 <= decimals <= 255:
                try:
                    value_amount = round(int(str(raw_val)) / (10 ** decimals), 6)
                except (ValueError, TypeError):
                    pass

            token_symbol = (token_obj.get("symbol") or "").strip()
            token_name = (token_obj.get("name") or "").strip()
            token_addr = (token_obj.get("address") or token_obj.get("address_hash") or receiver).strip()
            token_addr_lower = token_addr.lower()
            bridge_address = next((addr for addr in (token_addr_lower, sender.lower(), receiver.lower())
                                   if addr in configured_bridges), None)

            if bridge_address:
                route_name = f"{token_symbol or token_name or 'QIE'} Bridge"
            elif token_symbol and token_name and token_symbol.lower() not in token_name.lower():
                route_name = f"{token_name} ({token_symbol})"
            elif token_name:
                route_name = token_name
            elif token_symbol:
                route_name = f"{token_symbol} Token Transfer"
            else:
                route_name = f"Token Contract ({token_addr[:8]}...)"

            normalized_list.append({
                "hash": record_hash,
                "parent_tx_hash": base_hash,
                "log_index": token_log_index(tt.get("log_index")),
                "token_ordinal": occurrence,
                "token_decimals": decimals,
                "sender": sender,
                "receiver": receiver,
                "value": value_amount,
                "asset_symbol": token_symbol or None,
                "asset_address": token_addr_lower,
                "source_chain": route_name[:50],
                "destination_chain": "QIE",
                "bridge_address": bridge_address,
                "bridge_chain_name": route_name[:50],
                "height": tt.get("block_number") or 1,
                "status": "confirmed",
                "timestamp": tt.get("timestamp"),
                "_source": "block",
            })

            if limit is not None and len(normalized_list) >= limit:
                return normalized_list

        # Process general transactions (pending mempool, native QIE transfers, and verified contracts)
        # Include the matching native rows before unrelated items fill the page.
        for item in [*mixed_parents.values(), *tx_items]:
            if not isinstance(item, dict):
                continue
            tx_hash = canonical_evm_hash(item.get("hash") or "")
            if not tx_hash or tx_hash in seen_record_hashes:
                continue
            seen_record_hashes.add(tx_hash)

            from_obj = item.get("from") if isinstance(item.get("from"), dict) else {}
            to_obj = item.get("to") if isinstance(item.get("to"), dict) else {}
            sender = from_obj.get("hash") or "0x0000000000000000000000000000000000000000"
            receiver = to_obj.get("hash") or "0x0000000000000000000000000000000000000000"

            value_qie = _explorer_native_value(item)

            is_contract = bool(
                to_obj.get("is_contract")
                or to_obj.get("is_verified")
                or "contract_call" in (item.get("tx_types") or item.get("transaction_types") or [])
            )
            to_name = (
                to_obj.get("name")
                or (to_obj.get("implementations") or [{}])[0].get("name")
                if isinstance(to_obj.get("implementations"), list) and to_obj.get("implementations")
                else to_obj.get("name")
            )
            method_name = item.get("method")
            is_verified_bridge = (
                receiver.lower() in configured_bridges
                or sender.lower() in configured_bridges
            )

            if is_verified_bridge:
                route_chain = str(to_name or "QIE Bridge Contract").strip()[:50]
                bridge_addr = receiver.lower()
            elif to_name:
                route_chain = str(to_name).strip()[:50]
                bridge_addr = None
            elif is_contract and receiver:
                short_addr = f"{receiver[:8]}...{receiver[-4:]}"
                route_chain = (
                    f"Contract {method_name} ({short_addr})"[:50]
                    if method_name
                    else f"Smart Contract ({short_addr})"
                )
                bridge_addr = None
            else:
                route_chain = "QIE Native Transfer"
                bridge_addr = None

            status_raw = str(item.get("status") or "").lower()
            result_raw = str(item.get("result") or "").lower()
            block_num = item.get("block") or item.get("block_number")

            if block_num is None or status_raw == "pending" or result_raw == "pending":
                tx_source = "mempool"
                tx_status = "pending"
            elif status_raw in ("error", "failed", "reverted") or result_raw in ("error", "failed", "reverted"):
                tx_source = "block"
                tx_status = "failed"
            else:
                tx_source = "block"
                tx_status = "confirmed"

            normalized_list.append({
                "hash": tx_hash,
                "sender": sender,
                "receiver": receiver,
                "value": value_qie,
                "asset_symbol": "QIE",
                "asset_address": None,
                "source_chain": route_chain,
                "destination_chain": "QIE",
                "bridge_address": bridge_addr,
                "bridge_chain_name": route_chain,
                "height": block_num if tx_source == "block" else None,
                "status": tx_status,
                "timestamp": item.get("timestamp"),
                "_source": tx_source,
            })

            if limit is not None and len(normalized_list) >= limit:
                break

        return normalized_list

    def get_live_network_validators(self, timeout: int = 5) -> List[Dict[str, Any]]:
        """
        Fetch real QIE Mainnet validators (both active/online and inactive/offline)
        directly from the QIE Cosmos SDK staking module and validator directory.
        """
        validators_out: List[Dict[str, Any]] = []

        cosmos_urls = [
            QIE_VALIDATOR_DIRECTORY_URL,
            f"{QIE_COSMOS_REST_URL.rstrip('/')}/cosmos/staking/v1beta1/validators?pagination.limit=200",
        ]
        raw_validators: List[Dict[str, Any]] = []
        for url in cosmos_urls:
            try:
                resp = requests.get(url, timeout=timeout)
                if not resp.ok:
                    continue
                payload = resp.json()
                if isinstance(payload, dict) and isinstance(payload.get("validators"), list):
                    raw_validators = payload["validators"]
                    if raw_validators:
                        break
            except Exception as exc:
                logger.debug(f"Cosmos validator fetch failed ({url}): {exc}")

        if raw_validators:
            for item in raw_validators:
                if not isinstance(item, dict):
                    continue
                addr = (
                    item.get("operator_address")
                    or item.get("address")
                    or ""
                ).strip()
                if not addr:
                    continue

                desc = item.get("description") if isinstance(item.get("description"), dict) else {}
                moniker = (
                    item.get("moniker")
                    or desc.get("moniker")
                    or item.get("name")
                    or addr[:16]
                ).strip()

                raw_tokens = item.get("tokens") or item.get("delegator_shares") or "0"
                try:
                    token_str = str(raw_tokens).split(".")[0]
                    stake_qie = round(int(token_str) / 1e18, 2)
                except (ValueError, TypeError):
                    stake_qie = 0.0

                status_str = str(item.get("status") or "").upper()
                jailed = bool(item.get("jailed", False))
                is_active = (
                    not jailed
                    and status_str in ("BOND_STATUS_BONDED", "BONDED", "3", "ACTIVE")
                )

                uptime = None
                missed_periods = item.get("missed_blocks_periods")
                missed_recent = 0
                if isinstance(missed_periods, list) and missed_periods:
                    last_period = missed_periods[-1] if isinstance(missed_periods[-1], dict) else {}
                    blocks_win = float(last_period.get("blocks") or 0)
                    missed = float(last_period.get("missed") or 0)
                    if blocks_win > 0:
                        uptime = round(max(0.0, min(100.0, ((blocks_win - missed) / blocks_win) * 100.0)), 2)
                    first_period = missed_periods[0] if isinstance(missed_periods[0], dict) else {}
                    try:
                        missed_recent = int(float(first_period.get("missed") or 0))
                    except (ValueError, TypeError):
                        missed_recent = 0

                signing = item.get("signing_info") if isinstance(item.get("signing_info"), dict) else {}
                missed_counter = signing.get("missed_blocks_counter")
                signing_missed = 0
                if missed_counter is not None:
                    try:
                        signing_missed = int(float(missed_counter))
                    except (ValueError, TypeError):
                        signing_missed = 0
                if uptime is None and missed_counter is not None:
                    try:
                        missed_val = float(missed_counter)
                        uptime = round(max(0.0, min(100.0, ((10000.0 - missed_val) / 10000.0) * 100.0)), 2)
                    except (ValueError, TypeError):
                        uptime = None

                slashes = item.get("slashes")
                slashes_count = len(slashes) if isinstance(slashes, list) else 0
                has_downtime_warning = (
                    missed_recent > 0
                    or signing_missed >= 100
                    or (uptime is not None and uptime < 99.0)
                )
                onchain_alerts = (1 if jailed else 0) + slashes_count + (1 if has_downtime_warning else 0)

                validators_out.append({
                    "address": addr,
                    "hex_address": str(item.get("hex_address") or "").strip().lower(),
                    "name": moniker,
                    "stake_amount": stake_qie,
                    "voting_power": 0.0,
                    "uptime_percentage": uptime,
                    "is_active": is_active,
                    "jailed": jailed,
                    "slashes_count": slashes_count,
                    "onchain_alerts": onchain_alerts,
                })

            validators_out.sort(key=lambda v: (v["is_active"], v["stake_amount"]), reverse=True)
            active_stake = sum(v["stake_amount"] for v in validators_out if v["is_active"]) or 1.0
            for v in validators_out:
                v["voting_power"] = (
                    round((v["stake_amount"] / active_stake) * 100.0, 2)
                    if v["is_active"]
                    else 0.0
                )
            return validators_out

        return validators_out

    def _get_cached_live_validators(self, timeout: int = 4) -> List[Dict[str, Any]]:
        """Cache get_live_network_validators() briefly to keep dashboard refreshes fast."""
        now = time.time()
        cached = self._live_validators_cache.get("result")
        if cached and now - self._live_validators_cache.get("fetched_at", 0.0) < 30.0:
            return cached
        live_vals = self.get_live_network_validators(timeout=timeout)
        if live_vals:
            self._live_validators_cache = {"result": live_vals, "fetched_at": now}
        return live_vals

    def get_validator_onchain_activity(
        self,
        addresses: Iterable[str],
        timeout: int = 3,
    ) -> Dict[str, Dict[str, Optional[int]]]:
        """
        Fetch live per-validator transaction counts (Explorer /counters or EVM RPC
        eth_getTransactionCount fallback) and live consensus health alert counts
        (jailed, slashing events, and missed-block alerts) keyed by address.
        """
        derived_map: Dict[str, Dict[str, Optional[str]]] = {}
        for raw_addr in addresses:
            norm = str(raw_addr or "").strip()
            if not norm:
                continue
            derived = derive_validator_addresses(norm)
            if derived["evm"]:
                derived_map[norm.lower()] = derived

        if not derived_map:
            return {}

        cache_key = tuple(sorted(derived_map.keys()))
        now = time.time()
        if (
            self._validator_activity_cache.get("key") == cache_key
            and now - self._validator_activity_cache.get("fetched_at", 0.0) < 60.0
        ):
            return dict(self._validator_activity_cache.get("result") or {})

        live_vals = self._get_cached_live_validators(timeout=max(timeout, 4))
        alerts_by_addr = {
            str(v.get("address") or "").strip().lower(): int(v.get("onchain_alerts", 0) or 0)
            for v in live_vals
            if v.get("address")
        }

        base_explorer = (self.explorer_api_url or "").strip().rstrip("/")

        def _fetch_tx_count(item: Tuple[str, str]) -> Tuple[str, Optional[int]]:
            key_addr, evm_addr = item
            if base_explorer:
                try:
                    resp = requests.get(
                        f"{base_explorer}/addresses/{evm_addr}/counters",
                        timeout=timeout,
                    )
                    if resp.ok:
                        data = resp.json() or {}
                        tx_cnt = int(data.get("transactions_count") or 0)
                        tt_cnt = int(data.get("token_transfers_count") or 0)
                        return key_addr, tx_cnt + tt_cnt
                except Exception as exc:  # noqa: BLE001
                    logger.debug(f"Validator Explorer counter lookup failed ({evm_addr}): {exc}")

            nonce_hex = self.evm_rpc_call("eth_getTransactionCount", [evm_addr, "latest"], timeout=timeout)
            if isinstance(nonce_hex, str) and nonce_hex.startswith(("0x", "0X")):
                try:
                    return key_addr, int(nonce_hex, 16)
                except ValueError:
                    return key_addr, None
            if isinstance(nonce_hex, int):
                return key_addr, nonce_hex
            return key_addr, None

        tx_pairs = [
            (key_addr, derived["evm"])
            for key_addr, derived in derived_map.items()
            if derived["evm"]
        ]
        tx_counts: Dict[str, Optional[int]] = {}
        if tx_pairs:
            with ThreadPoolExecutor(max_workers=min(8, len(tx_pairs))) as pool:
                for key_addr, count in pool.map(_fetch_tx_count, tx_pairs):
                    tx_counts[key_addr] = count

        out: Dict[str, Dict[str, Optional[int]]] = {}
        for key_addr in derived_map:
            out[key_addr] = {
                "transactions": tx_counts.get(key_addr),
                "alerts": alerts_by_addr.get(key_addr),
            }

        if any(v["transactions"] is not None or v["alerts"] is not None for v in out.values()):
            self._validator_activity_cache = {
                "key": cache_key,
                "result": dict(out),
                "fetched_at": now,
            }
        return out

    @staticmethod
    def _is_verified_bridge_contract_name(name: Optional[str]) -> bool:
        """Return True for verified bridge contracts while excluding DEX pools, tokens, and oracles."""
        lower = (name or "").strip().lower()
        if "bridge" not in lower:
            return False
        excluded = ("oracle", "prediction", "swap", "liquidity", "wrapped", "token")
        return not any(tok in lower for tok in excluded)

    def _probe_evm_bridge_status(self, address: str, timeout: int = 3) -> Optional[str]:
        """
        Verify an EVM bridge contract exists on-chain (eth_getCode) and check
        standard OpenZeppelin paused() state via eth_call (0x5c975abb).
        Returns 'active', 'paused', 'inactive', or None if RPC is unreachable.
        """
        code = self.evm_rpc_call("eth_getCode", [address, "latest"], timeout=timeout)
        if code is None:
            return None
        if not isinstance(code, str) or code.strip().lower() in ("", "0x", "0x0"):
            return "inactive"

        paused_raw = self.evm_rpc_call(
            "eth_call",
            [{"to": address, "data": "0x5c975abb"}, "latest"],
            timeout=timeout,
        )
        if isinstance(paused_raw, str) and paused_raw.startswith(("0x", "0X")) and len(paused_raw) >= 66:
            try:
                if int(paused_raw, 16) != 0:
                    return "paused"
            except ValueError:
                pass
        return "active"

    def _fetch_live_ibc_bridges(self, timeout: int = 4) -> tuple[List[Dict[str, Any]], bool]:
        """Discover live IBC channels and counterparty chains from Cosmos REST."""
        base_rest = (QIE_COSMOS_REST_URL or "").strip().rstrip("/")
        if not base_rest:
            return [], False

        channels_url = f"{base_rest}/ibc/core/channel/v1/channels?pagination.limit=100"
        try:
            resp = requests.get(channels_url, timeout=timeout)
            if not resp.ok:
                return [], False
            payload = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.debug(f"Cosmos IBC channel discovery failed ({channels_url}): {exc}")
            return [], False

        if not isinstance(payload, dict) or not isinstance(payload.get("channels"), list):
            return [], False

        discovered: List[Dict[str, Any]] = []
        for item in payload["channels"]:
            if not isinstance(item, dict):
                continue
            channel_id = str(item.get("channel_id") or "").strip()
            port_id = str(item.get("port_id") or "transfer").strip()
            state = str(item.get("state") or "").upper()
            if not channel_id:
                continue

            peer_chain = None
            try:
                cs_url = f"{base_rest}/ibc/core/channel/v1/channels/{channel_id}/ports/{port_id}/client_state"
                cs_resp = requests.get(cs_url, timeout=timeout)
                if cs_resp.ok:
                    cs_data = cs_resp.json() or {}
                    identified = cs_data.get("identified_client_state") or {}
                    client_state = (
                        identified.get("client_state")
                        if isinstance(identified, dict)
                        else cs_data.get("client_state")
                    )
                    if isinstance(client_state, dict) and client_state.get("chain_id"):
                        peer_chain = str(client_state["chain_id"]).strip()
            except Exception:  # noqa: BLE001
                peer_chain = None

            status = "active" if state == "STATE_OPEN" else "inactive"
            label = f"IBC ({channel_id} -> {peer_chain})" if peer_chain else f"IBC ({channel_id})"
            discovered.append({
                "address": f"ibc:{port_id}:{channel_id}",
                "chain_name": label,
                "status": status,
                "source": "ibc",
            })

        return discovered, True

    def _fetch_explorer_bridge_contracts(self, timeout: int = 4) -> tuple[Dict[str, str], bool]:
        """Search verified bridge smart contracts from QIE Explorer API v2."""
        base_explorer = (self.explorer_api_url or "").strip().rstrip("/")
        if not base_explorer:
            return {}, False

        discovered: Dict[str, str] = {}
        explorer_ok = False
        for path in ("/smart-contracts?q=Bridge", "/search?q=bridge"):
            url = f"{base_explorer}{path}"
            try:
                resp = requests.get(url, timeout=timeout)
                if not resp.ok:
                    continue
                payload = resp.json()
                explorer_ok = True
            except Exception as exc:  # noqa: BLE001
                logger.debug(f"QIE Explorer bridge lookup failed ({url}): {exc}")
                continue

            items = payload if isinstance(payload, list) else (payload.get("items") or [])
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                addr_obj = item.get("address") if isinstance(item.get("address"), dict) else {}
                raw_addr = (
                    addr_obj.get("hash")
                    or item.get("address_hash")
                    or item.get("hash")
                    or (item.get("address") if isinstance(item.get("address"), str) else "")
                )
                addr = str(raw_addr or "").strip().lower()
                if not addr.startswith("0x") or len(addr) != 42:
                    continue
                name = (
                    item.get("name")
                    or addr_obj.get("name")
                    or ""
                ).strip()
                item_type = str(item.get("type") or "").lower()
                if item_type and item_type not in ("contract", "address"):
                    continue
                if self._is_verified_bridge_contract_name(name):
                    discovered[addr] = name

        return discovered, explorer_ok

    def get_live_network_bridges(
        self,
        known_addresses: Optional[Iterable[str]] = None,
        timeout: int = 4,
    ) -> Dict[str, Any]:
        """
        Discover and health-check live bridges across Cosmos IBC channels and
        verified EVM bridge contracts using live RPC/Explorer queries.
        """
        ibc_bridges, ibc_checked = self._fetch_live_ibc_bridges(timeout=timeout)
        evm_candidates, explorer_checked = self._fetch_explorer_bridge_contracts(timeout=timeout)

        configured = get_configured_bridge_contracts()
        for addr in configured:
            norm = str(addr).strip().lower()
            if norm.startswith("0x") and norm not in evm_candidates:
                evm_candidates[norm] = f"QIE Bridge ({norm[:8]}...{norm[-4:]})"

        for addr in known_addresses or ():
            norm = str(addr).strip().lower()
            if norm.startswith("0x") and len(norm) == 42 and norm not in evm_candidates:
                evm_candidates[norm] = f"QIE Bridge ({norm[:8]}...{norm[-4:]})"

        # Best-effort name resolution for configured/known EVM contracts via Explorer
        if explorer_checked and evm_candidates:
            base_explorer = (self.explorer_api_url or "").strip().rstrip("/")
            for addr in list(evm_candidates.keys()):
                if not evm_candidates[addr].startswith("QIE Bridge ("):
                    continue
                try:
                    addr_resp = requests.get(f"{base_explorer}/addresses/{addr}", timeout=timeout)
                    if addr_resp.ok:
                        info = addr_resp.json() or {}
                        verified_name = str(info.get("name") or "").strip()
                        if verified_name and (
                            addr in configured or self._is_verified_bridge_contract_name(verified_name)
                        ):
                            evm_candidates[addr] = verified_name
                except Exception:  # noqa: BLE001
                    pass

        evm_bridges: List[Dict[str, Any]] = []
        evm_checked = False
        for addr, name in evm_candidates.items():
            status = self._probe_evm_bridge_status(addr, timeout=timeout)
            if status is None:
                continue
            evm_checked = True
            evm_bridges.append({
                "address": addr,
                "chain_name": name,
                "status": status,
                "source": "evm",
            })

        return {
            "bridges": ibc_bridges + evm_bridges,
            "ibc_checked": ibc_checked,
            "explorer_checked": explorer_checked,
            "evm_checked": evm_checked,
        }

    def get_evm_pending_transactions_status(self, timeout: int = 3) -> Dict[str, Any]:
        """
        Fetch pending mempool transactions via EVM JSON-RPC while explicitly
        distinguishing an empty mempool (`available=True, transactions=[]`)
        from an unavailable provider (`available=False, transactions=[]`).
        """
        def result(source: str, transactions: List[Dict[str, Any]]) -> Dict[str, Any]:
            status = {
                "available": source != "unavailable",
                "source": source,
                "count": len(transactions),
            }
            self.last_evm_mempool_status = status
            return {**status, "transactions": transactions}

        block = self.evm_rpc_call("eth_getBlockByNumber", ["pending", True], timeout=timeout)
        block_txs = block.get("transactions") if isinstance(block, dict) else None
        if isinstance(block_txs, list):
            pending = [tx for tx in block_txs if is_pending_evm_transaction(tx)]
            if pending:
                return result("pending_block", pending)

        txpool = self.evm_rpc_call("txpool_content", [], timeout=timeout)
        pending_map = txpool.get("pending") if isinstance(txpool, dict) else None
        if isinstance(pending_map, dict):
            pending = [
                tx for nonce_map in pending_map.values() if isinstance(nonce_map, dict)
                for tx in nonce_map.values() if is_pending_evm_transaction(tx)
            ]
            if pending or not pending_map:
                return result("txpool", pending)

        # A mined-only response gives no information about mempool availability.
        if block_txs == []:
            return result("pending_block", [])
        return result("unavailable", [])

    def get_evm_pending_transactions(self, timeout: int = 3) -> List[Dict[str, Any]]:
        """Fetch pending mempool transactions via standard EVM JSON-RPC."""
        return self.get_evm_pending_transactions_status(timeout=timeout)["transactions"]

    def get_evm_transaction(self, tx_hash: str, timeout: int = 3) -> Dict[str, Any]:
        """Fetch a single transaction by hash via EVM eth_getTransactionByHash."""
        tx = self.evm_rpc_call("eth_getTransactionByHash", [tx_hash], timeout=timeout)
        if isinstance(tx, dict):
            return {"found": True, "data": tx, "message": "Transaction found"}
        return {"found": False, "data": {}, "message": "Transaction not found"}

    def get_evm_transaction_receipt(self, tx_hash: str, timeout: int = 3):
        """Execution result; inclusion in a block alone does not imply success."""
        return self.evm_rpc_call("eth_getTransactionReceipt", [tx_hash], timeout=timeout)

    def query_evm_balance(self, address: str, timeout: int = 3) -> Dict[str, Any]:
        """Query a 0x account balance via standard EVM eth_getBalance."""
        result = self.evm_rpc_call("eth_getBalance", [address, "latest"], timeout=timeout)
        if isinstance(result, str) and result.startswith(("0x", "0X")):
            try:
                wei_val = int(result, 16)
                return {
                    "success": True,
                    "balance": str(wei_val),
                    "balance_wei": wei_val,
                    "balance_qie": wei_val / 1e18,
                    "denom": "aqie",
                    "message": "Balance retrieved successfully via EVM RPC",
                }
            except ValueError:
                pass
        return {
            "success": False,
            "balance": "0",
            "balance_wei": 0,
            "balance_qie": 0.0,
            "denom": "aqie",
            "message": "Address not found or EVM RPC unavailable",
        }

    def broadcast_evm_transaction(self, raw_tx_hex: str, timeout: int = 10) -> Dict[str, Any]:
        """Broadcast a signed raw hex transaction via standard EVM eth_sendRawTransaction."""
        tx_hash = self._evm_rpc_call(
            "eth_sendRawTransaction", [raw_tx_hex], timeout=timeout, use_session=True
        )
        if isinstance(tx_hash, str) and tx_hash.startswith(("0x", "0X")):
            return {
                "success": True,
                "hash": tx_hash,
                "code": 0,
                "message": "EVM transaction accepted",
            }
        return {
            "success": False,
            "hash": "",
            "code": -1,
            "message": "EVM broadcast failed; no valid response from RPC",
        }

    def start_qie_node(self) -> Dict[str, Any]:
        """Start a local QIE node with configured settings."""
        if self.is_running:
            logger.warning("Node is already running")
            return {
                "success": False,
                "message": "Node is already running",
                "pid": self.node_process.pid if self.node_process else None,
            }

        try:
            logger.info(f"Starting QIE node (moniker: {self.moniker}, home: {self.qie_home})")
            qie_path = Path(self.qie_home)
            qie_path.mkdir(parents=True, exist_ok=True)

            self.node_process = subprocess.Popen(
                [self.qied_binary, "start", "--home", self.qie_home],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )

            self.is_running = True
            logger.info(f"Node started with PID {self.node_process.pid}")
            time.sleep(2)

            return {
                "success": True,
                "message": "Node started successfully",
                "pid": self.node_process.pid,
            }
        except FileNotFoundError:
            logger.error(f"qied binary not found: {self.qied_binary}")
            return {
                "success": False,
                "message": f"qied binary not found at {self.qied_binary}",
                "pid": None,
            }
        except Exception as e:
            logger.error(f"Failed to start node: {e}")
            self.is_running = False
            return {
                "success": False,
                "message": f"Failed to start node: {str(e)}",
                "pid": None,
            }

    def stop_qie_node(self, timeout: int = 10) -> Dict[str, Any]:
        """Gracefully stop the running QIE node."""
        if not self.is_running or self.node_process is None:
            logger.warning("No running node to stop")
            return {
                "success": False,
                "message": "No running node process",
            }

        try:
            logger.info("Stopping QIE node gracefully")
            self.node_process.send_signal(signal.SIGTERM)

            try:
                self.node_process.wait(timeout=timeout)
                logger.info("Node stopped gracefully")
            except subprocess.TimeoutExpired:
                logger.warning(f"Node did not stop within {timeout}s, forcing termination")
                self.node_process.kill()
                self.node_process.wait()
                logger.info("Node forcefully terminated")

            self.is_running = False
            return {
                "success": True,
                "message": "Node stopped successfully",
            }
        except Exception as e:
            logger.error(f"Error stopping node: {e}")
            return {
                "success": False,
                "message": f"Error stopping node: {str(e)}",
            }

    def check_node_health(self) -> Dict[str, Any]:
        """Check the health of the QIE node by querying status."""
        try:
            status = self._rpc_call("status")

            if not status:
                sync_info = self.get_evm_sync_info()
                if sync_info:
                    catching_up = sync_info["catching_up"]
                    return {
                        "healthy": catching_up is False,
                        "message": {False: "Node synced", True: "Node syncing", None: "Sync status unknown"}[catching_up],
                        "height": int(sync_info["latest_block_height"]),
                        "sync_info": sync_info,
                        "validator_info": {},
                    }
                return {
                    "healthy": False,
                    "message": "Node is not responding to RPC calls",
                    "height": 0,
                    "sync_info": {},
                    "validator_info": {},
                }

            sync_info = status.get("sync_info", {})
            validator_info = status.get("validator_info", {})

            height = int(sync_info.get("latest_block_height", 0))
            catching_up = sync_info.get("catching_up")

            healthy = catching_up is False and height > 0

            message = "Node is healthy" if healthy else "Node is syncing or not responding"
            if catching_up:
                message = f"Node is syncing (height: {height})"

            logger.info(f"Node health check: {message}")

            return {
                "healthy": healthy,
                "message": message,
                "height": height,
                "sync_info": sync_info,
                "validator_info": validator_info,
            }
        except Exception as e:
            logger.error(f"Error checking node health: {e}")
            return {
                "healthy": False,
                "message": f"Error checking health: {str(e)}",
                "height": 0,
                "sync_info": {},
                "validator_info": {},
            }

    def get_node_status(self) -> Dict[str, Any]:
        """Get detailed node status from the RPC endpoint."""
        try:
            status = self._rpc_call("status")

            if not status:
                return {
                    "online": False,
                    "message": "Node is not responding",
                    "data": {},
                }

            return {
                "online": True,
                "message": "Node status retrieved successfully",
                "data": status,
            }
        except Exception as e:
            logger.error(f"Error getting node status: {e}")
            return {
                "online": False,
                "message": f"Error: {str(e)}",
                "data": {},
            }

    def get_validator_info(self, validator_address: str) -> Dict[str, Any]:
        """Get information about a specific validator via Tendermint ABCI or Cosmos REST fallback."""
        try:
            if self.uses_tendermint_rpc():
                query_result = self._rpc_call(
                    "abci_query",
                    {
                        "path": f"/custom/staking/validator/{validator_address}",
                        "data": "",
                        "prove": False,
                    },
                    timeout=3,
                )
                if query_result:
                    response_obj = query_result.get("response") if isinstance(query_result, dict) else None
                    if not isinstance(response_obj, dict) or response_obj.get("value"):
                        return {
                            "found": True,
                            "message": "Validator found",
                            "data": query_result,
                        }

            rest_url = f"{QIE_COSMOS_REST_URL.rstrip('/')}/cosmos/staking/v1beta1/validators/{validator_address}"
            try:
                resp = requests.get(rest_url, timeout=3)
                if resp.ok:
                    payload = resp.json()
                    validator_data = payload.get("validator") if isinstance(payload, dict) else None
                    if isinstance(validator_data, dict) and validator_data:
                        return {
                            "found": True,
                            "message": "Validator found via Cosmos REST",
                            "data": validator_data,
                        }
            except Exception as rest_exc:
                logger.debug(f"Cosmos REST validator lookup failed: {rest_exc}")

            return {
                "found": False,
                "message": "Validator not found",
                "data": {},
            }
        except Exception as e:
            logger.error(f"Error getting validator info: {e}")
            return {
                "found": False,
                "message": f"Error: {str(e)}",
                "data": {},
            }

    def get_validator_set(
        self, per_page: int = 100, max_pages: int = 100
    ) -> Dict[str, Any]:
        """Get the validator set from Tendermint's paginated GET endpoint or live QIE network."""
        now = time.time()
        if (
            per_page == 100
            and self._validator_set_cache["result"] is not None
            and now - self._validator_set_cache["fetched_at"] < 30.0
        ):
            return self._validator_set_cache["result"]

        if not self.uses_tendermint_rpc():
            if self.is_public_qie_gateway():
                live_vals = self.get_live_network_validators()
                if live_vals:
                    res = {
                        "success": True,
                        "validators": [
                            {
                                "address": v["address"],
                                "voting_power": str(v["voting_power"]),
                            }
                            for v in live_vals
                        ],
                        "block_height": self.get_evm_block_number() or 0,
                        "total": len(live_vals),
                        "message": "Validator set retrieved from live QIE network",
                    }
                    self._validator_set_cache = {"result": res, "fetched_at": now}
                    return res
            return {
                "success": False,
                "validators": [],
                "block_height": 0,
                "total": 0,
                "message": "Tendermint /validators endpoint not exposed on public EVM gateway",
            }

        validators: List[Dict[str, Any]] = []
        block_height = 0
        base_url = self.rpc_url.rstrip("/")

        try:
            for page in range(1, max_pages + 1):
                response = requests.get(
                    f"{base_url}/validators",
                    params={"page": page, "per_page": per_page},
                    timeout=3,
                )
                response.raise_for_status()
                payload = response.json()
                result = payload.get("result", payload) or {}
                page_validators = result.get("validators") or []
                validators.extend(page_validators)
                block_height = int(result.get("block_height", block_height) or 0)

                total = int(
                    result.get("total", result.get("count_total", 0)) or 0
                )
                if (
                    not page_validators
                    or len(validators) >= total > 0
                    or len(page_validators) < per_page
                ):
                    break

            # Tendermint /validators returns consensus hex_addresses; enrich with operator_address
            # when possible so validator-stats matches stored qievaloper1... rows cleanly via RPC.
            if any(
                isinstance(item, dict)
                and re.fullmatch(r"[0-9a-fA-F]{40}", str(item.get("address") or ""))
                for item in validators
            ):
                live_vals = self._get_cached_live_validators()
                hex_to_op = {
                    v["hex_address"]: v["address"]
                    for v in live_vals
                    if v.get("hex_address") and v.get("address")
                }
                for item in validators:
                    if isinstance(item, dict):
                        hex_addr = str(item.get("address") or "").strip().lower()
                        if hex_addr in hex_to_op:
                            item["operator_address"] = hex_to_op[hex_addr]

            res = {
                "success": True,
                "validators": validators,
                "block_height": block_height,
                "total": len(validators),
                "message": "Validator set retrieved successfully",
            }
            if per_page == 100:
                self._validator_set_cache = {"result": res, "fetched_at": now}
            return res
        except Exception as e:
            if "cosmos.directory" in self.rpc_url.lower() or "qie.digital" in self.rpc_url.lower():
                live_vals = self._get_cached_live_validators()
                if live_vals:
                    res = {
                        "success": True,
                        "validators": [
                            {
                                "address": v["address"],
                                "operator_address": v["address"],
                                "voting_power": str(v["voting_power"]),
                            }
                            for v in live_vals
                        ],
                        "block_height": block_height,
                        "total": len(live_vals),
                        "message": "Validator set retrieved from live QIE directory",
                    }
                    if per_page == 100:
                        self._validator_set_cache = {"result": res, "fetched_at": now}
                    return res
            logger.debug(f"Unable to retrieve validator set: {e}")
            return {
                "success": False,
                "validators": [],
                "block_height": block_height,
                "total": 0,
                "message": f"Validator set unavailable: {e}",
            }

    def query_balance(self, address: str) -> Dict[str, Any]:
        """Query account balance from the blockchain (supports Cosmos qie1... and EVM 0x... addresses)."""
        try:
            if isinstance(address, str) and address.startswith(("0x", "0X")):
                return self.query_evm_balance(address)

            if self.uses_tendermint_rpc():
                query_result = self._rpc_call(
                    "abci_query",
                    {
                        "path": f"/custom/bank/balances/{address}",
                        "data": "",
                        "prove": False,
                    },
                    timeout=3,
                )
                if query_result:
                    response_data = query_result.get("response", {})
                    value = response_data.get("value", "") if isinstance(response_data, dict) else ""
                    if value:
                        logger.info(f"Balance query for {address}: {value}")
                        return {
                            "success": True,
                            "balance": value,
                            "denom": "aqie",
                            "message": "Balance retrieved successfully",
                        }

            rest_url = f"{QIE_COSMOS_REST_URL.rstrip('/')}/cosmos/bank/v1beta1/balances/{address}"
            try:
                resp = requests.get(rest_url, timeout=3)
                if resp.ok:
                    payload = resp.json()
                    balances = payload.get("balances") if isinstance(payload, dict) else None
                    if isinstance(balances, list):
                        for coin in balances:
                            if isinstance(coin, dict) and coin.get("denom") in ("aqie", "uqie"):
                                return {
                                    "success": True,
                                    "balance": str(coin.get("amount", "0")),
                                    "denom": coin["denom"],
                                    "message": "Balance retrieved via Cosmos REST",
                                }
                        return {
                            "success": True,
                            "balance": "0",
                            "denom": "aqie",
                            "message": "Account has zero balance",
                        }
            except Exception as rest_exc:
                logger.debug(f"Cosmos REST balance fallback failed: {rest_exc}")

            return {
                "success": False,
                "balance": "0",
                "denom": "aqie",
                "message": "Address not found or no balance",
            }
        except Exception as e:
            logger.error(f"Error querying balance: {e}")
            return {
                "success": False,
                "balance": "0",
                "denom": "aqie",
                "message": f"Error: {str(e)}",
            }

    def broadcast_transaction(self, tx_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Broadcast a signed transaction to the QIE network (Tendermint RPC or EVM raw hex)."""
        try:
            if isinstance(tx_dict, str) and tx_dict.startswith(("0x", "0X")):
                return self.broadcast_evm_transaction(tx_dict)
            if isinstance(tx_dict, dict) and isinstance(tx_dict.get("raw_tx"), str) and tx_dict["raw_tx"].startswith(("0x", "0X")):
                return self.broadcast_evm_transaction(tx_dict["raw_tx"])

            if isinstance(tx_dict, dict):
                tx_string = json.dumps(tx_dict)
            else:
                tx_string = str(tx_dict)

            broadcast_result = self._rpc_call(
                "broadcast_tx_sync",
                {"tx": tx_string},
            )

            if not broadcast_result:
                return {
                    "success": False,
                    "hash": "",
                    "code": -1,
                    "message": "Broadcast failed; no response from RPC",
                }

            code = broadcast_result.get("code", 0)
            hash_value = broadcast_result.get("hash", "")
            log_msg = broadcast_result.get("log", "")

            success = code == 0

            logger.info(f"Transaction broadcast {'successful' if success else 'failed'}: hash={hash_value}, code={code}")

            return {
                "success": success,
                "hash": hash_value,
                "code": code,
                "message": log_msg or ("Transaction accepted" if success else "Transaction rejected"),
            }
        except Exception as e:
            logger.error(f"Error broadcasting transaction: {e}")
            return {
                "success": False,
                "hash": "",
                "code": -1,
                "message": f"Error: {str(e)}",
            }

    def get_latest_block(self) -> Dict[str, Any]:
        """Get the latest block information."""
        try:
            block = self._rpc_call("block", {})

            if not block:
                return {
                    "found": False,
                    "message": "Failed to retrieve latest block",
                    "data": {},
                    "height": 0,
                }

            block_data = block.get("block", {})
            block_height = block_data.get("header", {}).get("height", "0")

            logger.info(f"Latest block height: {block_height}")

            return {
                "found": True,
                "message": "Latest block retrieved successfully",
                "data": block,
                "height": int(block_height) if block_height else 0,
            }
        except Exception as e:
            logger.error(f"Error getting latest block: {e}")
            return {
                "found": False,
                "message": f"Error: {str(e)}",
                "data": {},
                "height": 0,
            }

    def wait_for_sync(self, max_attempts: int = 60, interval: int = 5) -> Dict[str, Any]:
        """Wait for the node to sync with the network."""
        logger.info(f"Waiting for node to sync (max {max_attempts} attempts, {interval}s interval)")

        for attempt in range(max_attempts):
            health = self.check_node_health()

            if health["healthy"]:
                logger.info(f"Node synced after {attempt + 1} attempts")
                return {
                    "synced": True,
                    "message": "Node synced successfully",
                    "attempts": attempt + 1,
                    "height": health["height"],
                }

            if attempt < max_attempts - 1:
                logger.info(f"Sync attempt {attempt + 1}/{max_attempts}: height={health['height']}")
                time.sleep(interval)

        health = self.check_node_health()
        return {
            "synced": (None if health.get("sync_info", {}).get("catching_up") is None else health["healthy"]),
            "message": health["message"],
            "attempts": max_attempts,
            "height": health["height"],
        }
