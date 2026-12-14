"""Opt-in Calc NotebookBar profile overlay. Never write to the installation."""
from pathlib import Path
import json
from xml.parsers import expat
import hashlib
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

ICONS = dict(Stats='insertobjectchart', Ward='inserttreecontrol', ACP='diagramaxisxyz',
             OLS='bezier_unfilled', Tests='statisticsmenu', Setup='configuredialog')
REL = Path('soffice.cfg/modules/scalc/ui/notebookbar.ui')


def tab_offset(data):
    """Locate the page paired with ExtensionLabel without rewriting Glade XML."""
    parser = expat.ParserCreate()
    stack = []
    anchors = set()

    def start(tag, attrs):
        ident = attrs.get("id", "")
        if ident in ("LibreStatsLabel", "LibreStats Tab", "LibreStatsTools"):
            raise ValueError("Onglet LibreStats déjà présent dans ce profil. / Tab already present.")
        if tag == "child" and stack:
            parent = stack[-1]
            if attrs.get("type") != "tab":
                parent["page"] = parser.CurrentByteIndex
        if tag == "object" and len(stack) >= 2 and stack[-1]["tag"] == "child":
            parent = stack[-2]
            if ident in ("Extension Tab", "phbExtension") or (
                    ident == "ExtensionLabel" and stack[-1]["tab"]):
                if "page" in parent:
                    anchors.add(parent["page"])
        stack.append(dict(tag=tag, tab=attrs.get("type")=="tab"))

    parser.StartElementHandler = start
    parser.EndElementHandler = lambda tag: stack.pop()
    parser.Parse(data, True)
    if len(anchors) != 1:
        raise ValueError("Onglet Extension introuvable ou ambigu. / Cannot identify Extension tab.")
    return anchors.pop()


def customize(data):
    offset = tab_offset(data)
    sections = json.loads(Path(__file__).parents[1].joinpath('toolbar.json').read_text(encoding='utf-8'))
    buttons = []
    for key, *_ in sections:
        url = f'service:org.librestats.Command?toolbar_{key}'
        buttons.append(f'''<child><object class="GtkToolButton" id="LS{key}">
          <property name="visible">True</property>
          <property name="icon_name">cmd/lc_{ICONS[key]}.png</property>
          <property name="action_name">{escape(url)}</property>
        </object></child>''')
    block = f'''<child><object class="sfxlo-PriorityHBox" id="LibreStats Tab">
      <property name="visible">True</property>
      <child><object class="sfxlo-NotebookbarToolBox" id="LibreStatsTools">
        <property name="visible">True</property>
        <property name="toolbar_style">both</property>
        <property name="icon_size">3</property>
        {''.join(buttons)}
      </object></child>
    </object></child>
    <child type="tab"><object class="GtkLabel" id="LibreStatsLabel">
      <property name="visible">True</property>
      <property name="label">LibreStats</property>
    </object><packing><property name="tab_fill">False</property></packing></child>
    '''
    result = (data[:offset]+block.encode()+data[offset:])
    ET.fromstring(result)
    return result


def label_extensions(data):
    """Style Calc's shared extension slot without reserializing the whole UI."""
    root = ET.fromstring(data)
    slots = root.findall(".//object[@class='NotebookBarAddonsToolMergePoint']")
    if len(slots) != 1:
        raise ValueError("Zone Extension introuvable ou ambiguë. / Cannot identify Extension area.")
    slot = slots[0]
    for name,value in [('toolbar_style','both'), ('icon_size','3')]:
        prop = next((p for p in slot.findall('property') if p.get('name','').replace('-','_') == name),None)
        if prop is None:
            prop = ET.SubElement(slot,'property',name=name)
        prop.text = value
    slot.tail = None
    offsets = []
    parser = expat.ParserCreate()
    def locate(tag,attrs):
        if tag=='object' and attrs.get('class')=='NotebookBarAddonsToolMergePoint':
            offsets.append(parser.CurrentByteIndex)
    parser.StartElementHandler = locate
    parser.Parse(data,True)
    start, = offsets
    end = data.index(b'>',start)+1
    if not data[start:end].rstrip().endswith(b'/>'):
        end = data.index(b'</object>',end)+len(b'</object>')
    result = data[:start]+ET.tostring(slot,encoding='utf-8')+data[end:]
    ET.fromstring(result)
    return result


