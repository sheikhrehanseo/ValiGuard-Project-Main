"""End-to-end compliance tests mapped to ValiGuard_AI_Proposal.md clauses."""

from datetime import datetime, timedelta
import inspect
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))


def test_fr1_windows_orchestration_and_qie_v3_compatibility(tmp_path):
    """FR1 & NFR Compatibility: Windows remote/Docker orchestration & QIE V3 aqie config."""
    from qie_setup_manager import NodeConfig, QIESetupManager
    from qie_wallet_manager import QIEWalletManager

    cfg = NodeConfig(
        moniker="compliance-node",
        rpc_endpoint="https://rpc1mainnet.qie.digital",
        evm_rpc_endpoint="https://rpc1mainnet.qie.digital",
        qie_home=str(tmp_path / "qie_home"),
        seeds="seed@1.2.3.4:26656",
        persistent_peers="peer@5.6.7.8:26656",
    )
    mgr = QIESetupManager(cfg)

    assert cfg.chain_id == "qie_1990-1"
    assert mgr.resolve_target("auto") == "remote"
    assert mgr.system_info["cpu_cores"] >= 1
    assert mgr.get_resource_usage()["disk"]["total_gb"] > 0

    dockerfile = tmp_path / "Dockerfile.qie"
    compose = tmp_path / "docker-compose.qie.yml"
    assert mgr.generate_dockerfile(str(dockerfile))
    assert mgr.generate_docker_compose(str(compose))
    assert "/home/qie/.qieMainnetNode" in dockerfile.read_text(encoding="utf-8")
    assert "qie-data:/home/qie/.qieMainnetNode" in compose.read_text(encoding="utf-8")

    config_toml = tmp_path / "config.toml"
    config_toml.write_text('persistent_peers = ""\nseeds = ""\n', encoding="utf-8")
    app_toml = tmp_path / "app.toml"
    app_toml.write_text('minimum-gas-prices = ""\nenable = false\n', encoding="utf-8")
    mgr._update_config_toml(str(config_toml))
    mgr._update_app_toml(str(app_toml))
    assert 'seeds = "seed@1.2.3.4:26656"' in config_toml.read_text(encoding="utf-8")
    assert 'minimum-gas-prices = "10000000000aqie"' in app_toml.read_text(encoding="utf-8")

    with patch("qie_setup_manager.QIENodeManager") as mock_nm:
        mock_nm.return_value.wait_for_sync.return_value = {"synced": True, "height": 500}
        assert mgr.run_full_setup(target="remote", wait_for_sync=True) is True
        mock_nm.return_value.wait_for_sync.assert_called_once()

    assert inspect.signature(QIEWalletManager.get_balance).parameters["denom"].default == "aqie"
    assert QIEWalletManager._denom_scale("aqie") == 1e18
    assert QIEWalletManager._denom_scale("uqie") == 1e6

    with patch.dict(os.environ, {"QIED_BINARY": str(tmp_path / "missing_qied"), "QIE_HOME": str(tmp_path)}):
        wm = QIEWalletManager(use_rpc_fallback=True)
        with patch("qie_wallet_manager.QIENodeManager") as mock_wnm:
            mock_wnm.return_value.query_evm_balance.return_value = {
                "success": True,
                "balance_wei": 3 * 10**18,
                "balance_qie": 3.0,
            }
            bal = wm.get_balance("0x1111111111111111111111111111111111111111")
            assert bal["denom"] == "aqie"
            assert float(bal["amount_qie"]) == 3.0


def test_fr2_cross_chain_normalization_and_erc20_decode():
    """FR2: Pure normalization across EVM ERC-20 calldata and Cosmos IBC packets."""
    from ingestion.worker import normalize_transaction

    recipient = "0x" + "ab" * 20
    token_contract = "0x" + "cd" * 20
    # transfer(address,uint256) with 250 * 10**6 units
    amount_units = 250 * 10**6
    calldata = (
        "0xa9059cbb"
        + recipient[2:].rjust(64, "0")
        + hex(amount_units)[2:].rjust(64, "0")
    )
    evm_norm = normalize_transaction({
        "hash": "0xerc20norm",
        "from": "0x" + "12" * 20,
        "to": token_contract,
        "value": "0x0",
        "input": calldata,
        "chainId": "0x1",
        "blockNumber": "0x10",
    })
    assert evm_norm["source_chain"] == "Ethereum"
    assert evm_norm["destination_chain"] == "QIE"
    assert evm_norm["receiver"] == "0x" + ("0" * 24 + recipient[2:])[-40:]
    assert evm_norm["asset_address"] == token_contract.lower()
    assert evm_norm["asset_symbol"] == "ERC20"
    assert evm_norm["_raw_erc20_amount"] == amount_units
    assert evm_norm["value"] is None

    ibc_payload = {
        "hash": "0xibcnorm",
        "msgs": [{
            "@type": "/ibc.applications.transfer.v1.MsgTransfer",
            "sender": "qie1sender",
            "receiver": "cosmos1receiver",
            "source_channel": "channel-0",
            "token": {"amount": "1500000", "denom": "uqie"},
        }],
    }
    ibc_norm = normalize_transaction({
        "_raw_entry": json.dumps(ibc_payload),
    })
    assert ibc_norm["tx_hash"] == "0xibcnorm"
    assert ibc_norm["sender"] == "qie1sender"
    assert ibc_norm["receiver"] == "cosmos1receiver"
    assert pytest.approx(ibc_norm["value"], rel=1e-6) == 1.5
    assert "QIE" in ibc_norm["source_chain"]


