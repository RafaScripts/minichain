# API Documentation

The MiniChain Node API is built with Flask and documented using Swagger.

**Base URL**: `http://localhost:5001` (for Node 1)
**Swagger UI**: `http://localhost:5001/apidocs`

## Endpoints

### Blockchain Operations

#### `GET /chain`
Returns the full blockchain and its length.
*   **Response**: `{ "chain": [...], "length": int }`

#### `GET /mine`
Triggers the mining of a new block.
*   **Query Params**: `miner_address` (Optional) - Address to receive the mining reward.
*   **Response**: `{ "message": "New Block Forged", "index": int, "transactions": [...], "proof": int, "previous_hash": str }`

#### `POST /nodes/register`
Registers new peer nodes.
*   **Body**: `{ "nodes": ["http://192.168.0.5:5000"] }`

#### `GET /nodes/resolve`
Runs the consensus algorithm to resolve conflicts.

### ERC-20 Token Operations

#### `GET /token/info`
Returns token metadata.
*   **Response**: `{ "name": "MiniChain Token", "symbol": "MCT", "decimals": 18, "total_supply": int }`

#### `GET /balance/<address>`
Returns the balance of a specific address.
*   **Response**: `{ "address": str, "balance": int }`

#### `POST /transactions/new` (Transfer)
Creates a new transaction (Standard Transfer).
*   **Body**: `{ "sender": str, "recipient": str, "amount": int }`
*   **Response**: `{ "message": "Transaction will be added to Block X" }`

#### `POST /approve`
Approves a spender to spend tokens on your behalf.
*   **Body**: `{ "owner": str, "spender": str, "amount": int }`

#### `POST /transferFrom`
Transfers tokens from one address to another using an allowance.
*   **Body**: `{ "sender": str, "recipient": str, "amount": int, "spender": str }`
