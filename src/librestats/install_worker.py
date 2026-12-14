"""Background scientific installation worker."""

import logging
from queue import Queue
from threading import Thread, Event
from time import monotonic

from librestats.installer import install_runtime


HEARTBEAT_SECONDS = 2.0


class InstallationWorker:
    """Run installation without interacting with the GUI."""

    def __init__(self, program_dir=None, on_event=None, *, repair=False):
        self.repair = repair
        self.program_dir = program_dir
        self.on_event = on_event
        self.events = Queue()
        self.thread = None

    def start(self, *, consent=False):
        if consent is not True:
            raise RuntimeError("Explicit user consent is required.")

        if self.thread is not None:
            raise RuntimeError("Installation worker already started.")

        self.thread = Thread(
            target=self._run,
            name="LibreStatsInstaller",
            daemon=False,
        )

        self.thread.start()

    def _emit(self, event):
        self.events.put(event)

        if self.on_event is not None:
            try:
                self.on_event()
            except Exception:
                # A presentation callback must not turn a successful
                # scientific transaction into a failed installation.
                logging.getLogger(__name__).exception("GUI notification failed")

    def _progress(self, value, message):
        self._emit(("progress", (value, message)))

    def _run(self):
        stop = Event()
        started = monotonic()

        def heartbeat():
            while not stop.wait(HEARTBEAT_SECONDS):
                self._emit(("activity", int(monotonic() - started)))

        ticker = Thread(target=heartbeat, name="LibreStatsActivity", daemon=True)
        ticker.start()
        try:
            result = install_runtime(
                self.program_dir,
                consent=True,
                progress=self._progress,
                **({"repair": True} if self.repair else {}),
            )
        except Exception as exc:
            terminal = ("error", str(exc))
        else:
            terminal = ("success", result)
        finally:
            stop.set()
            ticker.join()
        self._emit(terminal)

    def is_running(self):
        return (
            self.thread is not None
            and self.thread.is_alive()
        )
