#!/usr/bin/env python3

"""
qie_wallet_manager.py
QIE Validator Wallet Management Utility

Provides Python interface for wallet operations:
- List wallets
- Get wallet details
- Query balance
- Export wallet info
- Manage validator operations

Usage:
    python backend/qie_wallet_manager.py list
    python backend/qie_wallet_manager.py balance <address>
    python backend/qie_wallet_manager.py info <wallet_name>
"""

import os
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging

try:
    from qie_node_manager import QIENodeManager
except ImportError:
    from backend.qie_node_manager import QIENodeManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('qie_wallet_manager')


class QIEWalletManager:
    """Manager for QIE validator wallet operations"""
    
    def __init__(
        self,
        home: Optional[str] = None,
        use_rpc_fallback: bool = True,
        rpc_url: Optional[str] = None,
        evm_rpc_url: Optional[str] = None,
    ):
        """
        Initialize wallet manager
        
        Args:
            home: QIE home directory (default: ~/.qieMainnetNode)
            use_rpc_fallback: Allow RPC/Cosmos REST/EVM fallback when local qied is absent
            rpc_url: Optional Tendermint RPC URL override
            evm_rpc_url: Optional EVM JSON-RPC URL override
        """
        self.home = os.path.expanduser(home or os.getenv('QIE_HOME', '~/.qieMainnetNode'))
        self.qied_binary = os.path.expanduser(os.getenv('QIED_BINARY', '~/.qie/qied'))
        self.use_rpc_fallback = use_rpc_fallback
        self.rpc_url = rpc_url or os.getenv('QIE_RPC_URL', 'http://localhost:26657')
        self.evm_rpc_url = evm_rpc_url or os.getenv('QIE_EVM_RPC_URL', 'http://localhost:8545')
        self.has_qied = os.path.exists(self.qied_binary) and os.path.exists(self.home)

        if not self.has_qied and not self.use_rpc_fallback:
            if not os.path.exists(self.qied_binary):
                raise FileNotFoundError(f"QIE binary not found: {self.qied_binary}")
            raise FileNotFoundError(f"QIE home not found: {self.home}")

        if self.has_qied:
            logger.info(f"Initialized with local qied home: {self.home}")
        else:
            logger.info("Local qied unavailable; using QIE RPC/REST/MetaMask fallback mode")

    def _get_node_manager(self) -> QIENodeManager:
        """Create QIENodeManager configured for fallback queries."""
        return QIENodeManager(
            rpc_url=self.rpc_url,
            evm_rpc_url=self.evm_rpc_url,
            qie_home=self.home,
            qied_binary=self.qied_binary,
        )
    
    def _run_qied(self, *args) -> Dict[str, Any]:
        """
        Run qied command and return parsed output
        
        Args:
            *args: Command arguments (e.g., 'keys', 'list')
            
        Returns:
            Command output as dict/string
        """
        if not self.has_qied:
            raise FileNotFoundError(
                f"Local qied binary/home unavailable ({self.qied_binary} / {self.home})"
            )
        try:
            cmd = [self.qied_binary, '--home', self.home] + list(args)
            logger.debug(f"Running: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"Command failed: {result.stderr}")
            
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            raise RuntimeError("Command timeout")
        except Exception as e:
            logger.error(f"Command error: {e}")
            raise
    
    def list_wallets(self) -> List[Dict[str, str]]:
        """
        List all available wallets
        
        Returns:
            List of wallet info dicts
        """
        logger.info("Listing wallets...")
        if not self.has_qied and self.use_rpc_fallback:
            logger.warning("Local qied keyring unavailable on host; dashboard wallets authenticate via MetaMask")
            return []
        
        output = self._run_qied('keys', 'list', '--output', 'json')
        
        try:
            wallets = json.loads(output)
            logger.info(f"Found {len(wallets)} wallet(s)")
            return wallets
        except json.JSONDecodeError:
            # Fallback to text parsing
            wallets = []
            for line in output.split('\n'):
                if 'name:' in line:
                    wallets.append({'raw': line})
            return wallets
    
    def get_wallet_info(self, wallet_name: str) -> Dict[str, str]:
        """
        Get detailed info for a wallet
        
        Args:
            wallet_name: Name of wallet
            
        Returns:
            Wallet information
        """
        logger.info(f"Getting info for wallet: {wallet_name}")
        if not self.has_qied and self.use_rpc_fallback:
            return {
                'name': wallet_name,
                'address': '',
                'mode': 'rpc_fallback',
                'note': 'Local qied keyring unavailable; authenticate via MetaMask or WSL keyring',
            }
        
        output = self._run_qied('keys', 'show', wallet_name, '--output', 'json')
        
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            # Parse text format
            info = {}
            for line in output.split('\n'):
                if ':' in line:
                    key, val = line.split(':', 1)
                    info[key.strip()] = val.strip()
            return info
    
    @staticmethod
    def _denom_scale(denom: str) -> float:
        """Return base-unit divisor for QIE denominations (18 decimals for aqie, 6 for uqie)."""
        return 1e6 if denom == 'uqie' else 1e18

    def get_balance(self, address: str, denom: str = 'aqie') -> Dict[str, str]:
        """
        Query account balance via local qied or remote EVM/Cosmos RPC fallback
        
        Args:
            address: Wallet address (Bech32 qie1... or EVM 0x...)
            denom: Token denomination (default: aqie)
            
        Returns:
            Balance info
        """
        logger.info(f"Querying balance for: {address}")

        if not self.has_qied and self.use_rpc_fallback:
            node_mgr = self._get_node_manager()
            if isinstance(address, str) and address.startswith(('0x', '0X')):
                res = node_mgr.query_evm_balance(address)
                if not res.get('success'):
                    return {'denom': denom, 'amount': '0', 'amount_qie': '0', 'error': res.get('message', 'EVM RPC error')}
                raw_wei = str(res.get('balance_wei', '0'))
                return {
                    'denom': 'aqie',
                    'amount': raw_wei,
                    'amount_qie': str(res.get('balance_qie', int(raw_wei) / 1e18)),
                    'source': 'evm_rpc',
                }

            res = node_mgr.query_balance(address)
            res_denom = res.get('denom', denom)
            raw_amt = str(res.get('balance', '0'))
            try:
                amount_qie = str(int(raw_amt) / self._denom_scale(res_denom))
            except (TypeError, ValueError):
                amount_qie = '0'
            out = {
                'denom': res_denom,
                'amount': raw_amt,
                'amount_qie': amount_qie,
                'source': 'cosmos_rpc',
            }
            if not res.get('success'):
                out['error'] = res.get('message', 'RPC balance query failed')
            return out
        
        output = self._run_qied(
            'query', 'bank', 'balances', address,
            '--output', 'json'
        )
        
        try:
            data = json.loads(output)
            balances = data.get('balances', [])
            
            for balance in balances:
                bal_denom = balance.get('denom')
                if bal_denom == denom:
                    raw_amount = balance.get('amount', '0')
                    return {
                        'denom': bal_denom,
                        'amount': str(raw_amount),
                        'amount_qie': str(int(raw_amount) / self._denom_scale(bal_denom)),
                    }
            
            return {'denom': denom, 'amount': '0', 'amount_qie': '0'}
        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Error parsing balance: {e}")
            return {'error': str(e)}
    
    def get_validator_info(self, validator_address: str) -> Dict[str, Any]:
        """
        Get validator information
        
        Args:
            validator_address: Validator operator address
            
        Returns:
            Validator info
        """
        logger.info(f"Getting validator info: {validator_address}")
        if not self.has_qied and self.use_rpc_fallback:
            return self._get_node_manager().get_validator_info(validator_address)
        
        output = self._run_qied(
            'query', 'staking', 'validator', validator_address,
            '--output', 'json'
        )
        
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return {'raw': output}
    
    def get_all_validators(self) -> List[Dict[str, Any]]:
        """
        List all network validators
        
        Returns:
            List of validator info
        """
        logger.info("Getting all validators...")
        if not self.has_qied and self.use_rpc_fallback:
            result = self._get_node_manager().get_validator_set()
            return result.get('validators', [])
        
        output = self._run_qied(
            'query', 'staking', 'validators',
            '--output', 'json'
        )
        
        try:
            data = json.loads(output)
            validators = data.get('validators', [])
            logger.info(f"Found {len(validators)} validators")
            return validators
        except json.JSONDecodeError:
            return []
    
    def get_node_status(self) -> Dict[str, Any]:
        """
        Get current node status
        
        Returns:
            Node status info
        """
        logger.info("Getting node status...")
        if not self.has_qied and self.use_rpc_fallback:
            return self._get_node_manager().get_node_status()
        
        output = self._run_qied('status', '--output', 'json')
        
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return {'raw': output}
    
    def export_wallet_info(self, wallet_name: str, output_file: Optional[str] = None) -> Dict[str, Any]:
        """
        Export complete wallet information to file
        
        Args:
            wallet_name: Name of wallet
            output_file: Output file path (default: <wallet_name>_info.json)
            
        Returns:
            Exported info
        """
        logger.info(f"Exporting wallet info: {wallet_name}")
        
        if not output_file:
            output_file = f"{wallet_name}_info.json"
        
        wallet_info = self.get_wallet_info(wallet_name)
        address = wallet_info.get('address', '')
        
        export_data = {
            'wallet_name': wallet_name,
            'address': address,
            'wallet_info': wallet_info,
            'balance': self.get_balance(address) if address else {},
            'node_status': self.get_node_status(),
            'exported_at': str(__import__('datetime').datetime.now().isoformat())
        }
        
        output_path = Path(output_file).expanduser()
        with open(output_path, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info(f"Exported to: {output_path}")
        return export_data


def main():
    """CLI interface"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python qie_wallet_manager.py list")
        print("  python qie_wallet_manager.py info <wallet_name>")
        print("  python qie_wallet_manager.py balance <address>")
        print("  python qie_wallet_manager.py validators")
        print("  python qie_wallet_manager.py status")
        print("  python qie_wallet_manager.py export <wallet_name> [output_file]")
        sys.exit(1)
    
    command = sys.argv[1]
    
    try:
        manager = QIEWalletManager()
        
        if command == 'list':
            wallets = manager.list_wallets()
            print(json.dumps(wallets, indent=2))
        
        elif command == 'info':
            if len(sys.argv) < 3:
                print("Usage: qie_wallet_manager.py info <wallet_name>")
                sys.exit(1)
            wallet_name = sys.argv[2]
            info = manager.get_wallet_info(wallet_name)
            print(json.dumps(info, indent=2))
        
        elif command == 'balance':
            if len(sys.argv) < 3:
                print("Usage: qie_wallet_manager.py balance <address>")
                sys.exit(1)
            address = sys.argv[2]
            balance = manager.get_balance(address)
            print(json.dumps(balance, indent=2))
        
        elif command == 'validators':
            validators = manager.get_all_validators()
            print(json.dumps(validators, indent=2))
        
        elif command == 'status':
            status = manager.get_node_status()
            print(json.dumps(status, indent=2))
        
        elif command == 'export':
            if len(sys.argv) < 3:
                print("Usage: qie_wallet_manager.py export <wallet_name> [output_file]")
                sys.exit(1)
            wallet_name = sys.argv[2]
            output_file = sys.argv[3] if len(sys.argv) > 3 else None
            export_data = manager.export_wallet_info(wallet_name, output_file)
            print(json.dumps(export_data, indent=2))
        
        else:
            print(f"Unknown command: {command}")
            sys.exit(1)
    
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