def test_fr3_temporal_3am_reasoning_watchlist_and_cold_start_guard():
    """FR3: 3 AM temporal reasoning, flagged watchlist elevation, and cold-start guard."""
    from ml.anomaly_model import AnomalyModel
    from ml.watchlist import WalletWatchlist

    watchlist = WalletWatchlist(initial_addresses=["0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef"])
    model = AnomalyModel(model_dir=str(BACKEND_DIR / "ml" / "models"), watchlist=watchlist)
    assert model.is_loaded()

    base_ts = datetime(2026, 9, 1, 14, 0, 0)
    # Feed tiny 0.001 QIE warmup (<5 entries) then test 0.01 QIE does not false-Critical
    for i in range(3):
        model.score(SimpleNamespace(
            tx_hash=f"0xwarm{i}",
            sender=f"0xwarm{i}",
            receiver="0xnormaldst",
            value=0.001,
            timestamp=base_ts + timedelta(minutes=i),
            asset_symbol="MINI",
        ))
    micro_res = model.score(SimpleNamespace(
        tx_hash="0xwarm4",
        sender="0xwarm4",
        receiver="0xnormaldst",
        value=0.01,
        timestamp=base_ts + timedelta(minutes=4),
        asset_symbol="MINI",
    ))
    assert (micro_res["risk_score"] or 0.0) < 80.0

    # Seed normal QIE baseline (>=5 values) then test 3 AM volume spike reasoning
    for i in range(6):
        model.score(SimpleNamespace(
            tx_hash=f"0xseed{i}",
            sender=f"0xsender{i}",
            receiver="0xvault",
            value=100.0,
            timestamp=base_ts + timedelta(minutes=i),
            asset_symbol="QIE",
        ))
    spike_3am = model.score(SimpleNamespace(
        tx_hash="0xspike3am",
        sender="0xattacker",
        receiver="0xvault",
        value=50000.0,
        timestamp=datetime(2026, 9, 2, 3, 15, 0),
        asset_symbol="QIE",
    ))
    assert spike_3am["risk_score"] >= 80.0
    assert "off-hours activity (early morning)" in spike_3am["reason"]
    assert len(spike_3am["reason"].split("; ")) <= 3

    # Flagged wallet guarantees >=85 Critical score
    flagged_res = model.score(SimpleNamespace(
        tx_hash="0xflagged1",
        sender="0xdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef",
        receiver="0xvault",
        value=5.0,
        timestamp=datetime(2026, 9, 2, 13, 0, 0),
        asset_symbol="QIE",
    ))
    assert flagged_res["risk_score"] >= 85.0
    assert flagged_res["severity"] == "critical"
    assert flagged_res["flagged_wallet_match"] is True


def test_nfr_latency_and_swappable_ml_detector():
    """NFR Latency (<100ms) & NFR Modularity (pluggable BaseAnomalyDetector)."""
    from ml.anomaly_model import AnomalyModel
    from ml.base_detector import BaseAnomalyDetector, get_registered_detectors, register_detector

    class DummyLinearDetector(BaseAnomalyDetector):
        def __init__(self, model_dir: str = ""):
            self._loaded = True

        @property
        def model_version(self) -> str:
            return "dummy-linear-1.0"

        def load(self) -> bool:
            return True

        def is_loaded(self) -> bool:
            return self._loaded

        def predict_raw(self, features, context=None):
            return {
                "prediction": -1,
                "decision_score": -0.25,
                "risk_score": 72.0,
                "confidence": 88,
            }

        def get_metadata(self):
            return {"normalization_percentile": 95.0}

    register_detector("dummy_linear", DummyLinearDetector)
    assert "dummy_linear" in get_registered_detectors()
    swapped = AnomalyModel(detector_name="dummy_linear")
    assert swapped.is_loaded()
    assert swapped.get_model_info()["detector_type"] == "DummyLinearDetector"

    prod_model = AnomalyModel(model_dir=str(BACKEND_DIR / "ml" / "models"))
    start = time.perf_counter()
    res = prod_model.score(SimpleNamespace(
        tx_hash="0xperf1",
        sender="0xperf",
        receiver="0xpool",
        value=250.0,
        timestamp=datetime(2026, 9, 2, 11, 0, 0),
    ))
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    assert not res.get("model_unavailable")
    assert res["risk_score"] is not None
    assert elapsed_ms < 100.0
    assert res["inference_latency_ms"] < 100.0


