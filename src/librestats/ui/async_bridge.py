"""Asynchronous callback bridge for LibreOffice UNO."""

import unohelper

from com.sun.star.awt import XCallback
from librestats.context import get_context, invoke


class AsyncBridge(unohelper.Base, XCallback):
    """Schedule callbacks through the LibreOffice event queue."""

    def __init__(self, callback):
        self.callback = callback
        self.active = True

        self.context = get_context()
        ctx = self.context.getComponentContext()

        self.service = (
            ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.awt.AsyncCallback",
                ctx,
            )
        )

        if self.service is None:
            raise RuntimeError("UNO AsyncCallback unavailable.")

    def schedule(self):
        if self.active:
            self.service.addCallback(self, None)

    def notify(self, data):
        if self.active:
            invoke(self.context, self.callback)

    def close(self):
        self.active = False
        self.callback = None
        self.context = None
