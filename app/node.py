import hashlib
import json
import requests
import threading
import time
import random
import logging
import os
from uuid import uuid4
from flask import Flask, jsonify, request
from flasgger import Swagger
from flask_cors import CORS
from blockchain import Blockchain

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
logger = logging.getLogger(__name__)

# Instantiate our Node
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}}) # Enable CORS for all routes explicitly
Swagger(app)

# Generate a globally unique address for this node
node_identifier = str(uuid4()).replace('-', '')

# Instantiate the Blockchain
blockchain = Blockchain()

# Register peers from environment variable
peers = os.environ.get('PEERS')
if peers:
    for peer in peers.split(','):
        blockchain.register_node(peer)

@app.route('/mine', methods=['GET'])
def mine():
    """
    Mine a new block
    ---
    responses:
      200:
        description: New block mined
        schema:
          type: object
          properties:
            message:
              type: string
            index:
              type: integer
            transactions:
              type: array
              items:
                type: object
            proof:
              type: integer
            previous_hash:
              type: string
    """
    # Get miner address from query param or use node_identifier
    miner_address = request.args.get('miner_address', node_identifier)

    # Hybrid Consensus Check: Proof of Validation
    if not blockchain.can_mine(miner_address):
        response = {
            'message': 'Mining Rejected: Insufficient Stake.',
            'error': 'Proof of Validation Failed. You must stake MCT to become a validator and mine blocks.'
        }
        return jsonify(response), 403

    # We run the proof of work algorithm to get the next proof...
    last_block = blockchain.last_block
    last_proof = last_block['proof']
    proof = blockchain.proof_of_work(last_proof)

    # We must receive a reward for finding the proof.
    # The sender is "0" to signify that this node has mined a new coin.
    blockchain.new_transaction(
        sender="0",
        recipient=miner_address,
        amount=1,
    )

    # Forge the new Block by adding it to the chain
    previous_hash = blockchain.hash(last_block)
    block = blockchain.new_block(proof, previous_hash)

    response = {
        'message': "New Block Forged",
        'index': block['index'],
        'transactions': block['transactions'],
        'proof': block['proof'],
        'previous_hash': block['previous_hash'],
    }
    return jsonify(response), 200

@app.route('/transactions/new', methods=['POST'])
def new_transaction():
    """
    Create a new transaction
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - sender
            - recipient
            - amount
          properties:
            sender:
              type: string
            recipient:
              type: string
            amount:
              type: integer
            symbol:
              type: string
    responses:
      201:
        description: Transaction created
    """
    values = request.get_json()

    # Check that the required fields are in the POST'ed data
    required = ['sender', 'recipient', 'amount']
    if not all(k in values for k in required):
        return 'Missing values', 400

    symbol = values.get('symbol', 'MCT')

    # Create a new Transaction
    # We use the blockchain.transfer method directly to support symbols
    index = blockchain.transfer(values['sender'], values['recipient'], values['amount'], symbol)

    if index == False:
        return 'Insufficient Balance', 400

    response = {'message': f'Transaction will be added to Block {index}'}
    return jsonify(response), 201

@app.route('/chain', methods=['GET'])
def full_chain():
    """
    Get the full blockchain
    ---
    responses:
      200:
        description: The full blockchain
        schema:
          type: object
          properties:
            chain:
              type: array
              items:
                type: object
            length:
              type: integer
            difficulty:
              type: integer
    """
    response = {
        'chain': blockchain.chain,
        'length': len(blockchain.chain),
        'difficulty': blockchain.difficulty
    }
    return jsonify(response), 200

@app.route('/nodes/register', methods=['POST'])
def register_nodes():
    """
    Register new nodes
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - nodes
          properties:
            nodes:
              type: array
              items:
                type: string
    responses:
      201:
        description: Nodes registered
    """
    values = request.get_json()

    nodes = values.get('nodes')
    if nodes is None:
        return "Error: Please supply a valid list of nodes", 400

    for node in nodes:
        blockchain.register_node(node)

    response = {
        'message': 'New nodes have been added',
        'total_nodes': list(blockchain.nodes),
    }
    return jsonify(response), 201

