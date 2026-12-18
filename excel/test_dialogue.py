"""Run under a virtual display or on Windows with Python/Tk installed."""
import os
import unittest
from unittest.mock import patch, Mock
import tkinter as tk
from tkinter import ttk
from dialogue import choose
from ward import titles


@unittest.skipUnless(os.name=='nt' or os.environ.get('DISPLAY'), 'Tk display required')
class Dialogues(unittest.TestCase):
    def test_select_and_accept(self):
        def buttons(root):
            for w in root.winfo_children():
                if isinstance(w,ttk.Button):
                    yield w
                yield from buttons(w)
        def click(root):
            items=list(buttons(root))
            next(w for w in items if w['text'].startswith('Utiliser')).invoke()
            next(w for w in items if w['text']=='Calculer').invoke()
        app=Mock()
        app.selection.rows.count=13
        app.selection.columns.count=3
        with patch.object(tk.Tk,'mainloop',click):
            for method in titles:
                with self.subTest(method=method):
                    result=choose(app,Mock(),method)
                    self.assertIs(result[0],app.selection)
                    self.assertEqual(result[1:5],[1 if method in ("MFA","FAMD") else 3,True,True,.05])
        with patch.object(tk.Tk,'mainloop',lambda root:root.destroy()):
            self.assertFalse(choose(app,Mock(),'Ward'))
