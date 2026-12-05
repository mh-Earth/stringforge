"""Background generation worker (QThread) so the GUI thread never blocks.

Supports: progress updates, cooperative cancellation, chunked emission (so a huge
result set is streamed into the UI/model instead of collected as one giant list),
and direct-to-file streaming for runs too large to safely hold in memory — see
ui/guarded_generation.py, which decides which path a given run takes.
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable, Iterator

from PySide6.QtCore import QObject, QThread, Signal

from core.export_manager import export as export_items
from core.preview import HeadTailSampler


class GenerationWorker(QObject):
    chunk_ready = Signal(list)          # list[str] of new results (in-memory path only)
    progress = Signal(int, object)      # (count_so_far, total_or_None)
    finished = Signal(int, str)         # (total_count, message)  — in-memory path
    stream_finished = Signal(int, str, list, list)  # (total_count, message, head, tail) — file path
    failed = Signal(str)

    CHUNK_SIZE = 500

    def __init__(self, iterator_factory: Callable[[], Iterator[str]], total: int | None = None,
                 stream_to_file: Path | None = None, stream_format: str = "txt",
                 preview_n: int = 100):
        super().__init__()
        self._iterator_factory = iterator_factory
        self._total = total
        self._cancelled = False
        self._stream_to_file = stream_to_file
        self._stream_format = stream_format
        self._preview_n = preview_n

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            it = self._iterator_factory()
        except Exception as exc:  # noqa: BLE001 — surface any validation/generation error to the UI
            self.failed.emit(str(exc))
            return

        count = 0
        if self._stream_to_file:
            sampler = HeadTailSampler(self._preview_n)

            def gen():
                nonlocal count
                for s in sampler.wrap(it):
                    if self._cancelled:
                        break
                    count = sampler.count
                    if count % self.CHUNK_SIZE == 0:
                        self.progress.emit(count, self._total)
                    yield s
            try:
                written = export_items(gen(), self._stream_to_file, self._stream_format)
            except Exception as exc:  # noqa: BLE001
                self.failed.emit(str(exc))
                return
            msg = "Cancelled (partial file written)" if self._cancelled else "Done"
            self.stream_finished.emit(written, msg, sampler.head, sampler.tail_list())
            return

        buffer: list[str] = []
        for s in it:
            if self._cancelled:
                break
            buffer.append(s)
            count += 1
            if len(buffer) >= self.CHUNK_SIZE:
                self.chunk_ready.emit(buffer)
                buffer = []
                self.progress.emit(count, self._total)
        if buffer:
            self.chunk_ready.emit(buffer)
        msg = "Cancelled" if self._cancelled else "Done"
        self.finished.emit(count, msg)


class WorkerHandle:
    """Owns the QThread + worker pair and wires signals for a caller."""

    def __init__(self, iterator_factory, total=None, stream_to_file=None, stream_format="txt",
                 preview_n=100):
        self.thread = QThread()
        self.worker = GenerationWorker(iterator_factory, total, stream_to_file, stream_format,
                                       preview_n)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.stream_finished.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)

    def start(self):
        self.thread.start()

    def cancel(self):
        self.worker.cancel()

    def wait(self, ms: int = 5000):
        self.thread.wait(ms)
