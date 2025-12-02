# Wallet Usage Guide

The `wallet.py` tool is your gateway to interacting with the MiniChain network.

## Setup
Ensure you have Python installed and the `requests` library:
```bash
pip install requests
```

## Launching
Run the wallet from the project root:
```bash
python wallet.py
```
*On first run, it will generate a unique address and save it to `wallet.dat`.*

## Features

### 1. Mining (Earn MCT)
*   **Single Block**: Mines one block. Good for testing.
*   **Continuous Loop**: Turns your computer into a miner. It will keep mining blocks and earning rewards (1 MCT per block) until you stop it (CTRL+C).
*   *Note: As difficulty increases, mining will take longer.*

### 2. Transferring Tokens
Send MCT to another user.
*   **Recipient**: The address of the person you are paying.
*   **Amount**: How many tokens to send.

### 3. ERC-20 Advanced Features
*   **Approve**: Authorize another address (Spender) to move tokens from your account up to a limit.
*   **TransferFrom**: Move tokens from a Sender to a Recipient, using an allowance you were given.

## Troubleshooting
*   **"Could not connect to node"**: Ensure your Docker cluster is running (`docker-compose up`) and accessible at `http://localhost:5001`.
