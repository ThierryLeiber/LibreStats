"""UNO entry point independent of the downloaded OXT filename."""
import unohelper
from com.sun.star.task import XJobExecutor


class Command(unohelper.Base, XJobExecutor):
    def __init__(self, ctx):
        self.ctx = ctx

    def getComponentContext(self):
        return self.ctx

    def getDocument(self):
        return self.document

    def getDesktop(self):
        return self.ctx.ServiceManager.createInstanceWithContext(
            "com.sun.star.frame.Desktop", self.ctx)

    def trigger(self, command):
        self.document = self.getDesktop().getCurrentComponent()
        if not self.document or not self.document.supportsService("com.sun.star.sheet.SpreadsheetDocument"):
            return
        from librestats.runtime import configure
        configure()
        if command.startswith(("toolbar_", "caption_")):
            from librestats.ui.toolbar import show
            return show(self, command[8:])
        from librestats.registry import dispatch
        return dispatch(self, command)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Command, "org.librestats.CommandImpl", ("org.librestats.Command",))