def toggle(template, target, mode="tab", visible=True):
    """Keep the original byte-for-byte, refuse to overwrite later edits."""
    backup = target.with_name('librestats-tab.json')
    if target.is_symlink() or backup.is_symlink():
        raise ValueError('Lien symbolique / Symbolic link.')
    saved = None
    if backup.exists():
        saved = json.loads(backup.read_text(encoding='utf-8'))
        if hashlib.sha256(target.read_bytes()).hexdigest()!=saved['sha256']:
            raise ValueError('Interface modifiée depuis l’installation. / Interface changed since installation.')
        original = None if saved['original'] is None else saved['original'].encode()
        if saved.get("mode","tab")==mode:
            if original is None:
                target.unlink()
            else:
                ET.fromstring(original)
                atomic(target,original)
            backup.unlink()
            return False
    else:
        original = target.read_bytes() if target.exists() else None
    transform = label_extensions if mode=="labels" else customize
    data = transform(original if original is not None else template.read_bytes())
    target.parent.mkdir(parents=True,exist_ok=True)
    state = dict(mode=mode,visible=saved.get("visible",True) if saved else visible,original=None if original is None else original.decode(),sha256=hashlib.sha256(data).hexdigest())
    atomic(backup,json.dumps(state).encode())
    try:
        atomic(target,data)
    except Exception:
        if saved:
            atomic(backup,json.dumps(saved).encode())
        else:
            backup.unlink()
        raise
    return True


def atomic(path,data):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data)
    Path(f.name).replace(path)


def configure_tab(mode="tab"):
    import uno
    from librestats.context import get_context
    from librestats.ui.common import _message
    from librestats.ui.i18n import tr
    from com.sun.star.awt.MessageBoxType import QUERYBOX
    from com.sun.star.awt.MessageBoxButtons import BUTTONS_YES_NO, DEFAULT_BUTTON_NO
    from com.sun.star.awt.MessageBoxResults import YES
    try:
        context = get_context()
        ctx = context.getComponentContext()
        paths = ctx.ServiceManager.createInstanceWithContext('com.sun.star.util.PathSettings',ctx)
        target = Path(uno.fileUrlToSystemPath(paths.UserConfig))/REL
        template = Path(uno.fileUrlToSystemPath(paths.Config.split(';')[0]))/REL
        frame = context.getDocument().CurrentController.Frame
        win = frame.ContainerWindow
        backup = target.with_name('librestats-tab.json')
        saved = json.loads(backup.read_text(encoding="utf-8")) if backup.exists() else {}
        remove = bool(saved) and saved.get("mode","tab")==mode
        text = (tr("Retirer l’onglet et restaurer l’interface précédente ?", "Remove the tab and restore the previous interface?") if remove else
                tr("Ajouter l’onglet LibreStats au profil Calc et masquer la barre séparée ? Une copie de votre interface sera conservée si elle existe.",
                   "Add the LibreStats tab to your Calc profile and hide the separate toolbar? An existing custom interface will be backed up."))
        if mode=="labels":
            text = (tr("Restaurer la présentation précédente ?", "Restore the previous layout?") if remove else
                    tr("Centrer les icônes au-dessus des textes dans l’onglet Extension et masquer la barre LibreStats séparée ? Cela concerne aussi les autres extensions de cet onglet.",
                       "Center icons above labels in the Extension tab and hide the separate LibreStats toolbar? This also styles other extensions in that tab."))
        if saved and not remove:
            text += tr(" Cette option remplacera la personnalisation LibreStats précédente.", " This replaces the previous LibreStats layout.")
        box = win.Toolkit.createMessageBox(win,QUERYBOX,BUTTONS_YES_NO|DEFAULT_BUTTON_NO,'LibreStats',text)
        if box.execute()!=YES:
            return
        manager = frame.LayoutManager
        resource = 'private:resource/toolbar/addon_org.librestats.extension'
        added = toggle(template,target,mode,manager.isElementVisible(resource))
        if added or not saved.get("visible",True):
            manager.hideElement(resource)
        else:
            manager.showElement(resource)
        _message(tr("Redémarrez LibreOffice en mode Onglets.", "Restart LibreOffice in Tabbed mode."))
    except Exception as exc:
        _message(str(exc),True)
