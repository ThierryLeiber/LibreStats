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
