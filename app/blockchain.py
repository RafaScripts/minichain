import hashlib
import json
from time import time
from urllib.parse import urlparse

class Blockchain:
    # Mining Constants
    TARGET_BLOCK_TIME = 10 # Seconds
    DIFFICULTY_ADJUSTMENT_INTERVAL = 5 # Blocks
    BOOTSTRAP_HEIGHT = 20 # Allow mining without stake for first 20 blocks

    def __init__(self):
        self.chain = []
        self.current_transactions = []
        self.nodes = set()
        
        # --- State Management ---
        # Tokens: { symbol: { name, supply, owner } }
        self.tokens = {
            "MCT": {"name": "MiniChain Token", "supply": 1000000, "owner": "0"}
        }
        
        # Balances: { symbol: { address: amount } }
        # Pre-allocate 1,000,000 MCT to the Faucet
        self.balances = {
            "MCT": {"network_faucet": 1000000}
        }
        
        # Allowances: { symbol: { owner: { spender: amount } } }
        self.allowances = {
            "MCT": {}
        }

        # Contracts: { contract_hash: { owner, data, timestamp, validations } }
        self.contracts = {}

        # Stakes: { address: amount } (Only MCT can be staked)
        self.stakes = {}

        # Mining Difficulty
        self.difficulty = 4

        # Create the genesis block
        self.new_block(previous_hash='1', proof=100)

    # --- Advanced Features Methods ---

    def create_token(self, symbol, name, initial_supply, owner):
        # Prerequisite: Must be a Validator (Stake > 0)
        if self.get_stake(owner) <= 0:
            return False, "Must be a Validator (Stake > 0) to create tokens."

        if symbol in self.tokens:
            return False, "Token symbol already exists."

        self.current_transactions.append({
            'type': 'CREATE_TOKEN',
            'symbol': symbol,
            'name': name,
            'supply': initial_supply,
            'owner': owner,
            'timestamp': time()
        })
        return True, self.last_block['index'] + 1

    def register_contract(self, owner, data, metadata):
        # Prerequisite: Must be a Validator
        if self.get_stake(owner) <= 0:
            return False, "Must be a Validator (Stake > 0) to register contracts."

        # Create unique hash for the contract content
        contract_content = json.dumps(data, sort_keys=True).encode()
        contract_hash = hashlib.sha256(contract_content).hexdigest()

        if contract_hash in self.contracts:
            return False, "Contract already registered."

        self.current_transactions.append({
            'type': 'REGISTER_CONTRACT',
            'contract_hash': contract_hash,
            'owner': owner,
            'data': data,
            'metadata': metadata,
            'timestamp': time()
        })
        return True, self.last_block['index'] + 1

    def stake_coins(self, address, amount):
        if self.balance_of(address, "MCT") < amount:
            return False, "Insufficient MCT balance."

        self.current_transactions.append({
            'type': 'STAKE',
            'address': address,
            'amount': amount,
            'timestamp': time()
        })
        return True, self.last_block['index'] + 1

    def unstake_coins(self, address, amount):
        current_stake = self.get_stake(address)
        if current_stake < amount:
            return False, "Insufficient staked amount."

        self.current_transactions.append({
            'type': 'UNSTAKE',
            'address': address,
            'amount': amount,
            'timestamp': time()
        })
        return True, self.last_block['index'] + 1

    def get_stake(self, address):
        # Handle both old format (int) and new format (dict) for backward compatibility
        stake_data = self.stakes.get(address, 0)
        if isinstance(stake_data, dict):
            return stake_data.get('amount', 0)
        return stake_data

    def get_stake_info(self, address):
        """Returns full stake info including timestamp"""
        stake_data = self.stakes.get(address, {})
        if not isinstance(stake_data, dict):
            # Convert old format to new format on the fly if needed
            return {'amount': stake_data, 'timestamp': time()}
        return stake_data

    def can_mine(self, address):
        """
        Hybrid Consensus: Only allow mining if the address has Stake (PoV).
        Exception: Genesis block or early bootstrapping (optional, here we enforce strict PoV).
        """
        # For bootstrapping, we might allow the first few blocks to be mined without stake,
        # or we assume the genesis address has pre-allocated stake.
        # For this demo, we require > 0 stake.
        return self.get_stake(address) > 0

    # --- ERC-20 / Multi-Asset Methods ---

    def balance_of(self, owner, symbol="MCT"):
        return self.balances.get(symbol, {}).get(owner, 0)

    def transfer(self, sender, recipient, amount, symbol="MCT"):
        """
        Transfer: Moves tokens and creates a transaction.
        """
        # For the system reward (sender="0"), we skip balance check (minting)
        if sender != "0":
            sender_balance = self.balance_of(sender, symbol)
            if sender_balance < amount:
                return False # Insufficient balance

        # Add to pending transactions
        self.current_transactions.append({
            'type': 'TRANSFER',
            'sender': sender,
            'recipient': recipient,
            'amount': amount,
            'symbol': symbol
        })
        return self.last_block['index'] + 1

    def approve(self, owner, spender, amount, symbol="MCT"):
        if symbol not in self.allowances:
            self.allowances[symbol] = {}
        if owner not in self.allowances[symbol]:
            self.allowances[symbol][owner] = {}
        
        self.allowances[symbol][owner][spender] = amount
        return True

    def allowance(self, owner, spender, symbol="MCT"):
        return self.allowances.get(symbol, {}).get(owner, {}).get(spender, 0)

    def transfer_from(self, sender, recipient, amount, spender, symbol="MCT"):
        current_allowance = self.allowance(sender, spender, symbol)
        if current_allowance < amount:
            return False
        
        # Check balance
        if self.balance_of(sender, symbol) < amount:
            return False

        # Decrease allowance
        self.allowances[symbol][sender][spender] -= amount

        # Add transaction
        self.current_transactions.append({
            'type': 'TRANSFER',
            'sender': sender,
            'recipient': recipient,
            'amount': amount,
            'symbol': symbol
        })
        return self.last_block['index'] + 1

    # --- Core Blockchain Methods ---

    def register_node(self, address):
        """
        Add a new node to the list of nodes
        :param address: <str> Address of node. Eg. 'http://192.168.0.5:5000'
        :return: None
        """
        parsed_url = urlparse(address)
        self.nodes.add(parsed_url.netloc)

    def valid_chain(self, chain):
        """
        Determine if a given blockchain is valid
        :param chain: <list> A blockchain
        :return: <bool> True if valid, False if not
        """
        last_block = chain[0]
        current_index = 1

        while current_index < len(chain):
            block = chain[current_index]
            # Check that the hash of the block is correct
            if block['previous_hash'] != self.hash(last_block):
                return False

            # Check that the Proof of Work is correct
            # Note: We pass the difficulty from the block itself or calculate it?
            # For simplicity in validation here, we just check if it matches the block's difficulty requirement
            # But since difficulty is dynamic, we should ideally check against the difficulty at that height.
            # Simplified: Check if hash starts with '0' * block['difficulty']
            if not self.valid_proof(last_block['proof'], block['proof'], block['difficulty']):
                return False

            last_block = block
            current_index += 1

        return True

    def resolve_conflicts(self):
        """
        This is our Consensus Algorithm, it resolves conflicts
        by replacing our chain with the longest one in the network.
        :return: <bool> True if our chain was replaced, False if not
        """
        neighbours = self.nodes
        new_chain = None

        # We're only looking for chains longer than ours
        max_length = len(self.chain)

        # Grab and verify the chains from all the nodes in our network
        for node in neighbours:
            try:
                response = requests.get(f'http://{node}/chain')

                if response.status_code == 200:
                    length = response.json()['length']
                    chain = response.json()['chain']

                    # Check if the length is longer and the chain is valid
                    if length > max_length and self.valid_chain(chain):
                        max_length = length
                        new_chain = chain
            except:
                continue

        # Replace our chain if we discovered a new, valid chain longer than ours
        if new_chain:
            self.chain = new_chain
            return True

        return False

    @property
    def last_block(self):
        return self.chain[-1]

    @staticmethod
    def hash(block):
        """
        Creates a SHA-256 hash of a Block
        :param block: <dict> Block
        :return: <str>
        """
        # We must make sure that the Dictionary is Ordered, or we'll have inconsistent hashes
        block_string = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_string).hexdigest()

    def new_block(self, proof, previous_hash=None):
        """
        Create a new Block in the Blockchain
        :param proof: <int> The proof given by the Proof of Work algorithm
        :param previous_hash: (Optional) <str> Hash of previous Block
        :return: <dict> New Block
        """

        block = {
            'index': len(self.chain) + 1,
            'timestamp': time(),
            'transactions': self.current_transactions,
            'proof': proof,
            'previous_hash': previous_hash or self.hash(self.chain[-1]),
            'difficulty': self.difficulty # Record difficulty in block
        }

        # Update State
        self._update_state(block['transactions'])

        # Reset the current list of transactions
        self.current_transactions = []

        self.chain.append(block)

        # Adjust difficulty
        if len(self.chain) % self.DIFFICULTY_ADJUSTMENT_INTERVAL == 0:
            self.adjust_difficulty()

        return block

    def _update_state(self, transactions):
        """
        Updates state based on transactions in a block.
        """
        for tx in transactions:
            tx_type = tx.get('type', 'TRANSFER') # Default to TRANSFER for backward compatibility

            if tx_type == 'TRANSFER':
                sender = tx['sender']
                recipient = tx['recipient']
                amount = tx['amount']
                symbol = tx.get('symbol', 'MCT')

                # Ensure dicts exist
                if symbol not in self.balances: self.balances[symbol] = {}

                # Minting (sender 0)
                if sender == "0":
                    # Only update supply for MCT here, custom tokens have fixed supply on creation
                    if symbol == "MCT":
                        self.tokens["MCT"]["supply"] += amount
                else:
                    # Deduct from sender
                    self.balances[symbol][sender] = self.balances[symbol].get(sender, 0) - amount
                
                # Add to recipient
                self.balances[symbol][recipient] = self.balances[symbol].get(recipient, 0) + amount

            elif tx_type == 'CREATE_TOKEN':
                symbol = tx['symbol']
                owner = tx['owner']
                supply = tx['supply']
                
                self.tokens[symbol] = {
                    "name": tx['name'],
                    "supply": supply,
                    "owner": owner
                }
                self.balances[symbol] = { owner: supply }
                self.allowances[symbol] = {}

            elif tx_type == 'REGISTER_CONTRACT':
                contract_hash = tx['contract_hash']
                self.contracts[contract_hash] = {
                    "owner": tx['owner'],
                    "data": tx['data'],
                    "metadata": tx['metadata'],
                    "timestamp": tx['timestamp'],
                    "validations": 0
                }

            elif tx_type == 'STAKE':
                address = tx['address']
                amount = tx['amount']
                timestamp = tx.get('timestamp', time())
                
                # Move from Balance to Stake
                self.balances["MCT"][address] = self.balances["MCT"].get(address, 0) - amount
                
                # Update Stake with Timestamp
                current_stake = self.stakes.get(address, {'amount': 0, 'timestamp': timestamp})
                if not isinstance(current_stake, dict): current_stake = {'amount': current_stake, 'timestamp': timestamp}
                
                new_amount = current_stake['amount'] + amount
                # Reset timestamp on new stake (Simple logic)
                self.stakes[address] = {'amount': new_amount, 'timestamp': timestamp}

            elif tx_type == 'UNSTAKE':
                address = tx['address']
                amount = tx['amount']
                timestamp = tx.get('timestamp', time())

                # Get current stake info
                stake_info = self.stakes.get(address, {'amount': 0, 'timestamp': timestamp})
                if not isinstance(stake_info, dict): stake_info = {'amount': stake_info, 'timestamp': timestamp}
                
                current_amount = stake_info['amount']
                stake_timestamp = stake_info['timestamp']

                # Calculate Reward
                # Reward = Amount * Rate * Time
                # Rate = 0.01 (1%) per minute for demo purposes
                time_staked_seconds = timestamp - stake_timestamp
                reward_rate_per_second = 0.01 / 60 
                reward = int(amount * reward_rate_per_second * time_staked_seconds)
                
                # Move from Stake to Balance
                self.stakes[address] = {'amount': current_amount - amount, 'timestamp': timestamp} # Reset timestamp for remaining
                self.balances["MCT"][address] = self.balances["MCT"].get(address, 0) + amount + reward
                
                # Mint reward (Inflation)
                self.tokens["MCT"]["supply"] += reward
                
                print(f"DEBUG: Unstake Reward for {address}: {reward} MCT (Staked for {time_staked_seconds:.2f}s)")

    def new_transaction(self, sender, recipient, amount):
        """
        Legacy wrapper for simple MCT transfers
        """
        result = self.transfer(sender, recipient, amount, "MCT")
        if result is False:
            return -1
        return result

    def adjust_difficulty(self):
        """
        Adjusts the difficulty based on the time taken to mine the last interval.
        """
        if len(self.chain) < self.DIFFICULTY_ADJUSTMENT_INTERVAL:
            return

        last_adjustment_block = self.chain[-self.DIFFICULTY_ADJUSTMENT_INTERVAL]
        last_block = self.chain[-1]
        
        time_taken = last_block['timestamp'] - last_adjustment_block['timestamp']
        expected_time = self.TARGET_BLOCK_TIME * self.DIFFICULTY_ADJUSTMENT_INTERVAL

        print(f"DEBUG: Time taken for last {self.DIFFICULTY_ADJUSTMENT_INTERVAL} blocks: {time_taken:.2f}s (Expected: {expected_time}s)")

        if time_taken < expected_time / 2:
            self.difficulty += 1
            print(f"DEBUG: Difficulty INCREASED to {self.difficulty}")
        elif time_taken > expected_time * 2:
            self.difficulty = max(1, self.difficulty - 1)
            print(f"DEBUG: Difficulty DECREASED to {self.difficulty}")
        else:
            print(f"DEBUG: Difficulty remains {self.difficulty}")

    # ... (update_state and new_transaction remain unchanged) ...

    def proof_of_work(self, last_proof):
        """
        Simple Proof of Work Algorithm:
         - Find a number p' such that hash(pp') contains leading <difficulty> zeroes
        :param last_proof: <int>
        :return: <int>
        """

        proof = 0
        while self.valid_proof(last_proof, proof, self.difficulty) is False:
            proof += 1

        return proof

    @staticmethod
    def valid_proof(last_proof, proof, difficulty):
        """
        Validates the Proof: Does hash(last_proof, proof) contain <difficulty> leading zeroes?
        :param last_proof: <int> Previous Proof
        :param proof: <int> Current Proof
        :param difficulty: <int> Current Difficulty
        :return: <bool> True if correct, False if not.
        """
        guess = f'{last_proof}{proof}'.encode()
        guess_hash = hashlib.sha256(guess).hexdigest()
        return guess_hash[:difficulty] == "0" * difficulty
