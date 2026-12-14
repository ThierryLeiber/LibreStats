"""UNO adapter for the common data-selection dialog."""
from librestats.core.data import Block, MAX_CELLS, assemble, column_name, parse_ranges
from librestats.ui.i18n import tr


def _address(a):
    first = f'{column_name(a.StartColumn)}{a.StartRow+1}'
    last = f'{column_name(a.EndColumn)}{a.EndRow+1}'
    return first if first == last else f'{first}:{last}'


def _addresses(selection):
    if hasattr(selection, 'getRangeAddresses'):
        return list(selection.getRangeAddresses())
    if hasattr(selection, 'getRangeAddress'):
        return [selection.getRangeAddress()]
    return []


def _references(doc, addresses, sheet):
    """Keep unqualified references relative to the sheet the dialog opened on."""
    parts = []
    for address in addresses:
        name = doc.getSheets().getByIndex(address.Sheet).Name
        prefix = ''
        if name != sheet:
            if name.strip() != name or any(c in name for c in ';!\n\r'):
                raise ValueError('Unsupported sheet name / Nom de feuille non pris en charge.')
            prefix = name + '!'
        parts.append(prefix + _address(address))
    return '; '.join(parts)


def _has_id_header(doc, addresses, multiple=False):
    if not addresses:
        return False
    first = addresses[0]
    if not multiple and len(addresses) == 1 and first.EndColumn == first.StartColumn:
        return False
    sheet = doc.getSheets().getByIndex(first.Sheet)
    header = sheet.getCellByPosition(first.StartColumn, first.StartRow).getString()
    return header.strip().casefold() in {
        'id', 'identifiant', 'identifier', 'individu', 'individual', 'observation'
    }


def selection_defaults(doc):
    """Prefill ranges with a header and observations, ignoring a lone cursor."""
    sheet = doc.getCurrentController().getActiveSheet().Name
    addresses = [a for a in _addresses(doc.getCurrentSelection()) if a.EndRow > a.StartRow]
    return sheet, _references(doc, addresses, sheet), int(_has_id_header(doc, addresses))


def read_blocks(doc, text, sheet):
    ranges=parse_ranges(text,sheet)
    blocks=[]; total=0
    for name,address in ranges:
        sh=doc.getSheets().getByName(name)
        rg=sh.getCellRangeByName(address); a=rg.getRangeAddress()
        height=a.EndRow-a.StartRow+1; width=a.EndColumn-a.StartColumn+1
        total+=height*width
        if total>MAX_CELLS:
            raise ValueError('Too many cells / Trop de cellules.')
        data=rg.getDataArray()
        for i in range(height):
            for j in range(width):
                if rg.getCellByPosition(j,i).getError():
                    raise ValueError(f'Formula error / Erreur de formule : {name}!{column_name(a.StartColumn+j)}{a.StartRow+i+1}')
        blocks.append(Block(name,a.StartRow,a.StartColumn,tuple(map(tuple,data))))
    return blocks


def native_descriptor(text, default_sheet, sheet_names):
    """Convert a single native Calc A1 descriptor to our explicit sheet syntax."""
    import re
    match=re.fullmatch(r"(?:(\$?(?:'(?:[^']|'')+'|[^.]+))\.)?(\$?[A-Za-z]+\$?[1-9][0-9]*(?::\$?[A-Za-z]+\$?[1-9][0-9]*)?)",text.strip())
    if not match:
        raise ValueError('Select one rectangular range / Sélectionner une seule plage rectangulaire.')
    name,address=match.groups()
    name=(name.lstrip('$') if name else default_sheet)
    if name.startswith("'") and name.endswith("'"):
        name=name[1:-1].replace("''", "'")
    if name not in sheet_names or any(c in name for c in ';!\n'):
        raise ValueError('Unsupported sheet name / Nom de feuille non pris en charge.')
    return name+'!'+address


