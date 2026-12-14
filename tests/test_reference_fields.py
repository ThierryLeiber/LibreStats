"""Common data dialog behavior without importing LibreOffice."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from librestats.ui import data


def address(col, end_col=None, start=0, end=12, sheet=0):
    return SimpleNamespace(Sheet=sheet, StartColumn=col, StartRow=start, EndRow=end,
                           EndColumn=col if end_col is None else end_col)


def selection(*ranges):
    if len(ranges) == 1:
        return SimpleNamespace(getRangeAddress=lambda: ranges[0])
    return SimpleNamespace(getRangeAddresses=lambda: ranges)


@pytest.fixture
def dialog():
    sheets = []
    for index, name in enumerate(('Observations', 'Other sheet')):
        sheet = Mock(Name=name)
        sheet.getCellByPosition.side_effect = lambda col, row: SimpleNamespace(
            getString=lambda: 'ID' if col == 0 and row == 0 else 'X')
        def named(text, index=index):
            cells = text.replace('$', '').split(':')
            return selection(address(ord(cells[0][0])-65, ord(cells[-1][0])-65, sheet=index))
        sheet.getCellRangeByName.side_effect = named
        sheets.append(sheet)
    doc = Mock()
    doc.getSheets.return_value.getByIndex.side_effect = sheets.__getitem__
    doc.getSheets.return_value.getByName.side_effect = {s.Name: s for s in sheets}.__getitem__
    controls = {key: Mock() for key in ('ranges', 'ids', 'idrange', 'mode', 'summary',
                                       'fold_id', 'idlabel', 'idl')}
    instance = data._Selector(doc, 'Observations', SimpleNamespace(getControl=controls.get), True)
    for name in ('ranges', 'idrange'):
        field = controls[name]
        field.getText.return_value = ''
        def update(text, key=name):
            controls[key].getText.return_value = text
            instance.edit_changed(key)
        field.setText.side_effect = update
    for name in ('ids', 'mode'):
        controls[name].getSelectedItemPos.return_value = 0
        def select(index, selected, key=name):
            controls[key].getSelectedItemPos.return_value = index
            instance.mode_changed(key)
        controls[name].selectItemPos.side_effect = select
    return instance


def test_direct_selection_replaces_only_the_active_field(dialog):
    dialog.from_sheet(selection(address(1, 3)))
    dialog.activate('idrange')
    dialog.from_sheet(selection(address(0, start=1)))
    assert dialog.control('ranges').getText() == 'B1:D13'
    assert dialog.control('idrange').getText() == 'A2:A13'
    assert dialog.control('ids').getSelectedItemPos() == 2
    dialog.activate('ranges')
    dialog.from_sheet(selection(address(3)))
    assert dialog.control('ranges').getText() == 'D1:D13'
    assert dialog.control('idrange').getText() == 'A2:A13'
    assert dialog.control('ids').getSelectedItemPos() == 2


def test_ctrl_drag_and_intermediate_events_do_not_duplicate_ranges(dialog):
    dialog.from_sheet(selection(address(1)))
    dialog.prepare_data(True)
    for end in (4, 8, 12):
        # Calc returns the previous single cursor alongside the new selection.
        dialog.from_sheet(selection(address(1, end=0), address(3, end=end)))
    assert dialog.control('ranges').getText() == 'B1:B13; D1:D13'
    dialog.prepare_data(False)
    assert dialog.control('ranges').getText() == ''
    dialog.from_sheet(selection(address(2), address(4)))
    assert dialog.control('ranges').getText() == 'C1:C13; E1:E13'


def test_change_first_column_rechecks_header_until_explicit_choice(dialog):
    ids = dialog.control('ids')
    dialog.from_sheet(selection(address(0, 3)))
    assert ids.getSelectedItemPos() == 1
    dialog.control('ranges').setText('B1:C13')
    assert ids.getSelectedItemPos() == 0
    dialog.fill('Observations!$A$1:$D$13')
    assert ids.getSelectedItemPos() == 1
    ids.selectItemPos(3, True)
    dialog.from_sheet(selection(address(1, 2)))
    assert ids.getSelectedItemPos() == 3


def test_typing_an_id_invalidates_preview_and_switches_mode(dialog):
    dialog.activate('idrange')
    dialog.control('idrange').setText('A2:A13')
    assert dialog.control('ids').getSelectedItemPos() == 2
    dialog.control('summary').setText.assert_called_with('')


def test_independent_groups_and_switching_sheets(dialog):
    dialog.activate('idrange')
    dialog.control('mode').selectItemPos(1, True)
    assert dialog.target == 'ranges'
    dialog.control('idrange').setEnable.assert_called_with(False)
    dialog.activate('idrange')
    dialog.from_sheet(selection(address(1)))
    dialog.prepare_data(True)
    dialog.from_sheet(selection(address(3, start=1, end=6, sheet=1)))
    assert dialog.control('ranges').getText() == 'B1:B13; Other sheet!D2:D7'
    dialog.control('mode').selectItemPos(0, True)
    dialog.control('idrange').setEnable.assert_called_with(True)


def test_invalid_or_non_cell_selection_does_not_overwrite_field(dialog):
    dialog.fill('A1:B13')
    dialog.from_sheet(object())
    dialog.doc.getSheets().getByIndex(1).Name = 'Unusable; name'
    with pytest.raises(ValueError, match='sheet name'):
        dialog.from_sheet(selection(address(1, sheet=1)))
    assert dialog.control('ranges').getText() == 'A1:B13'


def test_nested_dialog_is_rejected_and_guard_released_after_exception(monkeypatch):
    def nested(doc, allow_independent):
        return data.read_dataset(doc)
    monkeypatch.setattr(data, '_read_dataset', nested)
    with pytest.raises(ValueError, match='already open'):
        data.read_dataset(None)
    monkeypatch.setattr(data, '_read_dataset', lambda *args: None)
    assert data.read_dataset(None) is None
