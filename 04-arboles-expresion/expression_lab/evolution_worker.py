"""Trabajo cancelable fuera del hilo de la interfaz."""
from threading import Event

from PySide6.QtCore import QThread, Signal

from .evolution import EvolutionCancelled, SymbolicRegressor


class EvolutionWorker(QThread):
    generation_ready = Signal(object)
    phase_changed = Signal(str)
    result_ready = Signal(bool)
    failed = Signal(str)

    def __init__(self, dataset, config, initial=None, parent=None):
        super().__init__(parent)
        self.dataset, self.config, self.initial = dataset, config, initial
        self.stopped = Event()
        self.resumed = Event()
        self.resumed.set()
        self.await_frame = False
        self.frame = Event()

    def checkpoint(self):
        while not self.resumed.wait(.05):
            if self.stopped.is_set(): raise EvolutionCancelled()
        if self.stopped.is_set(): raise EvolutionCancelled()

    def pause(self, paused):
        if paused: self.resumed.clear()
        else: self.resumed.set()

    def stop(self):
        self.stopped.set()
        self.resumed.set()
        self.frame.set()

    def frame_shown(self):
        self.frame.set()

    def publish(self, generation):
        self.frame.clear()
        self.generation_ready.emit(generation)
        if self.await_frame:
            while not self.frame.wait(.05): self.checkpoint()
        self.checkpoint()

    def run(self):
        try:
            engine = SymbolicRegressor(self.dataset, self.config, self.initial)
            engine.run(self.publish, self.checkpoint, self.phase_changed.emit)
            self.result_ready.emit(False)
        except EvolutionCancelled:
            self.result_ready.emit(True)
        except Exception as exc:
            self.failed.emit(str(exc))
