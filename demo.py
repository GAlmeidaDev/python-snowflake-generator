"""
Exemplos: geração em massa, decomposição do ID e ordem temporal.
"""

from __future__ import annotations

import time

from snowflake_id import SnowflakeGenerator, SnowflakeParts, EPOCH_MS


def main() -> None:
    gen = SnowflakeGenerator(worker_id=1, datacenter_id=0)

    n = 1_000_000
    t0 = time.perf_counter()
    ids = [gen.next_id() for _ in range(n)]
    elapsed = time.perf_counter() - t0

    print(f"Gerados {n:,} IDs em {elapsed:.3f}s ({n / elapsed:,.0f} IDs/s)")
    print(f"Únicos: {len(set(ids)) == n}")
    print(f"Crescente: {ids == sorted(ids)}")
    print()

    sample = ids[0]
    parts = SnowflakeParts.from_int(sample)
    print("Exemplo de ID e partes:")
    print(f"  id (int): {sample}")
    print(f"  timestamp_ms: {parts.timestamp_ms} (epoch custom: {EPOCH_MS})")
    print(f"  datacenter: {parts.datacenter_id}, worker: {parts.worker_id}, seq: {parts.sequence}")


if __name__ == "__main__":
    main()
