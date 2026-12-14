import pytest
from librestats.ui.notebook import toggle


@pytest.mark.parametrize('existing',[False,True])
def test_restore_profile(tmp_path, existing):
    original=b'<interface><child><object class="sfxlo-PriorityHBox" id="Extension Tab"/></child></interface>'
    template=tmp_path/'base.ui'
    template.write_bytes(original)
    target=tmp_path/'user'/'notebookbar.ui'
    if existing:
        target.parent.mkdir()
        target.write_bytes(original+b'  ')
    assert toggle(template,target)
    overlay=target.read_bytes()
    assert overlay.count(b'GtkToolButton')==6
    assert overlay.index(b'LibreStatsLabel') < overlay.index(b'Extension Tab')
    target.write_bytes(overlay+b' ')
    with pytest.raises(ValueError):
        toggle(template,target)
    assert target.read_bytes()==overlay+b' '
    target.write_bytes(overlay)
    assert not toggle(template,target)
    assert target.exists()==existing
    if existing:
        assert target.read_bytes()==original+b'  '
    assert template.read_bytes()==original


@pytest.mark.parametrize("name", ["Extension Tab", "phbExtension", "renamed"])
def test_tab_variants(name):
    from librestats.ui.notebook import customize
    prefix = '<interface><!-- Édition --><object id="ContextContainer">'.encode()
    page = f"<child> <!-- page --> <object id='{name}' class='sfxlo-PriorityHBox'/></child>".encode()
    end = b'<child type="tab"><object id="ExtensionLabel"/></child></object></interface>'
    result = customize(prefix+page+end)
    assert result.startswith(prefix+b'<child><object class="sfxlo-PriorityHBox" id="LibreStats Tab">')
    assert result.endswith(page+end)
    with pytest.raises(ValueError,match='déjà'):
        customize(result)


def test_unknown_layout_preserves_profile(tmp_path):
    p = tmp_path/'notebookbar.ui'
    p.write_bytes(b'<interface/>')
    with pytest.raises(ValueError,match='introuvable'):
        toggle(p,p)
    assert p.read_bytes()==b'<interface/>'
    assert not p.with_name('librestats-tab.json').exists()


def test_extension_labels_and_restore(tmp_path):
    import xml.etree.ElementTree as ET
    target=tmp_path/'notebookbar.ui'
    data=b"""<interface><child><object id="Extension Tab"><child>
    <object class="NotebookBarAddonsToolMergePoint" id="AddonCommand">
      <property name="toolbar-style">icons</property>
    </object></child></object></child></interface>"""
    target.write_bytes(data)
    assert toggle(None,target,"labels",False)
    slot=ET.parse(target).find(".//object[@id='AddonCommand']")
    assert [p.text for p in slot.findall("property")]==["both","3"]
    assert toggle(None,target,"tab")
    assert toggle(None,target,"labels")
    assert not toggle(None,target,"labels")
    assert target.read_bytes()==data
