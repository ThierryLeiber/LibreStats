"""Calc toolbar menus, populated from the same registry as the main menu."""
import json
from pathlib import Path
from librestats.context import invoke
from librestats.registry import GROUPS, dispatch
from librestats.ui.i18n import ui_language


def tab_position(index, height, sections, language):
    # The button row occupies the lower two thirds of the tab strip.
    # Estimate label widths in UI pixels for both supported languages.
    column = 1 if language == "fr" else 2
    width = sum(48 + 6 * len(row[column]) for row in sections[:index])
    return 6 + width, -max(0, min(height, 240) // 3 - 15)


def show(context, key):
    import uno
    sections = json.loads(Path(__file__).parents[1].joinpath("toolbar.json").read_text(encoding="utf-8"))
    index, modules = next((i,row[3]) for i,row in enumerate(sections) if row[0]==key)
    groups = {g["module"]:g["commands"] for g in GROUPS}
    language = invoke(context, ui_language)
    ctx = context.getComponentContext()
    popup = ctx.ServiceManager.createInstanceWithContext("com.sun.star.awt.PopupMenu",ctx)
    actions = {}
    if key == "Setup":
        label = "Afficher ou masquer la barre de menus" if language == "fr" else "Show or hide the menu bar"
        popup.insertItem(1,label,0,0)
        actions[1] = ".uno:Menubar"
    for module in modules:
        if actions:
            popup.insertSeparator(popup.getItemCount())
        for entry in groups[module]:
            number = len(actions)+1
            popup.insertItem(number,entry[language],0,popup.getItemCount())
            actions[number] = entry['id']
    restore_mode = None
    if key == "Setup":
        try:
            paths = ctx.ServiceManager.createInstanceWithContext("com.sun.star.util.PathSettings", ctx)
            from librestats.ui.notebook import REL
            backup = (Path(uno.fileUrlToSystemPath(paths.UserConfig)) / REL).with_name("librestats-tab.json")
            if backup.is_file():
                restore_mode = json.loads(backup.read_text(encoding="utf-8")).get("mode", "tab")
        except (OSError, ValueError, AttributeError):
            pass
        if restore_mode in ("labels", "tab"):
            label = "Restaurer la disposition des onglets…" if language == "fr" else "Restore saved tab layout…"
            popup.insertSeparator(popup.getItemCount())
            popup.insertItem(len(actions)+1, label, 0, popup.getItemCount())
            actions[len(actions)+1] = "restore_layout"
    frame = context.getDocument().CurrentController.Frame
    parent = frame.ContainerWindow
    rect = uno.createUnoStruct("com.sun.star.awt.Rectangle")
    # PopupMenu uses the client area below the NotebookBar as its origin.
    # Calc exposes the pane, but not individual NotebookBar item bounds.
    height = 0
    try:
        root = parent.AccessibleContext
        pane = frame.ComponentWindow.AccessibleContext
        height = pane.LocationOnScreen.Y - root.LocationOnScreen.Y
        menu = root.getAccessibleChild(0).AccessibleContext
        if menu.AccessibleRole == uno.getConstantByName("com.sun.star.accessibility.AccessibleRole.MENU_BAR"):
            height -= menu.Size.Height
    except Exception:
        pass
    rect.X, rect.Y = tab_position(index, height, sections, language)
    bar = frame.LayoutManager.getElement("private:resource/toolbar/addon_org.librestats.extension")
    if bar and frame.LayoutManager.isElementVisible(bar.ResourceURL):
        window = bar.getRealInterface()
        if window and hasattr(window, 'getPosSize'):
            parent = window
            size = window.getPosSize()
            rect.X = int((index+.5)*size.Width/len(sections))
            rect.Y = size.Height
    choice = popup.execute(parent,rect,1)
    if actions.get(choice) == ".uno:Menubar":
        helper = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.DispatchHelper",ctx)
        helper.executeDispatch(frame, ".uno:Menubar", "", 0, ())
        return
    if actions.get(choice) == "restore_layout":
        from librestats.ui.notebook import configure_tab
        return invoke(context, configure_tab, restore_mode)
    if choice in actions:
        return dispatch(context, actions[choice])
