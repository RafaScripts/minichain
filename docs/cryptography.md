# Criptografia e Proof of Work

A segurança e imutabilidade da blockchain dependem fortemente de funções hash criptográficas.

## SHA-256

Utilizamos o algoritmo **SHA-256** (Secure Hash Algorithm 256-bit).

*   **Propriedade**: É determinístico (mesma entrada = mesma saída), mas é computacionalmente inviável reverter a saída para descobrir a entrada.
*   **Uso**: Cada bloco contém o hash do bloco anterior (`previous_hash`). Isso cria o elo da corrente. Se alguém alterar um dado em um bloco antigo, o hash desse bloco muda, invalidando o elo com o bloco seguinte e quebrando toda a cadeia subsequente.

## Proof of Work (PoW)

O Proof of Work é o mecanismo que evita spam e ataques de negação de serviço, além de garantir que a criação de blocos tenha um custo computacional.

### O Desafio
O algoritmo exige que o minerador encontre um número arbitrário (`nonce`) tal que, quando hashado junto com o bloco anterior e a prova anterior, o resultado comece com uma quantidade específica de zeros.

```python
hash(last_proof + proof) -> "0000..."
```

*   **Dificuldade**: Ajustada pela quantidade de zeros exigida. Neste projeto, usamos 4 zeros para facilitar a demonstração.
*   **Verificação**: Encontrar o nonce é difícil (requer força bruta/tentativa e erro), mas verificar se ele é válido é trivial (basta uma operação de hash).

### Implementação
No arquivo `blockchain.py`:

```python
def proof_of_work(self, last_proof):
    proof = 0
    while self.valid_proof(last_proof, proof) is False:
        proof += 1
    return proof
```

Isso simula o "trabalho" que as máquinas realizam para sustentar a rede.