@app.route('/nodes/resolve', methods=['GET'])
def consensus():
    """
    Resolve conflicts by replacing chain with the longest one
    ---
    responses:
      200:
        description: Consensus reached
    """
    replaced = resolve_conflicts_wrapper()

    if replaced:
        logger.info(f"[{node_identifier}] Chain replaced by longer chain from peers.")
        response = {
            'message': 'Our chain was replaced',
            'new_chain': blockchain.chain
        }
    else:
        response = {
            'message': 'Our chain is authoritative',
            'chain': blockchain.chain
        }
    return jsonify(response), 200

# --- ERC-20 Endpoints ---

@app.route('/token/info', methods=['GET'])
def token_info():
    """
    Get Token Metadata for all registered tokens
    ---
    responses:
      200:
        description: All token info
        schema:
          type: object
          additionalProperties:
            type: object
            properties:
              name:
                type: string
              symbol:
                type: string
              decimals:
                type: integer
              total_supply:
                type: integer
    """
    # Return info for all tokens? Or just MCT?
    # For now, let's return the list of all tokens
    return jsonify(blockchain.tokens), 200

@app.route('/balance/<address>', methods=['GET'])
def get_balance(address):
    """
    Get Address Balance (All Tokens)
    ---
    parameters:
      - name: address
        in: path
        type: string
        required: true
    responses:
      200:
        description: Balance
        schema:
          type: object
          properties:
            address:
              type: string
            balances:
              type: object
    """
    # Iterate through all tokens and get balance for this address
    user_balances = {}
    for symbol in blockchain.tokens:
        bal = blockchain.balance_of(address, symbol)
        if bal > 0:
            user_balances[symbol] = bal
            
    # Always include MCT even if 0
    if "MCT" not in user_balances:
        user_balances["MCT"] = blockchain.balance_of(address, "MCT")

    response = {
        'address': address,
        'balances': user_balances
    }
    return jsonify(response), 200

@app.route('/approve', methods=['POST'])
def approve():
    """
    Approve spender
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - owner
            - spender
            - amount
    responses:
      200:
        description: Approved
    """
    values = request.get_json()
    required = ['owner', 'spender', 'amount']
    if not all(k in values for k in required):
        return 'Missing values', 400

    blockchain.approve(values['owner'], values['spender'], values['amount'])
    return jsonify({'message': 'Approval successful'}), 200

@app.route('/transferFrom', methods=['POST'])
def transfer_from():
    """
    Transfer tokens using allowance
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - sender
            - recipient
            - amount
            - spender
    responses:
      201:
        description: Transaction created
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['sender', 'recipient', 'amount', 'spender']
    if not all(k in values for k in required):
        return 'Missing values', 400

    index = blockchain.transfer_from(values['sender'], values['recipient'], values['amount'], values['spender'])
    
    if index == False:
        return 'Transfer failed (Check balance or allowance)', 400

    response = {'message': f'Transaction will be added to Block {index}'}
    return jsonify(response), 201

# --- Advanced Features Endpoints ---

@app.route('/token/create', methods=['POST'])
def create_token():
    """
    Create a new Altcoin
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - symbol
            - name
            - supply
            - owner
    responses:
      201:
        description: Token created
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['symbol', 'name', 'supply', 'owner']
    if not all(k in values for k in required):
        return 'Missing values', 400

    success, result = blockchain.create_token(values['symbol'], values['name'], values['supply'], values['owner'])
    
    if not success:
        return f'Error: {result}', 400

    response = {'message': f'Token Creation transaction added to Block {result}'}
    return jsonify(response), 201

@app.route('/contract/register', methods=['POST'])
def register_contract():
    """
    Register a Digital Contract
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - owner
            - data
            - metadata
    responses:
      201:
        description: Contract registered
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['owner', 'data', 'metadata']
    if not all(k in values for k in required):
        return 'Missing values', 400

    success, result = blockchain.register_contract(values['owner'], values['data'], values['metadata'])

    if not success:
        return f'Error: {result}', 400

    response = {'message': f'Contract Registration transaction added to Block {result}'}
    return jsonify(response), 201

@app.route('/stake', methods=['POST'])
def stake():
    """
    Stake MCT Coins
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - address
            - amount
    responses:
      201:
        description: Staked
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['address', 'amount']
    if not all(k in values for k in required):
        return 'Missing values', 400

    success, result = blockchain.stake_coins(values['address'], values['amount'])

    if not success:
        return f'Error: {result}', 400

    response = {'message': f'Stake transaction added to Block {result}'}
    return jsonify(response), 201

