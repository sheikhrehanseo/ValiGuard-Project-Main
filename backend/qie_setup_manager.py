#!/usr/bin/env python3
"""
qie_setup_manager.py
QIE Node Setup and Configuration Manager

Complete setup automation for QIE validator nodes including:
- System requirements validation
- Binary download and installation
- Node configuration
- Genesis initialization
- Docker auto-initializing container support
- Monitoring and health checks

Reference: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/2.-install-qie-node
"""

import json
import logging
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import psutil
import requests

try:
    from qie_node_manager import QIENodeManager
except ImportError:
    from backend.qie_node_manager import QIENodeManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('qie_setup_manager')


@dataclass
class SystemRequirements:
    """System requirements for QIE node"""
    min_cpu_cores: int = 2
    min_ram_gb: int = 4
    min_disk_gb: int = 100
    supported_os: List[str] = None

    def __post_init__(self):
        if self.supported_os is None:
            self.supported_os = ['Linux', 'Darwin', 'Windows']


@dataclass
class NodeConfig:
    """QIE Node configuration"""
    moniker: str = field(default_factory=lambda: os.getenv("QIE_MONIKER", "valiguard-ai-validator"))
    chain_id: str = field(default_factory=lambda: os.getenv("QIE_CHAIN_ID", "qie_1990-1"))

    # Network ports
    rpc_port: int = 26657
    p2p_port: int = 26656
    grpc_port: int = 9090
    api_port: int = 1317

    # Endpoints
    rpc_endpoint: str = field(default_factory=lambda: os.getenv("QIE_RPC_URL", "http://localhost:26657"))
    api_endpoint: str = field(default_factory=lambda: os.getenv("QIE_COSMOS_REST_URL", "http://localhost:1317"))
    evm_rpc_endpoint: str = field(default_factory=lambda: os.getenv("QIE_EVM_RPC_URL", "http://localhost:8545"))

    # Directories
    qie_home: str = None
    config_dir: str = None
    data_dir: str = None
    logs_dir: str = None

    # Binary paths
    qied_binary: str = None

    # Network settings
    enable_cors: bool = True
    log_level: str = "info"
    minimum_gas_prices: str = "10000000000aqie"

    # Peers, seeds and genesis
    persistent_peers: str = field(default_factory=lambda: os.getenv("QIE_PERSISTENT_PEERS", ""))
    seeds: str = field(default_factory=lambda: os.getenv("QIE_SEEDS", ""))
    genesis_url: str = field(default_factory=lambda: os.getenv("QIE_GENESIS_URL", ""))

    def __post_init__(self):
        if self.qie_home is None:
            self.qie_home = os.path.expanduser(os.getenv("QIE_HOME", "~/.qieMainnetNode"))
        else:
            self.qie_home = os.path.expanduser(self.qie_home)
        if self.config_dir is None:
            self.config_dir = os.path.join(self.qie_home, 'config')
        if self.data_dir is None:
            self.data_dir = os.path.join(self.qie_home, 'data')
        if self.logs_dir is None:
            self.logs_dir = os.path.join(self.qie_home, 'logs')
        if self.qied_binary is None:
            self.qied_binary = os.path.expanduser(os.getenv("QIED_BINARY", "~/.qie/qied"))


