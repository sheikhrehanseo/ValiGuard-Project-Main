"""
Shared pytest fixtures for the ValiGuard backend test suite.
"""

import os
import sys
from pathlib import Path

import pytest

# Always disable the background ingestion worker during pytest runs, even if
# VALIGUARD_INGESTION_WORKER=1 is present in .env or the parent shell, and
# isolate unit tests from live internet RPC URLs.
os.environ["VALIGUARD_INGESTION_WORKER"] = "0"
os.environ["QIE_RPC_URL"] = "http://localhost:26657"
os.environ["QIE_EVM_RPC_URL"] = "http://localhost:8545"

sys.path.insert(0, str(Path(__file__).parent))

collect_ignore = ["test_qie_node_manager.py"]


@pytest.fixture
def manager():
    """QIENodeManager instance for RPC tests."""
    from qie_node_manager import QIENodeManager
    return QIENodeManager()