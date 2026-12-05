"""Shared "is this run safe to hold in memory?" controller, used by every generate
button in the app (generator pages, Custom Pattern Builder, Combination Generator).

The decision: if the generator can't estimate the output size up front, or the estimate
is above the configurable threshold (Settings -> Generation limits), the run streams
straight to a file the user picks instead of being collected into memory — with only a
small head/tail sample (also configurable) ever held on screen. This is what actually
prevents the RAM-exhaustion crash; everything else here is just wiring and messaging
around that one decision.

IMPORTANT: this class must be a QObject (not a plain Python object). Its methods are
connected as slots to signals emitted from a background QThread (see ui/worker.py).
Qt only safely marshals such a signal back onto the receiver's own thread (a "queued
connection") when the receiver is a real QObject with thread affinity; a plain Python
object doesn't have that, so the slot would instead run directly on the worker thread.
From there, touching Qt widgets/models (ResultsPanel, QProgressBar, ...) or creating a
QMessageBox is undefined behavior in Qt and can crash the process with a native
segmentation fault rather than a catchable Python exception — which is exactly what
was happening before this class inherited from QObject.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QFileDialog, QMessageBox

from core.app_settings import get_large_result_threshold, get_preview_sample_size
from core.preview import should_guard
from ui.worker import WorkerHandle

_FILTER_TO_FORMAT = {"Text (*.txt)": "txt", "CSV (*.csv)": "csv", "JSON (*.json)": "json"}
_SAVE_FILTER = "Text (*.txt);;CSV (*.csv);;JSON (*.json)"


def _format_for_path(path_str: str, chosen_filter: str) -> str:
    ext = Path(path_str).suffix.lower().lstrip(".")
    if ext in ("txt", "csv", "json"):
        return ext
    return _FILTER_TO_FORMAT.get(chosen_filter, "txt")


class GuardedGenerationController(QObject):
    def __init__(self, parent, db, results_panel, progress_bar, status_label,
                 generate_button, cancel_button, generator_id: str):
        # parent is passed to QObject too: this ties the controller's lifetime (and,
        # just as importantly, its thread affinity) to the page that owns it.
        super().__init__(parent)
        self._parent_widget = parent
        self.db = db
        self.results = results_panel
        self.progress = progress_bar
        self.status_label = status_label
        self.generate_button = generate_button
        self.cancel_button = cancel_button
        self.generator_id = generator_id
        self._handle: WorkerHandle | None = None

    # -- public API ----------------------------------------------------------
    def start(self, estimate: int | None, iterator_factory, history_params: dict | None = None):
        self._history_params = history_params or {}
        threshold = get_large_result_threshold(self.db)
        if should_guard(estimate, threshold):
            self._start_guarded(estimate, iterator_factory, threshold)
        else:
            self._start_in_memory(estimate, iterator_factory)

    def cancel(self):
        if self._handle:
            self._handle.cancel()
            self.status_label.setText("Cancelling…")

    # -- the safety-guarded (file-streaming) path -----------------------------
    def _start_guarded(self, estimate, iterator_factory, threshold):
        if estimate is None:
            size_desc = "This run's size can't be estimated ahead of time, so it could be very large."
        else:
            size_desc = f"This run is estimated at {estimate:,} results (above the {threshold:,} safety threshold)."
        preview_n = get_preview_sample_size(self.db)
        answer = QMessageBox.question(
            self._parent_widget, "Large result set",
            f"{size_desc}\n\n"
            f"Holding that many results in memory could exhaust your RAM and crash "
            f"STRINGFORGE. Instead, STRINGFORGE will stream every result directly to a "
            f"file you choose, and show only a preview here (the first {preview_n:,} and "
            f"last {preview_n:,} results).\n\n"
            f"Continue and choose a file?",
            QMessageBox.Yes | QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        path_str, chosen_filter = QFileDialog.getSaveFileName(self._parent_widget, "Save results to file",
                                                               "results.txt", _SAVE_FILTER)
        if not path_str:
            return
        fmt = _format_for_path(path_str, chosen_filter)

        self.results.clear()
        self.progress.setVisible(True)
        self.progress.setRange(0, estimate or 0)
        self.generate_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.status_label.setText(f"Streaming results to {path_str} …")

        handle = WorkerHandle(iterator_factory, total=estimate, stream_to_file=Path(path_str),
                              stream_format=fmt, preview_n=preview_n)
        self._handle = handle
        self._stream_path = path_str
        self._stream_format = fmt
        handle.worker.progress.connect(self._on_progress)
        handle.worker.stream_finished.connect(self._on_stream_finished)
        handle.worker.failed.connect(self._on_failed)
        handle.start()

    def _on_stream_finished(self, count, message, head, tail):
        self.progress.setVisible(False)
        self.generate_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        preview_n = get_preview_sample_size(self.db)
        if count <= len(head):
            self.results.set_all(head)
            shown_desc = f"all {count:,} result(s)"
        else:
            self.results.set_all(list(head) + list(tail))
            shown_desc = f"the first {len(head):,} and last {len(tail):,} of {count:,} result(s)"
        self.status_label.setText(
            f"{message} — {count:,} result(s) written to {self._stream_path}. "
            f"Showing {shown_desc} here as a preview.")
        try:
            self.db.save_session(self.generator_id, self._history_params, count)
            self.db.record_export(self._stream_path, self._stream_format, count)
        except Exception:
            pass  # history/export logging is best-effort; must never break the UI
        if count > 0:
            QMessageBox.information(
                self._parent_widget, "Generation complete",
                f"Wrote {count:,} result(s) to:\n{self._stream_path}\n\n"
                f"Showing {shown_desc} in the results panel. The full set is in the file above.")

    # -- the normal in-memory (chunked) path --------------------------------
    def _start_in_memory(self, estimate, iterator_factory):
        self.results.clear()
        self.progress.setVisible(True)
        self.progress.setRange(0, estimate or 0)
        self.generate_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.status_label.setText("Generating…")

        handle = WorkerHandle(iterator_factory, total=estimate)
        self._handle = handle
        handle.worker.chunk_ready.connect(self.results.add_chunk)
        handle.worker.progress.connect(self._on_progress)
        handle.worker.finished.connect(self._on_finished)
        handle.worker.failed.connect(self._on_failed)
        handle.start()

    def _on_finished(self, count, message):
        self.progress.setVisible(False)
        self.generate_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.status_label.setText(f"{message} — {count:,} result(s).")
        try:
            self.db.save_session(self.generator_id, self._history_params, count)
        except Exception:
            pass

    # -- shared -------------------------------------------------------------
    def _on_progress(self, count, total):
        if total:
            self.progress.setRange(0, total)
            self.progress.setValue(min(count, total))
        self.status_label.setText(f"{count:,} generated…")

    def _on_failed(self, message):
        self.progress.setVisible(False)
        self.generate_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.status_label.setText("Failed.")
        QMessageBox.critical(self._parent_widget, "Generation failed", message)