class QIESetupManager:
    """Manager for QIE node setup and configuration"""

    def __init__(self, config: Optional[NodeConfig] = None):
        self.config = config or NodeConfig()
        self.requirements = SystemRequirements()
        self.system_info = self._get_system_info()
        self.last_setup_report: Dict[str, Any] = {}

    @staticmethod
    def _is_local_url(url: Optional[str]) -> bool:
        """Return True when a URL targets a loopback host."""
        if not url:
            return False
        hostname = (urlparse(url).hostname or "").lower()
        return hostname in {"localhost", "127.0.0.1", "::1"}

    def _local_node_endpoints(self) -> Tuple[str, str]:
        """Resolve loopback Tendermint & EVM RPC endpoints for a self-hosted node."""
        local_rpc = (
            self.config.rpc_endpoint
            if self._is_local_url(self.config.rpc_endpoint)
            else f"http://127.0.0.1:{self.config.rpc_port}"
        )
        local_evm = (
            self.config.evm_rpc_endpoint
            if self._is_local_url(self.config.evm_rpc_endpoint)
            else "http://127.0.0.1:8545"
        )
        return local_rpc, local_evm

    def _get_disk_target(self) -> str:
        """Resolve an existing drive or mount path for psutil.disk_usage()."""
        candidate = os.path.abspath(self.config.qie_home or os.getcwd())
        while candidate and not os.path.exists(candidate):
            parent = os.path.dirname(candidate)
            if parent == candidate:
                break
            candidate = parent
        if platform.system() == 'Windows':
            drive = Path(candidate or os.getcwd()).drive
            return f"{drive}\\" if drive else os.getcwd()
        return candidate if os.path.exists(candidate) else '/'

    def _get_system_info(self) -> Dict[str, Any]:
        """Get current system information"""
        disk = psutil.disk_usage(self._get_disk_target())
        return {
            'os': platform.system(),
            'os_version': platform.version(),
            'machine': platform.machine(),
            'cpu_cores': psutil.cpu_count(logical=False) or psutil.cpu_count() or 1,
            'total_ram_gb': round(psutil.virtual_memory().total / (1024**3), 2),
            'available_ram_gb': round(psutil.virtual_memory().available / (1024**3), 2),
            'total_disk_gb': round(disk.total / (1024**3), 2),
            'free_disk_gb': round(disk.free / (1024**3), 2),
            'python_version': sys.version.split()[0],
        }

    def validate_system_requirements(self) -> Tuple[bool, List[str]]:
        """Validate system meets minimum requirements."""
        issues = []

        if self.system_info['os'] not in self.requirements.supported_os:
            issues.append(f"❌ Unsupported OS: {self.system_info['os']}")

        if self.system_info['cpu_cores'] < self.requirements.min_cpu_cores:
            issues.append(
                f"❌ Insufficient CPU cores: {self.system_info['cpu_cores']} "
                f"(minimum: {self.requirements.min_cpu_cores})"
            )

        if self.system_info['total_ram_gb'] < self.requirements.min_ram_gb:
            issues.append(
                f"❌ Insufficient RAM: {self.system_info['total_ram_gb']}GB "
                f"(minimum: {self.requirements.min_ram_gb}GB)"
            )

        if self.system_info['free_disk_gb'] < self.requirements.min_disk_gb:
            issues.append(
                f"❌ Insufficient disk space: {self.system_info['free_disk_gb']}GB "
                f"(minimum: {self.requirements.min_disk_gb}GB)"
            )

        is_valid = len(issues) == 0

        if is_valid:
            logger.info("✅ System requirements validated successfully")
            self._print_system_info()
        else:
            logger.error("❌ System requirements validation failed")
            for issue in issues:
                logger.error(issue)

        return is_valid, issues

    def _print_system_info(self):
        """Print system information"""
        print("\n" + "=" * 60)
        print("📊 System Information")
        print("=" * 60)
        print(f"OS:              {self.system_info['os']} ({self.system_info['machine']})")
        print(f"CPU Cores:       {self.system_info['cpu_cores']}")
        print(f"Total RAM:       {self.system_info['total_ram_gb']} GB")
        print(f"Available RAM:   {self.system_info['available_ram_gb']} GB")
        print(f"Total Disk:      {self.system_info['total_disk_gb']} GB")
        print(f"Free Disk:       {self.system_info['free_disk_gb']} GB")
        print(f"Python:          {self.system_info['python_version']}")
        print("=" * 60 + "\n")

    def download_qie_binary(self, force: bool = False) -> bool:
        """Download QIE binary from official repository."""
        try:
            qie_dir = os.path.dirname(self.config.qied_binary)

            if os.path.exists(self.config.qied_binary) and not force:
                logger.info(f"✅ QIE binary already exists at {self.config.qied_binary}")
                return True

            os.makedirs(qie_dir, exist_ok=True)
            os_type = self.system_info['os']

            release_tag = os.getenv("QIE_RELEASE_TAG", "QIE-Mainnet-V6")
            download_url = (
                f"https://github.com/qieadmin/qiev3-mainnet/"
                f"releases/download/{release_tag}/qied"
            )

            if os_type != 'Linux':
                logger.error(
                    f"❌ QIE node binaries are Linux-only (no release asset for {os_type}). "
                    "Run the node via Docker, WSL, or a Linux host — see https://docs.qie.digital"
                )
                return False

            if not self._verify_release_asset(download_url):
                return False

            logger.info(f"📥 Downloading QIE binary from {download_url}...")

            response = requests.get(download_url, stream=True, timeout=300)
            response.raise_for_status()

            with open(self.config.qied_binary, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            if not self._validate_binary_file(self.config.qied_binary):
                os.remove(self.config.qied_binary)
                logger.error("❌ Downloaded file is not a valid qied binary")
                return False

            if os_type in ['Linux', 'Darwin']:
                os.chmod(self.config.qied_binary, 0o755)

            logger.info(f"✅ QIE binary downloaded to {self.config.qied_binary}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to download QIE binary: {e}")
            return False

    def _verify_release_asset(self, download_url: str) -> bool:
        """Check the release asset exists via a lightweight HEAD request."""
        try:
            response = requests.head(
                download_url, allow_redirects=True, timeout=30
            )
            if response.status_code == 200:
                return True
            logger.error(
                f"❌ Release asset not found ({response.status_code}): {download_url}. "
                "Check https://github.com/qieadmin/qiev3-mainnet/releases "
                "and set QIE_RELEASE_TAG if needed."
            )
            return False
        except requests.RequestException as e:
            logger.error(f"❌ Could not reach GitHub releases: {e}")
            return False

    def _validate_binary_file(self, path: str) -> bool:
        """Validate the downloaded qied file is a real ELF binary."""
        try:
            min_size = 10 * 1024 * 1024
            if os.path.getsize(path) < min_size:
                logger.error(f"❌ Downloaded file too small to be qied ({os.path.getsize(path)} bytes)")
                return False
            with open(path, 'rb') as f:
                magic = f.read(4)
            if magic != b'\x7fELF':
                logger.error("❌ Downloaded file is not an ELF binary (wrong file or error page)")
                return False
            return True
        except OSError as e:
            logger.error(f"❌ Could not validate downloaded binary: {e}")
            return False

    def install_qie_node(self) -> bool:
        """Install and setup QIE node."""
        try:
            logger.info("🚀 Installing QIE node...")

            if not os.path.exists(self.config.qied_binary):
                logger.error(f"❌ QIE binary not found at {self.config.qied_binary}")
                return False

            result = subprocess.run(
                [self.config.qied_binary, 'version'],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode != 0:
                logger.error("❌ QIE binary validation failed")
                return False

            version = result.stdout.strip()
            logger.info(f"✅ QIE binary validated: {version}")

            for directory in [
                self.config.qie_home,
                self.config.config_dir,
                self.config.data_dir,
                self.config.logs_dir,
            ]:
                os.makedirs(directory, exist_ok=True)
                logger.info(f"📁 Created directory: {directory}")

            logger.info("✅ QIE node installation completed")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to install QIE node: {e}")
            return False

    def create_node_config(self) -> bool:
        """Generate node configuration file."""
        try:
            logger.info("⚙️  Creating node configuration...")

            config_file = os.path.join(self.config.config_dir, 'config.toml')
            app_config_file = os.path.join(self.config.config_dir, 'app.toml')

            if os.path.exists(config_file):
                logger.info(f"✅ Configuration already exists at {config_file}")
                return True

            result = subprocess.run(
                [
                    self.config.qied_binary,
                    'init',
                    self.config.moniker,
                    '--chain-id', self.config.chain_id,
                    '--home', self.config.qie_home,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode != 0:
                logger.error(f"❌ Node initialization failed: {result.stderr}")
                return False

            logger.info(f"✅ Node initialized with moniker: {self.config.moniker}")

            self._update_config_toml(config_file)
            self._update_app_toml(app_config_file)

            logger.info("✅ Node configuration created successfully")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to create node configuration: {e}")
            return False

    def _update_config_toml(self, config_file: str):
        """Update config.toml with custom settings"""
        try:
            with open(config_file, 'r') as f:
                config_content = f.read()

            config_content = config_content.replace(
                'laddr = "tcp://127.0.0.1:26657"',
                f'laddr = "tcp://0.0.0.0:{self.config.rpc_port}"'
            )

            config_content = config_content.replace(
                'laddr = "tcp://0.0.0.0:26656"',
                f'laddr = "tcp://0.0.0.0:{self.config.p2p_port}"'
            )

            if self.config.enable_cors:
                config_content = config_content.replace(
                    'cors_allowed_origins = []',
                    'cors_allowed_origins = ["*"]'
                )

            config_content = config_content.replace(
                'log_level = "info"',
                f'log_level = "{self.config.log_level}"'
            )

            if self.config.persistent_peers:
                if 'persistent_peers = ""' in config_content:
                    config_content = config_content.replace(
                        'persistent_peers = ""',
                        f'persistent_peers = "{self.config.persistent_peers}"'
                    )
                else:
                    config_content = re.sub(
                        r'^(persistent_peers\s*=\s*)"[^"]*"',
                        f'\\1"{self.config.persistent_peers}"',
                        config_content,
                        count=1,
                        flags=re.MULTILINE,
                    )

            if self.config.seeds:
                if 'seeds = ""' in config_content:
                    config_content = config_content.replace(
                        'seeds = ""',
                        f'seeds = "{self.config.seeds}"'
                    )
                else:
                    config_content = re.sub(
                        r'^(seeds\s*=\s*)"[^"]*"',
                        f'\\1"{self.config.seeds}"',
                        config_content,
                        count=1,
                        flags=re.MULTILINE,
                    )

            with open(config_file, 'w') as f:
                f.write(config_content)

            logger.info("✅ config.toml updated")

        except Exception as e:
            logger.warning(f"⚠️  Failed to update config.toml: {e}")

    def _update_app_toml(self, app_config_file: str):
        """Update app.toml with custom settings"""
        try:
            with open(app_config_file, 'r') as f:
                config_content = f.read()

            config_content = config_content.replace(
                'enable = false',
                'enable = true',
                1
            )

            config_content = config_content.replace(
                'address = "tcp://0.0.0.0:1317"',
                f'address = "tcp://0.0.0.0:{self.config.api_port}"'
            )

            config_content = config_content.replace(
                'address = "0.0.0.0:9090"',
                f'address = "0.0.0.0:{self.config.grpc_port}"'
            )

            if self.config.minimum_gas_prices:
                if 'minimum-gas-prices = ""' in config_content:
                    config_content = config_content.replace(
                        'minimum-gas-prices = ""',
                        f'minimum-gas-prices = "{self.config.minimum_gas_prices}"',
                        1,
                    )
                else:
                    config_content = re.sub(
                        r'^(minimum-gas-prices\s*=\s*)"[^"]*"',
                        f'\\1"{self.config.minimum_gas_prices}"',
                        config_content,
                        count=1,
                        flags=re.MULTILINE,
                    )

            with open(app_config_file, 'w') as f:
                f.write(config_content)

            logger.info("✅ app.toml updated")

        except Exception as e:
            logger.warning(f"⚠️  Failed to update app.toml: {e}")

    def initialize_genesis(self, genesis_url: Optional[str] = None) -> bool:
        """Initialize genesis file."""
        try:
            logger.info("🌍 Initializing genesis file...")

            genesis_file = os.path.join(self.config.config_dir, 'genesis.json')
            effective_genesis_url = (
                genesis_url
                or self.config.genesis_url
                or os.getenv("QIE_GENESIS_URL", "").strip()
            )

            if effective_genesis_url:
                logger.info(f"📥 Downloading genesis from {effective_genesis_url}...")
                response = requests.get(effective_genesis_url, timeout=60)
                response.raise_for_status()

                with open(genesis_file, 'w') as f:
                    f.write(response.text)

                logger.info(f"✅ Genesis file downloaded to {genesis_file}")
            else:
                if os.path.exists(genesis_file):
                    logger.info(f"✅ Genesis file exists at {genesis_file}")
                else:
                    logger.warning("⚠️  Genesis file not found, using default")

            with open(genesis_file, 'r') as f:
                genesis_data = json.load(f)
                chain_id = genesis_data.get('chain_id', '')
                logger.info(f"✅ Genesis validated - Chain ID: {chain_id}")

            return True

        except Exception as e:
            logger.error(f"❌ Failed to initialize genesis: {e}")
            return False

    def validate_node_binary(self) -> bool:
        """Validate QIE node binary."""
        try:
            if not os.path.exists(self.config.qied_binary):
                logger.error(f"❌ Binary not found: {self.config.qied_binary}")
                return False

            result = subprocess.run(
                [self.config.qied_binary, 'version'],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode == 0:
                version = result.stdout.strip()
                logger.info(f"✅ Binary validated: {version}")
                return True
            else:
                logger.error(f"❌ Binary validation failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"❌ Binary validation error: {e}")
            return False

    def check_configuration_syntax(self) -> bool:
        """Check configuration file syntax."""
        try:
            config_file = os.path.join(self.config.config_dir, 'config.toml')
            app_config_file = os.path.join(self.config.config_dir, 'app.toml')
            genesis_file = os.path.join(self.config.config_dir, 'genesis.json')

            issues = []

            if not os.path.exists(config_file):
                issues.append(f"❌ config.toml not found at {config_file}")
            else:
                logger.info("✅ config.toml exists")

            if not os.path.exists(app_config_file):
                issues.append(f"❌ app.toml not found at {app_config_file}")
            else:
                logger.info("✅ app.toml exists")

            if not os.path.exists(genesis_file):
                issues.append(f"❌ genesis.json not found at {genesis_file}")
            else:
                try:
                    with open(genesis_file, 'r') as f:
                        json.load(f)
                    logger.info("✅ genesis.json valid JSON")
                except json.JSONDecodeError as e:
                    issues.append(f"❌ genesis.json invalid: {e}")

            if issues:
                for issue in issues:
                    logger.error(issue)
                return False

            logger.info("✅ Configuration syntax validated")
            return True

        except Exception as e:
            logger.error(f"❌ Configuration validation error: {e}")
            return False

    def initialize_node_state(self) -> bool:
        """Initialize node state (unsafe-reset-all)."""
        try:
            logger.info("🔄 Initializing node state...")

            result = subprocess.run(
                [
                    self.config.qied_binary,
                    'tendermint',
                    'unsafe-reset-all',
                    '--home', self.config.qie_home,
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result.returncode == 0:
                logger.info("✅ Node state initialized")
                return True
            else:
                logger.error(f"❌ Node state initialization failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"❌ Node state initialization error: {e}")
            return False

    def print_setup_summary(self):
        """Print setup summary and next steps"""
        print("\n" + "=" * 60)
        print("🎉 QIE Node Setup Summary")
        print("=" * 60)
        print(f"Moniker:         {self.config.moniker}")
        print(f"Chain ID:        {self.config.chain_id}")
        print(f"Home Directory:  {self.config.qie_home}")
        print(f"Binary:          {self.config.qied_binary}")
        print(f"RPC Endpoint:    {self.config.rpc_endpoint}")
        print(f"API Endpoint:    {self.config.api_endpoint}")
        print(f"P2P Port:        {self.config.p2p_port}")
        print(f"gRPC Port:       {self.config.grpc_port}")
        print("=" * 60)
        print("\n📋 Next Steps:")
        print("1. Start the node:")
        print(f"   {self.config.qied_binary} start --home {self.config.qie_home}")
        print("\n2. Create a wallet:")
        print(f"   {self.config.qied_binary} keys add validator --home {self.config.qie_home}")
        print("\n3. Get coins:")
        print("   Visit: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/7.-get-some-qie-coins")
        print("\n4. Register as validator:")
        print("   See: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/8.-register-your-validator")
        print("=" * 60 + "\n")

    def generate_dockerfile(self, output_path: Optional[str] = None) -> bool:
        """
        Generate Dockerfile for QIE node with an auto-initializing entrypoint
        so a fresh container initializes node config, applies genesis/peers/gas
        settings, and starts cleanly without pre-existing host files.
        """
        try:
            if output_path is None:
                output_path = os.path.join(os.getcwd(), 'Dockerfile.qie')

            container_home = "/home/qie/.qieMainnetNode"
            release_tag = os.getenv("QIE_RELEASE_TAG", "QIE-Mainnet-V6")

            dockerfile_content = f"""# QIE Node Dockerfile (Auto-Initializing)
FROM ubuntu:22.04

ARG QIE_RELEASE_TAG={release_tag}

# Install dependencies
RUN apt-get update && apt-get install -y \\
    curl \\
    jq \\
    wget \\
    ca-certificates \\
    && rm -rf /var/lib/apt/lists/*

# Create qie user
RUN useradd -m -s /bin/bash qie

# Download official Linux qied binary
RUN curl -fsSL "https://github.com/qieadmin/qiev3-mainnet/releases/download/${{QIE_RELEASE_TAG}}/qied" -o /usr/local/bin/qied \\
    && chmod +x /usr/local/bin/qied

# Create auto-initializing entrypoint script
RUN cat <<'EOF' > /usr/local/bin/qie-entrypoint.sh
#!/usr/bin/env bash
set -euo pipefail

QIE_HOME="${{QIE_HOME:-{container_home}}}"
MONIKER="${{MONIKER:-{self.config.moniker}}}"
CHAIN_ID="${{CHAIN_ID:-{self.config.chain_id}}}"

mkdir -p "$QIE_HOME/config" "$QIE_HOME/data" "$QIE_HOME/logs"

if [ ! -f "$QIE_HOME/config/config.toml" ]; then
    echo "[*] Initializing fresh QIE node home at $QIE_HOME (chain: $CHAIN_ID)"
    qied init "$MONIKER" --chain-id "$CHAIN_ID" --home "$QIE_HOME"
fi

if [ -n "${{QIE_GENESIS_URL:-}}" ]; then
    echo "[*] Fetching genesis.json from $QIE_GENESIS_URL"
    curl -fsSL "$QIE_GENESIS_URL" -o "$QIE_HOME/config/genesis.json"
fi

sed -i 's|laddr = "tcp://127.0.0.1:26657"|laddr = "tcp://0.0.0.0:{self.config.rpc_port}"|g' "$QIE_HOME/config/config.toml" || true
sed -i 's|cors_allowed_origins = \\[\\]|cors_allowed_origins = ["*"]|g' "$QIE_HOME/config/config.toml" || true
sed -i 's|minimum-gas-prices = ""|minimum-gas-prices = "{self.config.minimum_gas_prices}"|g' "$QIE_HOME/config/app.toml" || true

if [ -n "${{QIE_SEEDS:-}}" ]; then
    sed -i "s|seeds = \\"[^\\"]*\\"|seeds = \\"${{QIE_SEEDS}}\\"|g" "$QIE_HOME/config/config.toml" || true
fi
if [ -n "${{QIE_PERSISTENT_PEERS:-}}" ]; then
    sed -i "s|persistent_peers = \\"[^\\"]*\\"|persistent_peers = \\"${{QIE_PERSISTENT_PEERS}}\\"|g" "$QIE_HOME/config/config.toml" || true
fi

exec qied start --home "$QIE_HOME"
EOF
RUN chmod +x /usr/local/bin/qie-entrypoint.sh

WORKDIR /home/qie
USER qie

RUN mkdir -p {container_home}/config \\
    {container_home}/data \\
    {container_home}/logs

EXPOSE {self.config.rpc_port} {self.config.p2p_port} {self.config.grpc_port} {self.config.api_port}

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \\
    CMD curl -f http://localhost:{self.config.rpc_port}/status || exit 1

ENTRYPOINT ["/usr/local/bin/qie-entrypoint.sh"]
"""

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(dockerfile_content)

            logger.info(f"✅ Dockerfile generated: {output_path}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to generate Dockerfile: {e}")
            return False

    def generate_docker_compose(self, output_path: Optional[str] = None) -> bool:
        """Generate docker-compose.yml for QIE node."""
        try:
            if output_path is None:
                output_path = os.path.join(os.getcwd(), 'docker-compose.qie.yml')

            container_home = "/home/qie/.qieMainnetNode"
            container_config = f"{container_home}/config"
            container_logs = f"{container_home}/logs"

            compose_content = f"""version: '3.8'

services:
  qie-node:
    build:
      context: .
      dockerfile: Dockerfile.qie
    container_name: {self.config.moniker}
    ports:
      - "{self.config.rpc_port}:{self.config.rpc_port}"
      - "{self.config.p2p_port}:{self.config.p2p_port}"
      - "{self.config.grpc_port}:{self.config.grpc_port}"
      - "{self.config.api_port}:{self.config.api_port}"
    volumes:
      - qie-data:{container_home}
      - ./config:{container_config}
      - ./logs:{container_logs}
    environment:
      - CHAIN_ID={self.config.chain_id}
      - MONIKER={self.config.moniker}
      - QIE_HOME={container_home}
      - QIE_GENESIS_URL={self.config.genesis_url}
      - QIE_SEEDS={self.config.seeds}
      - QIE_PERSISTENT_PEERS={self.config.persistent_peers}
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:{self.config.rpc_port}/status"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

volumes:
  qie-data:
    driver: local
"""

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(compose_content)

            logger.info(f"✅ Docker Compose file generated: {output_path}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to generate docker-compose.yml: {e}")
            return False

    def _build_node_manager(
        self,
        rpc_url: Optional[str] = None,
        evm_rpc_url: Optional[str] = None,
    ) -> QIENodeManager:
        """Construct a QIENodeManager using explicit or configured NodeConfig endpoints."""
        return QIENodeManager(
            rpc_url=rpc_url or self.config.rpc_endpoint,
            evm_rpc_url=evm_rpc_url or self.config.evm_rpc_endpoint,
            chain_id=self.config.chain_id,
            moniker=self.config.moniker,
            qie_home=self.config.qie_home,
            qied_binary=self.config.qied_binary,
        )

    def get_node_status(self) -> Dict[str, Any]:
        """Get node status (prefers local qied binary if present, falls back to RPC)."""
        try:
            if os.path.exists(self.config.qied_binary):
                result = subprocess.run(
                    [self.config.qied_binary, 'status', '--home', self.config.qie_home],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if result.returncode == 0:
                    status = json.loads(result.stdout)
                    return {
                        'status': 'running',
                        'source': 'qied',
                        'data': status,
                    }

            node_mgr = self._build_node_manager()
            health = node_mgr.check_node_health()
            if health.get('healthy') or health.get('height', 0) > 0:
                return {
                    'status': 'running',
                    'source': 'rpc',
                    'data': health,
                }
            return {
                'status': 'stopped',
                'source': 'rpc',
                'error': health.get('message', 'Node not responding'),
            }
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
            }

    def check_sync_progress(self) -> Dict[str, Any]:
        """Check block synchronization progress (Tendermint /status with EVM RPC fallback)."""
        try:
            response = requests.get(
                f"{self.config.rpc_endpoint.rstrip('/')}/status",
                timeout=10,
            )
            response.raise_for_status()

            data = response.json()
            sync_info = data.get('result', {}).get('sync_info', {})
            if sync_info:
                catching_up = sync_info.get('catching_up')
                return {
                    'catching_up': catching_up,
                    'latest_block_height': sync_info.get('latest_block_height', '0'),
                    'latest_block_time': sync_info.get('latest_block_time', ''),
                    'synced': not catching_up if isinstance(catching_up, bool) else None,
                }
        except Exception as exc:
            logger.debug(f"Tendermint /status check failed, falling back to QIENodeManager: {exc}")

        try:
            health = self._build_node_manager().check_node_health()
            sync_info = health.get('sync_info', {})
            return {
                'catching_up': sync_info.get('catching_up'),
                'latest_block_height': str(sync_info.get('latest_block_height', health.get('height', 0))),
                'latest_block_time': sync_info.get('latest_block_time', ''),
                'synced': health['healthy'] if sync_info.get('catching_up') is not None else None,
                'message': health.get('message', ''),
            }
        except Exception as e:
            logger.error(f"❌ Failed to check sync progress: {e}")
            return {'error': str(e)}

    def check_network_connectivity(self) -> Dict[str, Any]:
        """Check network connectivity."""
        try:
            response = requests.get(
                f"{self.config.rpc_endpoint}/net_info",
                timeout=10,
            )
            response.raise_for_status()

            data = response.json()
            result = data.get('result', {})

            return {
                'listening': result.get('listening', False),
                'n_peers': len(result.get('peers', [])),
                'peers': result.get('peers', []),
            }

        except Exception as e:
            logger.error(f"❌ Failed to check network connectivity: {e}")
            return {'error': str(e)}

    def get_resource_usage(self) -> Dict[str, Any]:
        """Get resource usage (CPU, memory, disk)."""
        try:
            disk = psutil.disk_usage(self._get_disk_target())
            mem = psutil.virtual_memory()
            return {
                'cpu_percent': psutil.cpu_percent(interval=1),
                'memory': {
                    'total_gb': round(mem.total / (1024**3), 2),
                    'used_gb': round(mem.used / (1024**3), 2),
                    'available_gb': round(mem.available / (1024**3), 2),
                    'percent': mem.percent,
                },
                'disk': {
                    'total_gb': round(disk.total / (1024**3), 2),
                    'used_gb': round(disk.used / (1024**3), 2),
                    'free_gb': round(disk.free / (1024**3), 2),
                    'percent': disk.percent,
                },
            }

        except Exception as e:
            logger.error(f"❌ Failed to get resource usage: {e}")
            return {'error': str(e)}

    def print_documentation(self):
        """Print setup instructions and documentation links"""
        print("\n" + "=" * 60)
        print("📚 QIE Node Documentation")
        print("=" * 60)
        print("\n🔗 Official Documentation:")
        print("   - Main Guide: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3")
        print("   - Install Node: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/2.-install-qie-node")
        print("   - Register Validator: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/8.-register-your-validator")
        print("   - Verify Validator: https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/9.-verify-your-validator")
        print("\n📖 Quick Commands:")
        print(f"   - Start Node:      {self.config.qied_binary} start --home {self.config.qie_home}")
        print(f"   - Check Status:    {self.config.qied_binary} status --home {self.config.qie_home}")
        print(f"   - Create Wallet:   {self.config.qied_binary} keys add validator --home {self.config.qie_home}")
        print(f"   - List Wallets:    {self.config.qied_binary} keys list --home {self.config.qie_home}")
        print(f"   - Check Balance:   {self.config.qied_binary} query bank balances <address> --home {self.config.qie_home}")
        print("=" * 60 + "\n")

    def resolve_target(self, target: str = "auto") -> str:
        """Resolve execution mode ('local', 'docker', 'wsl', or 'remote')."""
        chosen = (target or "auto").lower()
        if chosen in {"local", "docker", "wsl", "remote"}:
            return chosen

        os_type = self.system_info.get('os', platform.system())
        if os_type == 'Linux':
            return 'local'

        rpc_lower = (self.config.rpc_endpoint or '').lower()
        evm_lower = (self.config.evm_rpc_endpoint or '').lower()
        is_remote_rpc = (
            rpc_lower.startswith('http')
            and 'localhost' not in rpc_lower
            and '127.0.0.1' not in rpc_lower
        ) or (
            evm_lower.startswith('http')
            and 'localhost' not in evm_lower
            and '127.0.0.1' not in evm_lower
        )
        if is_remote_rpc:
            return 'remote'
        if shutil.which('docker'):
            return 'docker'
        if os_type == 'Windows' and shutil.which('wsl'):
            return 'wsl'
        return 'remote'

    def check_remote_sync(
        self,
        wait: bool = False,
        max_attempts: int = 12,
        interval: int = 5,
        rpc_url: Optional[str] = None,
        evm_rpc_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Verify QIE RPC/EVM node health and sync state via QIENodeManager."""
        target_rpc = rpc_url or self.config.rpc_endpoint
        target_evm = evm_rpc_url or self.config.evm_rpc_endpoint
        node_mgr = self._build_node_manager(rpc_url=target_rpc, evm_rpc_url=target_evm)
        if wait:
            sync_result = node_mgr.wait_for_sync(
                max_attempts=max_attempts,
                interval=interval,
            )
            sync_result.setdefault('rpc_url', target_rpc)
            sync_result.setdefault('evm_rpc_url', target_evm)
            return sync_result

        health = node_mgr.check_node_health()
        return {
            'synced': health['healthy'] if health.get('sync_info', {}).get('catching_up') is not None else None,
            'height': health.get('height', 0),
            'message': health.get('message', ''),
            'sync_info': health.get('sync_info', {}),
            'rpc_url': target_rpc,
            'evm_rpc_url': target_evm,
        }

    def check_local_sync(
        self,
        wait: bool = False,
        max_attempts: int = 12,
        interval: int = 5,
    ) -> Dict[str, Any]:
        """Verify sync strictly against the deployed local node's loopback RPC endpoints."""
        local_rpc, local_evm = self._local_node_endpoints()
        return self.check_remote_sync(
            wait=wait,
            max_attempts=max_attempts,
            interval=interval,
            rpc_url=local_rpc,
            evm_rpc_url=local_evm,
        )

    def start_node(self, target: str = "auto") -> bool:
        """Start the QIE node for local Linux, Docker, WSL, or verify remote RPC."""
        resolved = self.resolve_target(target)
        if resolved == 'remote':
            sync_status = self.check_remote_sync(wait=False)
            return bool(sync_status.get('synced') or sync_status.get('height', 0) > 0)

        if resolved == 'docker':
            dockerfile_path = os.path.join(os.getcwd(), 'Dockerfile.qie')
            compose_path = os.path.join(os.getcwd(), 'docker-compose.qie.yml')
            if not os.path.exists(dockerfile_path):
                self.generate_dockerfile(dockerfile_path)
            if not os.path.exists(compose_path):
                self.generate_docker_compose(compose_path)
            if not shutil.which('docker'):
                logger.error("❌ Docker CLI not found; install Docker Desktop or use --target remote")
                return False
            res = subprocess.run(
                ['docker', 'compose', '-f', compose_path, 'up', '-d'],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode != 0:
                logger.error(f"❌ Failed to start Docker QIE node: {res.stderr}")
                return False
            logger.info("✅ Docker QIE node container started")
            return True

        if resolved == 'wsl':
            if not shutil.which('wsl'):
                logger.error("❌ WSL executable not found")
                return False
            probe = subprocess.run(
                ['wsl', 'bash', '-lc', 'test -x ~/.qie/qied && test -f ~/.qieMainnetNode/config/config.toml'],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if probe.returncode != 0:
                logger.error(
                    "❌ WSL qied binary or node config not initialized. "
                    "Run `wsl bash scripts/setup_qie_validator.sh` first, or use --target docker / --target remote."
                )
                return False
            res = subprocess.run(
                [
                    'wsl',
                    'bash',
                    '-lc',
                    'mkdir -p ~/.qieMainnetNode/logs && nohup ~/.qie/qied start --home ~/.qieMainnetNode > ~/.qieMainnetNode/logs/node.log 2>&1 &',
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if res.returncode != 0:
                logger.error(f"❌ Failed to start WSL QIE node: {res.stderr}")
                return False
            logger.info("✅ WSL QIE node start dispatched")
            return True

        local_rpc, local_evm = self._local_node_endpoints()
        result = self._build_node_manager(
            rpc_url=local_rpc, evm_rpc_url=local_evm
        ).start_qie_node()
        return bool(result.get('success'))

    def run_full_setup(
        self,
        auto_start: bool = True,
        wait_for_sync: bool = True,
        genesis_url: Optional[str] = None,
        target: str = "auto",
        dry_run: bool = False,
        max_sync_attempts: int = 12,
        sync_interval: int = 5,
    ) -> bool:
        """
        Run complete QIE node setup and sync orchestration across local Linux,
        Docker, WSL, or remote RPC verification targets.

        Self-hosted targets ('local', 'docker', 'wsl') verify synchronization
        strictly against the deployed node's local RPC port rather than any
        external gateway configured in QIE_RPC_URL.
        """
        resolved_target = self.resolve_target(target)
        effective_genesis_url = genesis_url or self.config.genesis_url or None

        print("\n" + "=" * 60)
        print(f"🚀 Starting QIE Node Complete Setup (target={resolved_target}, dry_run={dry_run})")
        print("=" * 60 + "\n")

        if dry_run:
            self.last_setup_report = {
                "target": resolved_target,
                "dry_run": True,
                "deployed_local_node": False,
                "synced": None,
            }
            logger.info(
                f"🔍 Dry-run validated: target={resolved_target}, chain_id={self.config.chain_id}, "
                f"rpc={self.config.rpc_endpoint}, evm_rpc={self.config.evm_rpc_endpoint}"
            )
            return True

        if resolved_target == 'remote':
            print("🌐 Verifying remote QIE RPC/EVM node sync (Windows API + MetaMask mode; no local qied deployed)...")
            sync_info = self.check_remote_sync(
                wait=wait_for_sync,
                max_attempts=max_sync_attempts,
                interval=sync_interval,
            )
            self.last_setup_report = {
                "target": "remote",
                "mode": "remote_verification",
                "deployed_local_node": False,
                "synced": sync_info.get("synced"),
                "height": sync_info.get("height", 0),
                "rpc_url": self.config.rpc_endpoint,
            }
            logger.info(
                f"Remote QIE sync verification: synced={sync_info.get('synced')}, "
                f"height={sync_info.get('height')}, msg={sync_info.get('message')}"
            )
            return bool(sync_info.get('synced'))

        if resolved_target == 'docker':
            print("🐳 Generating auto-initializing Docker configuration for Linux qied container...")
            if not (self.generate_dockerfile() and self.generate_docker_compose()):
                return False
            local_rpc, _ = self._local_node_endpoints()
            self.last_setup_report = {
                "target": "docker",
                "mode": "docker_deployment",
                "deployed_local_node": True,
                "rpc_url": local_rpc,
                "synced": False,
            }
            if auto_start:
                if not self.start_node('docker'):
                    return False
                if wait_for_sync:
                    sync_info = self.check_local_sync(
                        wait=True,
                        max_attempts=max_sync_attempts,
                        interval=sync_interval,
                    )
                    self.last_setup_report["synced"] = sync_info.get("synced")
                    self.last_setup_report["height"] = sync_info.get("height", 0)
                    return bool(sync_info.get('synced'))
            return True

        if resolved_target == 'wsl':
            print("🪟 Delegating Linux node verification & startup to WSL...")
            if not shutil.which('wsl'):
                logger.error("❌ WSL is not available on this host; use --target docker or --target remote")
                return False
            local_rpc, _ = self._local_node_endpoints()
            self.last_setup_report = {
                "target": "wsl",
                "mode": "wsl_deployment",
                "deployed_local_node": True,
                "rpc_url": local_rpc,
                "synced": False,
            }
            if auto_start and not self.start_node('wsl'):
                return False
            if auto_start and wait_for_sync:
                sync_info = self.check_local_sync(
                    wait=True,
                    max_attempts=max_sync_attempts,
                    interval=sync_interval,
                )
                self.last_setup_report["synced"] = sync_info.get("synced")
                self.last_setup_report["height"] = sync_info.get("height", 0)
                return bool(sync_info.get('synced'))
            return True

        # Local Linux node setup
        print("📋 Step 1/6: Validating system requirements...")
        is_valid, _issues = self.validate_system_requirements()
        if not is_valid:
            logger.error("❌ Setup aborted due to system requirement failures")
            return False

        print("\n📥 Step 2/6: Downloading QIE binary...")
        if not self.download_qie_binary():
            logger.error("❌ Setup aborted: Binary download failed")
            return False

        print("\n🔧 Step 3/6: Installing QIE node...")
        if not self.install_qie_node():
            logger.error("❌ Setup aborted: Node installation failed")
            return False

        print("\n⚙️  Step 4/6: Creating node configuration...")
        if not self.create_node_config():
            logger.error("❌ Setup aborted: Configuration creation failed")
            return False

        print("\n🌍 Step 5/6: Initializing genesis...")
        if not self.initialize_genesis(genesis_url=effective_genesis_url):
            logger.error("❌ Setup aborted: Genesis initialization failed")
            return False

        print("\n✅ Step 6/6: Validating setup...")
        if not self.validate_node_binary() or not self.check_configuration_syntax():
            logger.error("❌ Setup validation failed")
            return False

        local_rpc, _ = self._local_node_endpoints()
        self.last_setup_report = {
            "target": "local",
            "mode": "local_deployment",
            "deployed_local_node": True,
            "rpc_url": local_rpc,
            "synced": False,
        }

        if auto_start:
            print("\n🚀 Starting QIE node and verifying sync...")
            if not self.start_node('local'):
                logger.error("❌ Setup aborted: Failed to start QIE node")
                return False
            if wait_for_sync:
                sync_info = self.check_local_sync(
                    wait=True,
                    max_attempts=max_sync_attempts,
                    interval=sync_interval,
                )
                self.last_setup_report["synced"] = sync_info.get("synced")
                self.last_setup_report["height"] = sync_info.get("height", 0)
                if not sync_info.get('synced'):
                    logger.warning(f"⚠️  Node started but not yet synced: {sync_info.get('message')}")
                    return False

        self.print_setup_summary()
        self.print_documentation()

        logger.info("🎉 QIE node setup completed successfully!")
        return True


def main():
    """Main entry point for CLI usage"""
    import argparse

    parser = argparse.ArgumentParser(
        description='QIE Node Setup and Configuration Manager'
    )

    parser.add_argument(
        'command',
        choices=[
            'setup', 'validate', 'download', 'install', 'config',
            'genesis', 'status', 'sync', 'network', 'resources',
            'docker', 'docs'
        ],
        help='Command to execute'
    )

    parser.add_argument('--moniker', help='Node moniker (default: valiguard-ai-validator)')
    parser.add_argument('--home', help='QIE home directory')
    parser.add_argument('--chain-id', help='QIE chain ID (default: qie_1990-1)')
    parser.add_argument('--rpc-url', help='Tendermint RPC endpoint URL')
    parser.add_argument('--evm-rpc-url', help='EVM JSON-RPC endpoint URL')
    parser.add_argument('--genesis-url', help='Genesis file URL')
    parser.add_argument(
        '--target',
        choices=['auto', 'local', 'docker', 'wsl', 'remote'],
        default='auto',
        help='Node orchestration target mode (default: auto)',
    )
    parser.add_argument('--dry-run', action='store_true', help='Preview setup without modifying files or starting processes')
    parser.add_argument('--remote-sync-check', action='store_true', help='Run remote RPC/EVM sync check via QIENodeManager')
    parser.add_argument('--no-start', action='store_true', help='Do not start node after setup')
    parser.add_argument('--no-wait-sync', action='store_true', help='Do not wait for block sync completion')
    parser.add_argument('--force', action='store_true', help='Force operation')

    args = parser.parse_args()

    config = NodeConfig()
    if args.moniker:
        config.moniker = args.moniker
    if args.chain_id:
        config.chain_id = args.chain_id
    if args.rpc_url:
        config.rpc_endpoint = args.rpc_url
    if args.evm_rpc_url:
        config.evm_rpc_endpoint = args.evm_rpc_url
    if args.genesis_url:
        config.genesis_url = args.genesis_url
    if args.home:
        config.qie_home = os.path.expanduser(args.home)
        config.config_dir = os.path.join(config.qie_home, 'config')
        config.data_dir = os.path.join(config.qie_home, 'data')
        config.logs_dir = os.path.join(config.qie_home, 'logs')

    manager = QIESetupManager(config)

    if args.remote_sync_check:
        sync_info = manager.check_remote_sync(wait=not args.no_wait_sync)
        print(json.dumps(sync_info, indent=2))
        sys.exit(0 if sync_info.get('synced') else 1)

    if args.command == 'setup':
        success = manager.run_full_setup(
            auto_start=not args.no_start,
            wait_for_sync=not args.no_wait_sync,
            genesis_url=args.genesis_url,
            target=args.target,
            dry_run=args.dry_run,
        )
        sys.exit(0 if success else 1)
    elif args.command == 'validate':
        is_valid, _issues = manager.validate_system_requirements()
        sys.exit(0 if is_valid else 1)
    elif args.command == 'download':
        sys.exit(0 if manager.download_qie_binary(force=args.force) else 1)
    elif args.command == 'install':
        sys.exit(0 if manager.install_qie_node() else 1)
    elif args.command == 'config':
        sys.exit(0 if manager.create_node_config() else 1)
    elif args.command == 'genesis':
        sys.exit(0 if manager.initialize_genesis() else 1)
    elif args.command == 'status':
        print(json.dumps(manager.get_node_status(), indent=2))
        sys.exit(0)
    elif args.command == 'sync':
        print(json.dumps(manager.check_sync_progress(), indent=2))
        sys.exit(0)
    elif args.command == 'network':
        print(json.dumps(manager.check_network_connectivity(), indent=2))
        sys.exit(0)
    elif args.command == 'resources':
        print(json.dumps(manager.get_resource_usage(), indent=2))
        sys.exit(0)
    elif args.command == 'docker':
        manager.generate_dockerfile()
        manager.generate_docker_compose()
        print("✅ Docker files generated")
        sys.exit(0)
    elif args.command == 'docs':
        manager.print_documentation()
        sys.exit(0)


if __name__ == '__main__':
    main()
