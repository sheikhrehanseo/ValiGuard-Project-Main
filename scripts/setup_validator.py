
import getpass
import subprocess
import json
import time
import sys
import re
import os

CHAIN_ID = os.getenv("QIE_CHAIN_ID", "qie_1990-1")
QIE_HOME = os.getenv("QIE_HOME", "~/.qieMainnetNode")
RPC_NODE = os.getenv("QIE_NODE_TCP", "tcp://localhost:26657")
DEFAULT_STAKE_AQIE = "10000000000000000000000aqie" if CHAIN_ID == "qie_1990-1" else "1000000000000000000aqie"
STAKE_AMOUNT_AQIE = os.getenv("QIE_STAKE_AQIE", DEFAULT_STAKE_AQIE)
MIN_REQUIRED_QIE = 10000.0 if CHAIN_ID == "qie_1990-1" else 1.0

def run_wsl_command(cmd, input_text=None):
    """Run a command in WSL and return output."""
    wsl_cmd = ["wsl", "bash", "-c", cmd]
    try:
        process = subprocess.Popen(
            wsl_cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        stdout, stderr = process.communicate(input=input_text)
        return stdout.strip(), stderr.strip(), process.returncode
    except Exception as e:
        return "", str(e), -1

def get_validator_address():
    print("📋 Getting validator info...")
    env_addr = os.getenv("QIE_VALIDATOR_ADDRESS", "").strip()
    cmd = f"~/.qie/qied keys show validator --home {QIE_HOME} --output json"
    stdout, stderr, code = run_wsl_command(cmd)
    
    if code != 0:
        match = re.search(r'address:\s*(\w+)', stdout)
        if match:
            return match.group(1), ""
        if env_addr:
            return env_addr, ""
        print(f"❌ Could not detect 'validator' wallet address in {QIE_HOME}: {stderr or stdout}")
        print("   Create the wallet first (bash scripts/create_wallet.sh) or set QIE_VALIDATOR_ADDRESS.")
        return None, ""

    try:
        json_start = stdout.find('{')
        json_end = stdout.rfind('}') + 1
        if json_start >= 0:
            data = json.loads(stdout[json_start:json_end])
            return data.get('address'), data.get('pubkey')
    except Exception as exc:
        print(f"⚠️  Failed to parse validator wallet JSON: {exc}")

    if env_addr:
        return env_addr, ""
    return None, ""

def check_balance(address):
    cmd = f"~/.qie/qied query bank balances {address} --chain-id {CHAIN_ID} --node {RPC_NODE} --output json"
    stdout, stderr, code = run_wsl_command(cmd)
    try:
        json_start = stdout.find('{')
        json_end = stdout.rfind('}') + 1
        if json_start >= 0:
            data = json.loads(stdout[json_start:json_end])
            for b in data.get('balances', []):
                if b['denom'] == 'aqie':
                    return int(b['amount']) / 1e18
    except Exception:
        pass
    return 0.0

def create_validator_json(pubkey_json):
    print(f"\n📋 Creating validator.json (Chain ID: {CHAIN_ID})...")
    if isinstance(pubkey_json, dict):
        pubkey_str = json.dumps(pubkey_json)
    else:
        cmd = f"~/.qie/qied tendermint show-validator --home {QIE_HOME}"
        pubkey_str, _, _ = run_wsl_command(cmd)
    
    validator_data = {
        "pubkey": json.loads(pubkey_str) if "{" in pubkey_str else pubkey_str,
        "amount": STAKE_AMOUNT_AQIE,
        "moniker": os.getenv("QIE_MONIKER", "valiguard-ai-validator"),
        "identity": "",
        "website": "https://github.com/sunnyshin8/ValiGuard-AI",
        "security": "",
        "details": "ValiGuard AI - Cross-chain bridge anomaly detection and validator monitoring",
        "commission-rate": "0.1",
        "commission-max-rate": "0.2",
        "commission-max-change-rate": "0.01",
        "min-self-delegation": "1000" if CHAIN_ID == "qie_1990-1" else "1"
    }
    
    json_content = json.dumps(validator_data, indent=2)
    cmd = f"cat > {QIE_HOME}/validator.json << 'EOF'\n{json_content}\nEOF"
    run_wsl_command(cmd)
    print("✅ validator.json created")

def register_validator():
    print(f"\n📡 Submitting create-validator transaction (Chain ID: {CHAIN_ID})...")
    cmd = (f"~/.qie/qied tx staking create-validator {QIE_HOME}/validator.json "
           f"--from validator --chain-id {CHAIN_ID} --home {QIE_HOME} "
           f"--node {RPC_NODE} --gas auto --gas-adjustment 1.5 "
           "--gas-prices 10000000000aqie -y")

    passphrase = os.getenv("QIE_KEYRING_PASSPHRASE")
    if passphrase is None:
        passphrase = getpass.getpass("Enter validator keyring passphrase (leave empty if os/test backend): ")
    input_text = f"{passphrase}\n" if passphrase else None
    stdout, stderr, code = run_wsl_command(cmd, input_text=input_text)
    print(stdout)
    if code == 0:
        print("\n✅ Transaction submitted! Wait for block confirmation.")
    else:
        print(f"\n❌ Error submitting transaction: {stderr}")

def main():
    print(f"🚀 ValiGuard AI - Validator Setup (Chain ID: {CHAIN_ID})")
    
    address, pubkey = get_validator_address()
    if not address:
        sys.exit(1)
    print(f"Address: {address}")
    
    # Check Balance
    bal = check_balance(address)
    print(f"\nCurrent Balance: {bal:>20.6f} QIE")
    
    if bal < MIN_REQUIRED_QIE:
        print(f"❌ Insufficient balance. You need at least {MIN_REQUIRED_QIE:,.0f} QIE.")
        print("   See https://docs.qie.digital/how-to-become-a-validator-on-qie-v3/7.-get-some-qie-coins")
        return

    # Auto-Register (No prompt for automation)
    print("\n--- STEP 2: REGISTRATION ---")
    create_validator_json(pubkey)
    register_validator()

if __name__ == "__main__":
    main()
