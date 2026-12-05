"""Memory-safe head/tail sampling for very large result streams.

`HeadTailSampler` lets the UI show "first N / last N" of a result set that may be far
too large to hold in memory, while the full set is streamed straight to disk — the
*only* things ever kept in memory are the first N items (a plain list) and the last N
items seen so far (a bounded deque), regardless of whether the stream has a thousand
items or a hundred million.
"""
from __future__ import annotations

from collections import deque
from typing import Iterable, Iterator


class HeadTailSampler:
    def __init__(self, n: int):
        self.n = max(0, int(n))
        self.head: list[str] = []
        self.tail: deque = deque(maxlen=self.n or None)
        self.count = 0

    def wrap(self, items: Iterable[str]) -> Iterator[str]:
        """Pass items through unchanged while recording the running head/tail sample."""
        for item in items:
            self.count += 1
            if len(self.head) < self.n:
                self.head.append(item)
            if self.n:
                self.tail.append(item)
            yield item

    def tail_list(self) -> list[str]:
        return list(self.tail)

    def combined_preview(self) -> list[str]:
        """Head followed by tail, with no duplication when the stream was short enough
        that head and tail overlap or are identical (count <= n)."""
        if self.count <= self.n:
            return list(self.head)
        return list(self.head) + self.tail_list()


def should_guard(estimate: int | None, threshold: int) -> bool:
    """True when a generation run is large enough (or of unknown size) that it should
    go through the file-streaming safety path instead of being held in memory."""
    return estimate is None or estimate > threshold
