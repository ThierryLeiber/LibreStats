"""Protect the owning Calc document and LibreOffice during installation."""

import unohelper
from com.sun.star.frame import XTerminateListener, TerminationVetoException
from com.sun.star.util import XCloseListener, CloseVetoException
from librestats.context import get_context


class InstallationGuard(unohelper.Base, XTerminateListener, XCloseListener):
    """Temporarily veto normal termination and document close requests."""

    def __init__(self):
        context = get_context()
        self.desktop = context.getDesktop()
        self.document = context.getDocument()
        self.active = False
        self._desktop_registered = False
        self._document_registered = False

    def start(self):
        if self.active:
            return
        self.desktop.addTerminateListener(self)
        self._desktop_registered = True
        try:
            self.document.addCloseListener(self)
            self._document_registered = True
            self.active = True
        except Exception:
            self.close()
            raise

    def queryTermination(self, event):
        if self.active:
            raise TerminationVetoException(
                "LibreStats installation in progress.", self.desktop)

    def queryClosing(self, event, gets_ownership):
        if self.active:
            raise CloseVetoException(
                "LibreStats installation in progress. Close again after completion.",
                self.document)

    def notifyTermination(self, event):
        self.active = False
        self._desktop_registered = False

    def notifyClosing(self, event):
        self._document_registered = False

    def disposing(self, event):
        # Forced disposal is not vetoable.
        if event.Source == self.document:
            self._document_registered = False
        if event.Source == self.desktop:
            self._desktop_registered = False

    def close(self):
        self.active = False
        try:
            if self._document_registered:
                self._document_registered = False
                self.document.removeCloseListener(self)
        finally:
            if self._desktop_registered:
                self._desktop_registered = False
                self.desktop.removeTerminateListener(self)
