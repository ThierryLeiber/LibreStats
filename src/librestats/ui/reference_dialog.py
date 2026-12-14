"""Modeless Calc reference fields for the common data selector."""
import time
from contextlib import ExitStack, suppress

from librestats.ui.i18n import tr


def _position(dialog, parent):
    # Leave the initial columns accessible, including on a second monitor.
    frame = parent.getPosSize()
    box = dialog.getPosSize()
    x = frame.X + max(0, frame.Width - box.Width - 48)
    y = frame.Y + max(0, min(144, frame.Height - box.Height - 48))
    dialog.setPosSize(x, y, 0, 0, 3)


def _detach(remove, listener):
    # Calc may already have disposed the controller on document close.
    with suppress(Exception):
        remove(listener)


def run_dialog(selector):
    """Pump events in the invoking macro, keeping the worksheet interactive."""
    import unohelper
    from com.sun.star.awt import (XActionListener, XFocusListener, XItemListener,
                                  XKeyListener, XTextListener, XTopWindowListener,
                                  XEnhancedMouseClickHandler)
    from com.sun.star.awt.Key import ESCAPE, RETURN
    from com.sun.star.awt.KeyModifier import MOD1
    from com.sun.star.awt.MouseButton import LEFT
    from com.sun.star.view import XSelectionChangeListener
    from librestats.ui.common import _message
    from librestats.ui.data import _pick_range

    dialog = selector.dialog
    controller = selector.doc.getCurrentController()
    parent = controller.getFrame().getContainerWindow()
    toolkit = parent.getToolkit()
    if not hasattr(toolkit, 'reschedule'):
        raise RuntimeError('Modeless dialog unavailable / Dialogue non modal indisponible.')

    empty = selector.doc.createInstance('com.sun.star.sheet.SheetCellRanges')

    class Events(unohelper.Base, XActionListener, XFocusListener, XItemListener,
                 XTextListener, XSelectionChangeListener, XTopWindowListener, XKeyListener,
                 XEnhancedMouseClickHandler):
        action = None
        closed = False
        picking = False
        selected = False
        released = False

        def disposing(self, event):
            self.closed = True

        def windowClosing(self, event):
            self.closed = True

        def windowClosed(self, event):
            # Hiding a modeless dialog also emits windowClosed on Linux.
            if not self.picking:
                self.closed = True

        def windowOpened(self, event):
            pass

        windowActivated = windowDeactivated = windowMinimized = windowNormalized = windowOpened

        def actionPerformed(self, event):
            self.action = event.Source.getModel().Name

        def focusGained(self, event):
            selector.activate(event.Source.getModel().Name)

        def focusLost(self, event):
            pass

        def itemStateChanged(self, event):
            selector.mode_changed(event.Source.getModel().Name)

        def textChanged(self, event):
            selector.edit_changed(event.Source.getModel().Name)

        def selectionChanged(self, event):
            if not self.picking:
                self.selected = True

        def mousePressed(self, event):
            # In Calc's enhanced mouse handler True allows normal grid handling.
            # Remove the old mark *before* Calc interprets a drag inside it as
            # moving cells. An empty collection leaves the cursor in place.
            if not self.picking and event.Buttons & LEFT and hasattr(event.Target, 'getCellAddress'):
                if not controller.select(empty):
                    return False
                if selector.target == 'ranges' and event.Modifiers & MOD1:
                    selector.prepare_data(True, focus=False)
            return True

        def mouseReleased(self, event):
            if not self.picking and event.Buttons & LEFT and hasattr(event.Target, 'getCellAddress'):
                self.selected = self.released = True
            return True

        def keyPressed(self, event):
            if self.picking:
                return
            if event.KeyCode == ESCAPE:
                self.closed = True
            elif event.KeyCode == RETURN and event.Source.getModel().Name in ('ranges', 'idrange'):
                self.action = 'ok'

        def keyReleased(self, event):
            pass

    events = Events()
    with ExitStack() as stack:
        def listen(source, kind):
            getattr(source, 'add' + kind + 'Listener')(events)
            stack.callback(_detach, getattr(source, 'remove' + kind + 'Listener'), events)

        listen(dialog, 'TopWindow')
        for key in ('ranges', 'idrange'):
            listen(selector.control(key), 'Focus')
            listen(selector.control(key), 'Text')
        for key in ('ids', 'mode') if selector.allow_independent else ('ids',):
            listen(selector.control(key), 'Item')
        for key in ('fold_data', 'fold_id', 'append', 'clear', 'preview', 'ok', 'cancel'):
            listen(selector.control(key), 'Action')
        for control in dialog.getControls():
            listen(control, 'Key')
        listen(controller, 'SelectionChange')
        controller.addEnhancedMouseClickHandler(events)
        stack.callback(_detach, controller.removeEnhancedMouseClickHandler, events)

        _position(dialog, parent)
        dialog.setVisible(True)
        selector.activate('ranges')
        selector.control('ranges').setFocus()
        while not events.closed:
            toolkit.reschedule()
            if events.closed or events.action == 'cancel' or not dialog.getPeer().isVisible():
                return None
            if events.selected:
                events.selected = False
                try:
                    selector.from_sheet(controller.getSelection())
                except ValueError as exc:
                    _message(str(exc), True)
            if events.released:
                events.released = False
                selector.prefix = ''
                target = selector.target
                dialog.toFront()
                selector.control(target).setFocus()
            action, events.action = events.action, None
            if not action:
                time.sleep(.025)
                continue
            if action in ('clear', 'append'):
                selector.prepare_data(action == 'append')
            elif action in ('fold_data', 'fold_id'):
                selector.activate('ranges' if action == 'fold_data' else 'idrange')
                events.picking = True
                try:
                    dialog.setVisible(False)
                    picked = _pick_range(selector.doc)
                    if picked:
                        selector.fill(picked)
                        selector.prefix = ''
                except Exception as exc:
                    if not events.closed:
                        _message(str(exc), True)
                finally:
                    events.picking = False
                    if not events.closed:
                        dialog.setVisible(True)
                        selector.control(selector.target).setFocus()
            elif action in ('ok', 'preview'):
                try:
                    dataset = selector.dataset()
                except Exception as exc:
                    selector.reset_summary()
                    _message(str(exc), True)
                    continue
                if action == 'ok':
                    return dataset
                selector.control('summary').setText(
                    f'{len(dataset.rows)} × {len(dataset.names)} — ' +
                    tr('plages valides', 'valid ranges'))
