import requests
import uuid
import os
import sys
import time

# Configuration
NODE_URL = 'http://localhost:5001'
WALLET_FILE = 'wallet.dat'

def get_wallet_address():
    """Load or create a wallet address."""
    if os.path.exists(WALLET_FILE):
        with open(WALLET_FILE, 'r') as f:
            return f.read().strip()
    else:
        address = str(uuid.uuid4()).replace('-', '')
        with open(WALLET_FILE, 'w') as f:
            f.write(address)
        print(f"Created new wallet: {address}")
        return address

def get_balance(address):
    try:
        response = requests.get(f"{NODE_URL}/balance/{address}")
        if response.status_code == 200:
            # New format returns 'balances': { 'MCT': 100, 'LEO': 50 }
            data = response.json()
            if 'balances' in data:
                return data['balances']
            # Fallback for old API
            return {'MCT': data.get('balance', 0)}
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")
    return {}

def request_faucet(address):
    print(f"Requesting 100 MCT from Faucet for {address}...")
    try:
        payload = {'address': address}
        response = requests.post(f"{NODE_URL}/faucet", json=payload)
        if response.status_code == 201:
            print("Success! Faucet transaction created.")
            print("Note: You must mine a block (or wait for one) to receive the funds.")
        else:
            print(f"Faucet failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")

def stake(address, amount):
    print(f"Staking {amount} MCT for {address}...")
    try:
        payload = {'address': address, 'amount': int(amount)}
        response = requests.post(f"{NODE_URL}/stake", json=payload)
        if response.status_code == 201:
            print("Success! Stake transaction created.")
            print("Note: You must mine a block (or wait for one) for the stake to be active.")
        else:
            print(f"Staking failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")
    except ValueError:
        print("Error: Amount must be an integer.")

def mine(address):
    print("Mining... (This may take a while)")
    start_time = time.time()
    try:
        # Request the node to mine a block and send reward to us
        response = requests.get(f"{NODE_URL}/mine?miner_address={address}")
        duration = time.time() - start_time
        
        if response.status_code == 200:
            data = response.json()
            print(f"Success! Block #{data['index']} mined in {duration:.2f}s.")
            print(f"Reward sent to {address}")
        elif response.status_code == 403:
            print("Mining Rejected: Insufficient Stake.")
            print("You must Stake MCT to become a validator!")
        else:
            print(f"Mining failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")

def transfer(sender, recipient, amount, symbol="MCT"):
    try:
        payload = {
            'sender': sender,
            'recipient': recipient,
            'amount': int(amount),
            'symbol': symbol
        }
        response = requests.post(f"{NODE_URL}/transactions/new", json=payload)
        if response.status_code == 201:
            print(f"Transaction ({symbol}) submitted successfully!")
        else:
            print(f"Transaction failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")
    except ValueError:
        print("Error: Amount must be an integer.")

def approve(owner, spender, amount):
    try:
        payload = {
            'owner': owner,
            'spender': spender,
            'amount': int(amount)
        }
        response = requests.post(f"{NODE_URL}/approve", json=payload)
        if response.status_code == 200:
            print("Approval successful!")
        else:
            print(f"Approval failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")
    except ValueError:
        print("Error: Amount must be an integer.")

def transfer_from(sender, recipient, amount, spender):
    try:
        payload = {
            'sender': sender,
            'recipient': recipient,
            'amount': int(amount),
            'spender': spender
        }
        response = requests.post(f"{NODE_URL}/transferFrom", json=payload)
        if response.status_code == 201:
            print("TransferFrom submitted successfully!")
        else:
            print(f"TransferFrom failed: {response.text}")
    except requests.exceptions.RequestException:
        print("Error: Could not connect to node.")
    except ValueError:
        print("Error: Amount must be an integer.")

def mine_loop(address):
    print(f"Starting continuous mining for {address}...")
    print("Press CTRL+C to stop.")
    blocks_mined = 0
    try:
        while True:
            start_time = time.time()
            try:
                response = requests.get(f"{NODE_URL}/mine?miner_address={address}")
                duration = time.time() - start_time
                
                if response.status_code == 200:
                    data = response.json()
                    blocks_mined += 1
                    print(f"[{time.strftime('%H:%M:%S')}] Mined Block #{data['index']} in {duration:.2f}s! Total: {blocks_mined}")
                elif response.status_code == 403:
                    print(f"[{time.strftime('%H:%M:%S')}] Mining Rejected: Insufficient Stake.")
                    print("Stopping loop. Please Stake MCT first.")
                    break
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] Mining failed: {response.text}")
            except requests.exceptions.RequestException:
                print("Error: Node disconnected. Retrying...")
            
            time.sleep(1) # Prevent spamming too hard
    except KeyboardInterrupt:
        print("\nMining stopped.")

def main():
    address = get_wallet_address()
    
    while True:
        print("\n" + "="*30)
        print(f"WALLET (ERC-20): {address}")
        balances = get_balance(address)
        print("BALANCES:")
        for symbol, amount in balances.items():
            print(f"  - {amount} {symbol}")
        print("="*30)
        print("1. Mine (Single Block)")
        print("2. Mine (Continuous Loop)")
        print("3. Transfer")
        print("4. Approve (ERC-20)")
        print("5. TransferFrom (ERC-20)")
        print("6. Refresh Balance")
        print("8. Request Faucet (Get 100 MCT)")
        print("9. Stake MCT (Become Validator)")
        print("0. Exit")
        
        choice = input("\nSelect an option: ")
        
        if choice == '1':
            mine(address)
        elif choice == '2':
            mine_loop(address)
        elif choice == '3':
            recipient = input("Recipient Address: ")
            amount = input("Amount: ")
            symbol = input("Token Symbol (default MCT): ").upper()
            if not symbol: symbol = "MCT"
            transfer(address, recipient, amount, symbol)
        elif choice == '4':
            spender = input("Spender Address: ")
            amount = input("Amount: ")
            approve(address, spender, amount)
        elif choice == '5':
            sender = input("Sender Address (Owner): ")
            recipient = input("Recipient Address: ")
            amount = input("Amount: ")
            transfer_from(sender, recipient, amount, address)
        elif choice == '6':
            continue
        elif choice == '8':
            request_faucet(address)
        elif choice == '9':
            amount = input("Amount to Stake: ")
            stake(address, amount)
        elif choice == '0':
            sys.exit(0)
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()