@app.route('/unstake', methods=['POST'])
def unstake():
    """
    Unstake MCT Coins and Claim Rewards
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - address
            - amount
    responses:
      201:
        description: Unstaked
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['address', 'amount']
    if not all(k in values for k in required):
        return 'Missing values', 400

    success, result = blockchain.unstake_coins(values['address'], values['amount'])

    if not success:
        return f'Error: {result}', 400

    response = {'message': f'Unstake transaction added to Block {result}'}
    return jsonify(response), 201

@app.route('/state', methods=['GET'])
def get_state():
    """
    Get Full Blockchain State
    ---
    responses:
      200:
        description: Full State
    """
    response = {
        'tokens': blockchain.tokens,
        'contracts': blockchain.contracts,
        'stakes': blockchain.stakes,
        'balances': blockchain.balances
    }
    return jsonify(response), 200

@app.route('/faucet', methods=['POST'])
def faucet():
    """
    Request Free MCT from Faucet
    ---
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - address
    responses:
      201:
        description: Faucet transaction created
      400:
        description: Failed
    """
    values = request.get_json()
    required = ['address']
    if not all(k in values for k in required):
        return 'Missing values', 400

    recipient = values['address']
    amount = 100 # Give 100 MCT

    # Create transaction from Faucet to Recipient
    index = blockchain.new_transaction(
        sender="network_faucet",
        recipient=recipient,
        amount=amount
    )

    if index == -1:
         return 'Faucet Empty or Error', 400

    response = {'message': f'Faucet sent {amount} MCT to {recipient}. Transaction will be added to Block {index}'}
    return jsonify(response), 201

def resolve_conflicts_wrapper():
    """
    This is our Consensus Algorithm, it resolves conflicts
    by replacing our chain with the longest one in the network.
    :return: <bool> True if our chain was replaced, False if not
    """
    neighbours = blockchain.nodes
    new_chain = None

    # We're only looking for chains longer than ours
    max_length = len(blockchain.chain)

    # Grab and verify the chains from all the nodes in our network
    for node in neighbours:
        try:
            response = requests.get(f'http://{node}/chain')

            if response.status_code == 200:
                length = response.json()['length']
                chain = response.json()['chain']

                # Check if the length is longer and the chain is valid
                if length > max_length and blockchain.valid_chain(chain):
                    max_length = length
                    new_chain = chain
        except requests.exceptions.RequestException:
            continue

    # Replace our chain if we discovered a new, valid chain longer than ours
    if new_chain:
        blockchain.chain = new_chain
        return True

    return False

# --- Background Tasks ---

def mining_task():
    """
    Continuously mines new blocks.
    """
    while True:
        # Resolve conflicts first to ensure we are mining on the longest chain
        resolve_conflicts_wrapper()
        
        # Mine
        with app.app_context():
            # We can just call the logic directly instead of the route
            last_block = blockchain.last_block
            last_proof = last_block['proof']
            proof = blockchain.proof_of_work(last_proof)

            blockchain.new_transaction(
                sender="0",
                recipient=node_identifier,
                amount=1,
            )

            previous_hash = blockchain.hash(last_block)
            blockchain.new_block(proof, previous_hash)
            logger.info(f"[{node_identifier}] Mined block {blockchain.last_block['index']}")
        
        # Sleep a bit to simulate time and not burn CPU instantly
        time.sleep(random.randint(1, 5))

def transaction_task():
    """
    Generates random transactions.
    """
    while True:
        time.sleep(random.randint(2, 10))
        sender = str(uuid4())[:8]
        recipient = str(uuid4())[:8]
        amount = random.randint(1, 100)
        blockchain.new_transaction(sender, recipient, amount)
        logger.info(f"[{node_identifier}] Generated transaction: {sender} -> {recipient} : {amount}")

if __name__ == '__main__':
    from argparse import ArgumentParser

    parser = ArgumentParser()
    parser.add_argument('-p', '--port', default=5000, type=int, help='port to listen on')
    args = parser.parse_args()
    port = args.port

    # Start background threads
    t_mine = threading.Thread(target=mining_task)
    t_mine.daemon = True
    t_mine.start()

    t_trans = threading.Thread(target=transaction_task)
    t_trans.daemon = True
    t_trans.start()

    app.run(host='0.0.0.0', port=port)
