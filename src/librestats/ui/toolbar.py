"""Calc toolbar menus, populated from the same registry as the main menu."""
import json
from pathlib import Path
from librestats.context import invoke
from librestats.registry import GROUPS, dispatch
from librestats.ui.i18n import ui_language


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
    frame = context.getDocument().CurrentController.Frame
    parent = frame.ContainerWindow
    rect = uno.createUnoStruct("com.sun.star.awt.Rectangle")
    rect.X, rect.Y = 20+index*30, 80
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
    if choice in actions:
        return dispatch(context, actions[choice])