def _pick_range(doc):
    """Native Calc range selection; process UI events on the calling thread."""
    import uno, unohelper, time
    from com.sun.star.sheet import XRangeSelectionListener
    controller=doc.getCurrentController()
    toolkit=controller.getFrame().getContainerWindow().getToolkit()
    if not hasattr(toolkit,'reschedule'):
        raise RuntimeError('Native picker unavailable / Sélecteur natif indisponible.')
    class Listener(unohelper.Base,XRangeSelectionListener):
        finished=False
        value=None
        def done(self,event):self.value=event.RangeDescriptor;self.finished=True
        def aborted(self,event):self.finished=True
        def disposing(self,event):self.finished=True
    listener=Listener(); controller.addRangeSelectionListener(listener)
    try:
        args=[]
        for name,value in [('Title',tr('Sélectionner une plage puis relâcher la souris (Échap pour annuler)','Drag a range and release the mouse (Esc to cancel)')),('CloseOnMouseRelease',True),('SingleCellMode',False)]:
            prop=uno.createUnoStruct('com.sun.star.beans.PropertyValue');prop.Name=name;prop.Value=value;args.append(prop)
        controller.startRangeSelection(tuple(args))
        deadline=time.monotonic()+600
        while not listener.finished:
            if time.monotonic()>deadline:
                raise TimeoutError('Range selection timed out / Délai de sélection dépassé.')
            toolkit.reschedule();time.sleep(.02)
        if listener.value:
            return native_descriptor(listener.value,controller.getActiveSheet().Name,doc.getSheets().getElementNames())
    finally:
        if not listener.finished:
            try:controller.abortRangeSelection()
            except Exception:pass
        try:controller.removeRangeSelectionListener(listener)
        except Exception:pass


_selecting=False


def read_dataset(doc, allow_independent=False):
    global _selecting
    if _selecting:
        raise ValueError('A data selector is already open / Un sélecteur est déjà ouvert.')
    _selecting=True
    try:return _read_dataset(doc,allow_independent)
    finally:_selecting=False


def _read_dataset(doc, allow_independent=False):
    from librestats.ui.common import _make_dialog
    from librestats.ui.reference_dialog import run_dialog

    sheet, default, legacy = selection_defaults(doc)
    y = 131 + (23 if allow_independent else 0)
    add, peer = _make_dialog(doc, tr('LibreStats — Sélection des données', 'LibreStats — Select data'),
                             304, y + 52)
    add('hint', 'FixedText', 9, 7, 286, 13,
        Label=tr('Cliquez dans un champ, puis sélectionnez les cellules dans Calc.',
                 'Click a field, then select the cells in Calc.'))
    add('data_label', 'FixedText', 9, 24, 200, 12,
        Label=tr('Données avec en-têtes', 'Data with headers'))
    add('ranges', 'Edit', 9, 38, 261, 19, Text=default, TextColor=0x152D42,
        HelpText=tr('Exemple : B1:B13 ; D1:D13', 'Example: B1:B13 ; D1:D13'))
    add('fold_data', 'Button', 274, 38, 21, 19, Label='↑',
        HelpText=tr('Réduire pour sélectionner les données', 'Collapse to select data'))
    add('append', 'Button', 9, 61, 93, 16, Label=tr('+ Ajouter une plage', '+ Add a range'))
    add('clear', 'Button', 107, 61, 51, 16, Label=tr('Effacer', 'Clear'))
    add('sheet', 'FixedText', 165, 64, 130, 12, Label=tr('Feuille : ', 'Sheet: ') + sheet)
    add('idlabel', 'FixedText', 9, 86, 93, 12, Label=tr('Identifiants', 'Identifiers'))
    add('ids', 'ListBox', 108, 83, 187, 17, Dropdown=True,
        StringItemList=(tr('Automatiques (1, 2, …)', 'Automatic (1, 2, …)'),
                        tr('Première colonne sélectionnée', 'First selected column'),
                        tr('Plage ID distincte', 'Separate ID range'),
                        tr('Numéros de lignes Calc', 'Calc row numbers')),
        SelectedItems=(legacy,))
    add('idl', 'FixedText', 9, 108, 98, 13,
        Label=tr('ID (en-tête facultatif)', 'ID (header optional)'))
    add('idrange', 'Edit', 108, 105, 162, 19, Text='', TextColor=0x152D42,
        HelpText=tr('Exemple : A2:A13 ou A1:A13', 'Example: A2:A13 or A1:A13'))
    add('fold_id', 'Button', 274, 105, 21, 19, Label='↑',
        HelpText=tr('Réduire pour sélectionner les ID', 'Collapse to select IDs'))
    if allow_independent:
        add('modelabel', 'FixedText', 9, 134, 97, 13, Label=tr('Organisation', 'Design'))
        add('mode', 'ListBox', 108, 131, 187, 17, Dropdown=True,
            StringItemList=(tr('Lignes alignées', 'Aligned rows'),
                            tr('Groupes indépendants (sans ID)', 'Independent groups (no ID)')),
            SelectedItems=(0,))
    add('summary', 'FixedText', 9, y, 286, 18, MultiLine=True, Label='')
    add('preview', 'Button', 9, y+24, 93, 18, Label=tr('Vérifier / aperçu', 'Check / preview'))
    add('ok', 'Button', 161, y+24, 64, 18, Label=tr('Continuer', 'Continue'), DefaultButton=True)
    add('cancel', 'Button', 230, y+24, 65, 18, Label=tr('Annuler', 'Cancel'), PushButtonType=2)

    dlg = peer()
    try:
        selector = _Selector(doc, sheet, dlg, allow_independent)
        return run_dialog(selector)
    finally:
        dlg.dispose()


