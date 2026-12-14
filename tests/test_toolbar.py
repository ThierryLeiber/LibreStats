import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import runpy


def test_toolbar(tmp_path):
    root = Path(__file__).resolve().parents[1]
    build = runpy.run_path(str(root/'tools/build.py'))['build']
    with ZipFile(build(tmp_path/'LibreStats.oxt')) as z:
        prefix = 'Scripts/python/pythonpath/librestats/'
        sections = json.loads(z.read(prefix+'toolbar.json'))
        groups = json.loads(z.read(prefix+'registry.json'))
        assert sorted(m for *_,modules in sections for m in modules) == sorted(g['module'] for g in groups)
        addons = ET.fromstring(z.read('Addons.xcu'))
        macro = z.read('Scripts/python/LibreStats.py').decode()
        oor = '{http://openoffice.org/2001/registry}name'
        values = [v.text for v in addons.iter('value')]
        assert all("LibreStats.oxt|" not in value for value in values)
        assert "Scripts/python/Command.py" in z.namelist()
        notebook=next(n for n in addons.iter("node") if n.get(oor)=="OfficeNotebookBar")
        assert len(notebook[0]) == 2 * len(sections)
        for i, (key, fr, en, _) in enumerate(sections):
            for offset, prefix, style in [(0, "toolbar_", "Icon"), (1, "caption_", "Text")]:
                props = {n.get(oor): [v.text for v in n] for n in notebook[0][2*i+offset]}
                assert props["Style"] == [style]
                assert props["URL"] == ["service:org.librestats.Command?" + prefix + key]
                assert set(props["Title"]) == {fr+" ▾", en+" ▾"}
        for key,fr,en,_ in sections:
            assert f'def toolbar_{key}(' in macro
            assert fr+' ▾' in values and en+' ▾' in values
            assert sum(f'service:org.librestats.Command?toolbar_{key}' in v for v in values)==3
            for n in (16,26):
                path = f'icons/{key}{n}.png'
                assert '%origin%/'+path in values
                assert z.read(path).startswith(b'\x89PNG')
        state = ET.fromstring(z.read('CalcWindowState.xcu'))
        assert any(n.get(oor)=='private:resource/toolbar/addon_'+build.__globals__['ID'] for n in state.iter('node'))


def test_tab_positions():
    from librestats.ui.toolbar import tab_position
    sections = json.loads((Path(__file__).parents[1]/"src/librestats/toolbar.json").read_text())
    for height in (93, 128):
        positions = [tab_position(i, height, sections, "fr") for i in range(6)]
        for (x, y), (left, right) in zip(positions, [(0,80),(90,163),(170,240),(250,322),(330,387),(395,491)]):
            assert left <= x <= right
            assert -height / 3 < y < 0
