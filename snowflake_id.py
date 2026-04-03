"""
Gerador de IDs estilo Snowflake (64 bits), mesmo padrão usado em escala
por Twitter, Discord, Instagram (variações internas seguem a mesma ideia).

Estrutura do ID:
  [63] reservado (0)
  [22-62] timestamp em ms desde EPOCH_CUSTOM (41 bits)
  [17-21] datacenter_id (5 bits, 0–31)
  [12-16] worker_id (5 bits, 0–31)
  [0-11] sequência no mesmo ms (12 bits, 0–4095)

Capacidade teórica: até 4096 IDs por milissegundo por par (datacenter, worker).
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass


# Epoch fixo para maximizar anos úteis no campo de 41 bits (~69 anos a partir daqui)
EPOCH_MS = 1_577_836_800_000  # 2020-01-01 00:00:00 UTC em ms

TIMESTAMP_BITS = 41
DATACENTER_BITS = 5
WORKER_BITS = 5
SEQUENCE_BITS = 12

MAX_DATACENTER = (1 << DATACENTER_BITS) - 1
MAX_WORKER = (1 << WORKER_BITS) - 1
MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1

WORKER_SHIFT = SEQUENCE_BITS
DATACENTER_SHIFT = SEQUENCE_BITS + WORKER_BITS
TIMESTAMP_SHIFT = SEQUENCE_BITS + WORKER_BITS + DATACENTER_BITS


@dataclass(frozen=True)
class SnowflakeParts:
    """Decomposição de um ID para debug/auditoria."""

    timestamp_ms: int
    datacenter_id: int
    worker_id: int
    sequence: int

    @classmethod
    def from_int(cls, snowflake_id: int) -> SnowflakeParts:
        sequence = snowflake_id & MAX_SEQUENCE
        worker_id = (snowflake_id >> WORKER_SHIFT) & MAX_WORKER
        datacenter_id = (snowflake_id >> DATACENTER_SHIFT) & MAX_DATACENTER
        ts = (snowflake_id >> TIMESTAMP_SHIFT) + EPOCH_MS
        return cls(
            timestamp_ms=ts,
            datacenter_id=datacenter_id,
            worker_id=worker_id,
            sequence=sequence,
        )


class SnowflakeGenerator:
    """
    Gera IDs únicos monotonicamente crescentes no mesmo processo/worker,
    desde que o relógio não volte (NTP). Thread-safe.
    """

    __slots__ = (
        "_datacenter_id",
        "_worker_id",
        "_sequence",
        "_last_ts",
        "_lock",
    )

    def __init__(self, worker_id: int, datacenter_id: int = 0) -> None:
        if not 0 <= worker_id <= MAX_WORKER:
            raise ValueError(f"worker_id deve estar em 0..{MAX_WORKER}")
        if not 0 <= datacenter_id <= MAX_DATACENTER:
            raise ValueError(f"datacenter_id deve estar em 0..{MAX_DATACENTER}")

        self._datacenter_id = datacenter_id
        self._worker_id = worker_id
        self._sequence = 0
        self._last_ts = -1
        self._lock = threading.Lock()

    def next_id(self) -> int:
        with self._lock:
            now = _current_ms()

            if now < self._last_ts:
                raise RuntimeError(
                    "Relógio retrocedeu em relação ao último ID; "
                    "aguarde ou use outro worker."
                )

            if now == self._last_ts:
                self._sequence = (self._sequence + 1) & MAX_SEQUENCE
                if self._sequence == 0:
                    now = _wait_next_ms(self._last_ts)
            else:
                self._sequence = 0

            self._last_ts = now

            ts_rel = now - EPOCH_MS
            if ts_rel < 0 or ts_rel >= (1 << TIMESTAMP_BITS):
                raise OverflowError("Timestamp fora do intervalo de 41 bits.")

            return (
                (ts_rel << TIMESTAMP_SHIFT)
                | (self._datacenter_id << DATACENTER_SHIFT)
                | (self._worker_id << WORKER_SHIFT)
                | self._sequence
            )


def _current_ms() -> int:
    return int(time.time() * 1000)


def _wait_next_ms(last_ts: int) -> int:
    """Espera ativa até o próximo ms quando a sequência estoura no mesmo tick."""
    while True:
        now = _current_ms()
        if now > last_ts:
            return now
        time.sleep(0.0005)
