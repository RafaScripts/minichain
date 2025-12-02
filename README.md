# MiniChain: Python Blockchain with ERC-20 & Hybrid Consensus

A complete, educational blockchain implementation in Python, featuring **ERC-20 token standards**, **Hybrid Consensus (PoW + PoV)**, a **CLI Wallet**, and a **Modern Web Dashboard**.

## Key Features

*   **Hybrid Consensus (PoW + PoV)**:
    *   **Proof of Work**: Miners solve cryptographic puzzles (SHA-256).
    *   **Proof of Validation (Staking)**: Only users with **Staked MCT** are allowed to mine blocks. This prevents 51% attacks from non-invested actors.
    *   **Dynamic Difficulty**: Automatically adjusts to target a 10-second block time.
*   **Advanced Asset Management**:
    *   **Altcoins**: Create your own custom tokens (e.g., LEO Coin).
    *   **Digital Contracts**: Register unique documents/NFTs on-chain.
*   **ERC-20 Token Standard**:
    *   Native support for **MiniChain Token (MCT)**.
    *   Implements `balanceOf`, `transfer`, `approve`, `allowance`, and `transferFrom`.
*   **Node API**:
    *   RESTful API built with Flask.
    *   Swagger UI documentation (`/apidocs`).
*   **CLI Wallet**:
    *   Manage keys, check balances, mine, stake, and transfer assets.
*   **Web Dashboard**:
    *   **Tabs**: Explorer, Wallet, Factory (Altcoins), Contracts, Staking.
    *   Real-time visualization of the network state.

## Quick Start

### Prerequisites
*   Docker & Docker Compose
*   Python 3.9+ (for local wallet usage)

### Running the Network
1.  Start the cluster:
    ```bash
    docker-compose up --build
    ```
2.  Access the **Dashboard**: [http://localhost:8080](http://localhost:8080)

### How to Mine (Important!)
Since this is a **Hybrid Consensus** chain, you cannot mine immediately. You must first acquire stake.
1.  **Bootstrap**: The genesis block gives initial supply to the system.
2.  **Stake**: Use the Wallet or Dashboard to Stake MCT.
    *   *Note: In a real scenario, you'd buy MCT. Here, for testing, you might need to disable the check temporarily or use a pre-funded genesis address.*
    *   *Dev Note*: The current implementation enforces `get_stake > 0`. Ensure you have a way to get initial stake!

## Architecture

*   **`app/blockchain.py`**: Core logic including Multi-Asset State and Hybrid Consensus.
*   **`app/node.py`**: API layer enforcing Staked Mining.
*   **`wallet.py`**: Client tool.

## Documentation
*   [Architecture & Consensus](docs/architecture.md)
*   [API Reference](docs/api.md)
*   [Cryptography & PoW](docs/cryptography.md)
*   [Wallet Guide](docs/wallet.md)