def test_fr4_and_fr6_alert_tiers_socket_webhook_and_audit_history(tmp_path, monkeypatch):
    """FR4 & FR6: Strict 3-tier alerts, new_alert WS event, PostgreSQL URL normalization, and audit queries."""
    import app as app_module
    from auth.jwt_auth import create_token
    from database.db import DatabaseConfig, DatabaseManager
    from database.models import Transaction

    pg_cfg = DatabaseConfig("postgresql://valiguard:secret@localhost:5432/valiguard")
    assert pg_cfg.db_url.startswith("postgresql+psycopg://")

    db_path = tmp_path / "compliance.db"
    database = DatabaseManager(DatabaseConfig(f"sqlite:///{db_path}"))
    database.init_db()
    try:
        monkeypatch.setattr(app_module, "db_manager", database)
        monkeypatch.setattr(app_module, "ingestion_worker", None)

        emitted_alerts = []
        webhook_calls = []
        monkeypatch.setattr(app_module.socket_manager, "emit_alert", lambda payload: emitted_alerts.append(payload))
        monkeypatch.setattr(app_module, "_dispatch_webhook", lambda payload: webhook_calls.append(payload))

        client = app_module.app.test_client()
        client.environ_base["HTTP_AUTHORIZATION"] = "Bearer " + create_token("0x" + "2" * 40)

        # Low-tier manual alert is rejected
        bad_resp = client.post(
            "/api/v1/bridge/alert",
            json={"transaction_hash": "0xlowreject", "severity": "low", "reason": "should reject"},
        )
        assert bad_resp.status_code == 400

        # High-tier alert succeeds with bridge_id=None and triggers WS emit_alert + webhook
        ok_resp = client.post(
            "/api/v1/bridge/alert",
            json={"transaction_hash": "0xhighmanual", "severity": "high", "reason": "Manual high risk escalation"},
        )
        assert ok_resp.status_code == 200
        assert len(emitted_alerts) == 1
        assert emitted_alerts[0]["severity"] == "high"
        assert len(webhook_calls) == 1
        assert webhook_calls[0]["transaction_hash"] == "0xhighmanual"

        with database.get_session() as session:
            manual_tx = session.query(Transaction).filter_by(tx_hash="0xhighmanual").one()
            assert manual_tx.bridge_id is None

        # Also score a critical transaction via /api/v1/bridge/anomaly-score
        score_resp = client.post(
            "/api/v1/bridge/anomaly-score",
            json={
                "transaction_hash": "0xauditscore1",
                "amount": 500000.0,
                "sender": "0xsender99",
                "receiver": "0xreceiver99",
            },
        )
        assert score_resp.status_code == 200

        # Invalid limit returns HTTP 400
        assert client.get("/api/v1/bridge/history?limit=abc").status_code == 400

        # Filtered audit query includes reasoning and model_confidence
        hist_resp = client.get("/api/v1/bridge/history?tx_hash=0xauditscore1")
        assert hist_resp.status_code == 200
        txs = hist_resp.get_json()["data"]["transactions"]
        assert len(txs) == 1
        assert txs[0]["sender"] == "0xsender99"
        assert "reason" in txs[0] and txs[0]["reason"]
        assert "model_confidence" in txs[0]

        alerts_resp = client.get("/api/v1/alerts?severity=high")
        assert alerts_resp.status_code == 200
        alerts = alerts_resp.get_json()["data"]["alerts"]
        assert len(alerts) == 1
        assert alerts[0]["tx_hash"] == "0xhighmanual"
        assert "value" in alerts[0] and "asset_symbol" in alerts[0]
    finally:
        database.engine.dispose()


def test_fr5_dashboard_and_packaging_contracts():
    """FR5 & NFR Usability: Dashboard single-pane UI cues, Nginx proxy config, and pinned dependencies."""
    page_js = (ROOT_DIR / "new_frontend" / "src" / "app" / "page.js").read_text(encoding="utf-8")
    assert "bg-emerald-500/10" in page_js
    assert "Security alerts" in page_js
    assert "Validator voting power" in page_js
    assert "Settled bridge liquidity" in page_js
    panels_js = (ROOT_DIR / "new_frontend" / "src" / "components" / "TelemetryPanels.js").read_text(encoding="utf-8")
    assert "Network QIE" in panels_js and "Bridge QIE" in panels_js
    assert "w-[70%]" not in page_js

    wallet_js = (ROOT_DIR / "new_frontend" / "src" / "components" / "WalletConnect.js").read_text(encoding="utf-8")
    assert 'setBalance("1000.00")' in wallet_js

    prod_conf = (ROOT_DIR / "nginx" / "valiguard.prod.conf").read_text(encoding="utf-8")
    assert "proxy_pass http://localhost:3001;" in prod_conf
    assert "PATCH" in prod_conf

    reqs = (ROOT_DIR / "requirements.txt").read_text(encoding="utf-8")
    assert "tensorflow" not in reqs
    assert "joblib==1.6.0" in reqs
    assert "eth-account==0.11.3" in reqs
    assert "psycopg==3.1.17" in reqs
