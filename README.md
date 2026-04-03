# Gerador de IDs estilo Snowflake (64 bits)

Implementação educacional de IDs únicos **ordenáveis por tempo**, no padrão **Snowflake** (popularizado pelo Twitter). Grandes serviços usam ideias semelhantes; **não há afiliação com Instagram ou Meta** — o nome da pasta é apenas contexto histórico.

## O que faz

- Gera inteiros de **64 bits** que crescem ao longo do tempo (útil para índices e ordenação sem consultar a base).
- **Thread-safe** num único processo.
- Até **4096 IDs por milissegundo** por combinação `(datacenter_id, worker_id)`.

## Layout do ID

| Campo           | Bits | Intervalo   |
|-----------------|------|-------------|
| Timestamp (ms)  | 41   | ~69 anos desde o epoch |
| `datacenter_id` | 5    | 0–31        |
| `worker_id`     | 5    | 0–31        |
| Sequência       | 12   | 0–4095      |

Epoch padrão: **2020-01-01 00:00:00 UTC** (`EPOCH_MS` em `snowflake_id.py`).

## Requisitos

- **Python 3.9+** (recomendado; 3.7+ costuma funcionar)

Sem dependências externas.

## Uso rápido

```python
from snowflake_id import SnowflakeGenerator, SnowflakeParts

gen = SnowflakeGenerator(worker_id=1, datacenter_id=0)
uid = gen.next_id()

parts = SnowflakeParts.from_int(uid)
print(parts.timestamp_ms, parts.worker_id, parts.sequence)
```

## Demo

```bash
python3 demo.py
```

Gera 1 milhão de IDs e verifica unicidade e ordem crescente.

## Produção (resumo)

1. Cada par `(datacenter_id, worker_id)` deve ser **único** entre todos os processos que geram IDs ao mesmo tempo.
2. O relógio do sistema **não deve retroceder** em relação ao último ID (NTP); caso contrário o gerador levanta erro.
3. O Instagram documentou uma variante **dentro do PostgreSQL** (shard + sequence em PL/pgSQL), não este layout exato. Referência: [Sharding & IDs at Instagram](https://instagram-engineering.com/sharding-ids-at-instagram-1cf5a71e5a5c).

## Licença

Se fores publicar no GitHub, acrescenta um ficheiro `LICENSE` (por exemplo MIT) à tua escolha.