class _Selector:
    """State for the two reference edits. No UNO listener imports required for tests."""

    def __init__(self, doc, sheet, dialog, allow_independent):
        self.doc = doc
        self.sheet = sheet
        self.dialog = dialog
        self.control = dialog.getControl
        self.allow_independent = allow_independent
        self.target = 'ranges'
        self.prefix = ''
        self.infer_id = True
        self.setting_ids = False

    def independent(self):
        return self.allow_independent and self.control('mode').getSelectedItemPos() == 1

    def reset_summary(self):
        self.control('summary').setText('')

    def activate(self, key):
        if key == 'idrange' and self.independent():
            return
        if key != self.target:
            self.prefix = ''
        self.target = key
        for field in ('ranges', 'idrange'):
            self.control(field).getModel().BackgroundColor = 0xDDF2FF if field == key else 0xFFFFFF

    def choose_id(self, index):
        ids = self.control('ids')
        if ids.getSelectedItemPos() != index:
            self.setting_ids = True
            try:
                ids.selectItemPos(index, True)
            finally:
                self.setting_ids = False

    def mode_changed(self, key):
        self.reset_summary()
        if key == 'ids':
            if not self.setting_ids:
                self.infer_id = False
                target = 'idrange' if self.control('ids').getSelectedItemPos() == 2 else 'ranges'
                self.activate(target)
        else:
            enabled = not self.independent()
            for name in ('ids', 'idrange', 'fold_id', 'idlabel', 'idl'):
                self.control(name).setEnable(enabled)
            if not enabled:
                self.activate('ranges')

    def edit_changed(self, key):
        self.reset_summary()
        text = self.control(key).getText().strip()
        if key == 'idrange' and text and not self.independent():
            self.choose_id(2)
            self.infer_id = False
        elif key == 'ranges' and self.infer_id:
            # Infer only from an explicit header, including after a typed edit
            # or a compact pick. Never read a full data block while dragging.
            if not text:
                self.choose_id(0)
                return
            try:
                ranges = parse_ranges(text, self.sheet)
                name, address = ranges[0]
                sheet = self.doc.getSheets().getByName(name)
                first = sheet.getCellRangeByName(address).getRangeAddress()
                inferred = _has_id_header(self.doc, [first], len(ranges) > 1)
            except Exception:
                # An incomplete address is expected while typing. The preview
                # and Continue actions perform full validation.
                return
            self.choose_id(int(inferred))

    def prepare_data(self, append, focus=True):
        self.activate('ranges')
        field = self.control('ranges')
        self.prefix = field.getText().strip().rstrip(';').strip() if append else ''
        field.setText(self.prefix + '; ' if self.prefix else '')
        if not append and self.infer_id:
            self.choose_id(0)
        if focus:
            field.setFocus()

    def fill(self, text):
        if self.target == 'idrange':
            if self.independent():
                return
            self.choose_id(2)
            self.infer_id = False
        elif self.prefix:
            text = self.prefix + '; ' + text
        self.control(self.target).setText(text)
        self.reset_summary()

    def from_sheet(self, selection):
        addresses = _addresses(selection)
        if self.prefix and len(addresses) > 1:
            # Calc can include the unmarked cursor as a one-cell range on Ctrl-drag.
            addresses = [a for a in addresses if a.EndRow > a.StartRow]
        if not addresses:
            return
        text = _references(self.doc, addresses, self.sheet)
        self.fill(text)

    def dataset(self):
        id_index = self.control('ids').getSelectedItemPos()
        mode = self.control('mode').getSelectedItemPos() if self.allow_independent else 0
        if id_index not in (0, 1, 2, 3) or mode not in (0, 1):
            raise ValueError('Select a data mode / Choisir un mode de données.')
        id_mode = 'auto' if mode else ('auto', 'first', 'separate', 'rows')[id_index]
        blocks = read_blocks(self.doc, self.control('ranges').getText(), self.sheet)
        id_block = None
        if id_mode == 'separate':
            ids = read_blocks(self.doc, self.control('idrange').getText(), self.sheet)
            if len(ids) != 1:
                raise ValueError('One ID range required / Une seule plage ID requise.')
            id_block = ids[0]
        return assemble(blocks, 'independent' if mode else 'aligned', id_mode, id_block)
