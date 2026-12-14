import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from ward import append_report


class Tabs(unittest.TestCase):
    def test_multiple_runs(self):
        original = Mock(Name="Exemple")
        items = [original, Mock(Name="librestats_WARD")]
        target = Mock()
        sheets = target.api.Sheets
        sheets.Count = len(items)
        sheets.Item.side_effect = lambda i: items[i-1]

        def copy(*, After):
            self.assertIs(After, items[-1])
            items.append(Mock())
            sheets.Count += 1

        source = SimpleNamespace(sheets=[SimpleNamespace(api=SimpleNamespace(Copy=copy))])
        for number in [2, 3]:
            append_report(target, source)
            self.assertEqual(items[-1].Name, f"LibreStats_Ward_{number}")
            items[-1].Activate.assert_called_once()
        self.assertEqual(original.Name, "Exemple")
        self.assertEqual(items[1].Name, "librestats_WARD")
