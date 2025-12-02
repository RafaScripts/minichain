# System Architecture

## Overview
MiniChain is a distributed blockchain system designed to demonstrate core blockchain concepts alongside modern features like ERC-20 tokens, Altcoins, and Hybrid Consensus.

## Hybrid Consensus Mechanism
MiniChain uses a unique combination of **Proof of Work (PoW)** and **Proof of Validation (PoV)** to secure the network.

### 1. Proof of Work (The Engine)
*   **Algorithm**: SHA-256.
*   **Purpose**: Sybil resistance and randomness in block production.
*   **Difficulty**: Dynamic, adjusting every 5 blocks to maintain a 10-second interval.

### 2. Proof of Validation (The Steering Wheel)
*   **Staking**: Users must lock (stake) their MCT tokens to become **Validators**.
*   **Rule**: `can_mine(address)` returns `True` only if `stake[address] > 0`.
*   **Effect**: A miner with infinite hash rate but 0 stake cannot produce valid blocks. This aligns the miner's incentives with the network's health.

## State Management (Multi-Asset)
Unlike simple blockchains that track a single balance, MiniChain tracks:
*   **Tokens**: Registry of all created Altcoins.
*   **Balances**: Nested dictionary `{ symbol: { address: amount } }`.
*   **Contracts**: Registry of immutable digital contracts/NFTs.
*   **Stakes**: Amount of MCT locked by each address.

## Data Flow

1.  **Transaction**: User signs tx -> Node Pool.
2.  **Validation**:
    *   Is the sender a Validator? (For advanced actions like creating tokens).
    *   Does the sender have balance?
3.  **Mining**:
    *   Miner requests work.
    *   **Check**: Is Miner a Validator? (Has Stake?)
    *   If Yes -> Solve PoW -> Publish Block.
4.  **Consensus**: Nodes accept block if PoW is valid AND Miner had Stake at that block height.
