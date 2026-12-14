import sys, time, subprocess, tempfile, pathlib, os, shutil
sys.path.append('/usr/lib/python3/dist-packages')
import uno
from librestats.core.data import assemble
from librestats.ui import data as ui, reference_dialog
from librestats.context import invoke
from librestats.reports import common as reports
from librestats.core.exploration import correlations
from librestats.reports.exploration import heatmap,pair_matrix
import numpy as np
from types import SimpleNamespace
with tempfile.TemporaryDirectory(prefix='librestats-uno-') as tmp:
    profile=(pathlib.Path(tmp)/'profile').as_uri()
    name='librestats_advanced_smoke_'+str(os.getpid())
    p=subprocess.Popen([shutil.which('libreoffice') or 'soffice','-env:UserInstallation='+profile,'--headless','--nologo','--nodefault','--norestore','--nofirststartwizard','--accept=pipe,name='+name+';urp;StarOffice.ComponentContext'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    doc=None
    try:
        loc=uno.getComponentContext();resolver=loc.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',loc)
        for i in range(80):
            try:ctx=resolver.resolve('uno:pipe,name='+name+';urp;StarOffice.ComponentContext');break
            except Exception:time.sleep(.15)
        else:raise RuntimeError('No LibreOffice connection')
        desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx)
        doc=desktop.loadComponentFromURL('private:factory/scalc','_blank',0,()); sheets=doc.getSheets();sh=sheets.getByIndex(0);sh.Name='Data';sheets.insertNewByName('Other sheet',1);other=sheets.getByName('Other sheet')
        sh.getCellRangeByName('A1:E5').setDataArray((('ID','x','ignored','y','category'),('a',1,99,10,'A'),('b',2,99,20,'B'),('c',3,99,30,'A'),('d',4,99,40,'C')))
        other.getCellRangeByName('B3:B5').setDataArray((('z',),(5,),(7,)))
        controller=doc.getCurrentController();controller.setActiveSheet(sh);controller.select(sh.getCellRangeByName('B2'))
        assert ui.selection_defaults(doc)==('Data','',0)
        controller.select(sh.getCellRangeByName('B1:B5'));assert ui.selection_defaults(doc)==('Data','B1:B5',0)
        controller.select(sh.getCellRangeByName('A1:E5'));assert ui.selection_defaults(doc)==('Data','A1:E5',1)
        controller.select(sh.getCellRangeByName('B1:E5'));assert ui.selection_defaults(doc)==('Data','B1:E5',0)
        ds=assemble(ui.read_blocks(doc,'B1:B5; D1:E5','Data'),id_mode='separate',id_block=ui.read_blocks(doc,'A1:A5','Data')[0]);assert ds.ids==('a','b','c','d') and ds.rows[1]==(2.,20.,'B')
        indep=assemble(ui.read_blocks(doc,'B1:B5; Other sheet!B3:B5','Data'),'independent');assert indep.lengths==(4,2) and indep.rows[-1]==(4.,'')
        sh.getCellRangeByName('F1:F2').setDataArray((('bad',),(0,)));sh.getCellRangeByName('F2').setFormula('=1/0')
        try:ui.read_blocks(doc,'F1:F2','Data')
        except ValueError as exc:assert 'Formula error' in str(exc)
        else:raise AssertionError('Formula errors not detected')
        print('UNO: real range selection, explicit IDs, cross-sheet unequal samples and formula errors OK')
        context=SimpleNamespace(getDocument=lambda:doc,getComponentContext=lambda:ctx)
        # Exercise the real models and peers without starting the interactive event loop.
        def exercise_fields(selector):
            selector.activate('ranges')
            selector.from_sheet(sh.getCellRangeByName('B1:B5'))
            selector.activate('idrange')
            selector.from_sheet(sh.getCellRangeByName('A2:A5'))
            assert selector.dataset().ids == ('a', 'b', 'c', 'd')
            selector.control('mode').selectItemPos(1, True)
            selector.mode_changed('mode')
            assert not selector.control('idrange').isEnabled()
            selector.prepare_data(True, focus=False)
            selector.from_sheet(other.getCellRangeByName('B3:B5'))
            return selector.dataset()

        original = reference_dialog.run_dialog
        reference_dialog.run_dialog = exercise_fields
        try:
            chosen = invoke(context, ui.read_dataset, doc, True)
            assert chosen.lengths == (4, 2) and chosen.mode == 'independent'
        finally:
            reference_dialog.run_dialog = original
        print('UNO: real dialog fields, separate ID and unequal groups OK')
        reports._message=lambda *a,**k:None
        X=np.array([[1.,10.],[2.,20.],[3.,30.],[4.,40.]]);C,N=correlations(X);names=['x','y']
        invoke(context,reports._newreport,'Smoke',[('Summary',[('x','y'),(1,2)]),('Heatmap',heatmap(C,names,'Heatmap')),('Scatter matrix',pair_matrix(X,names,C,N,'Pair matrix'))])
        sh2=sheets.getByName('LibreStats_Smoke');assert sh2.getDrawPage().getCount()==2;assert sh2.getCellRangeByName('A1').getString()=='Summary'
        assert sh.getCellRangeByName('B2').getValue()==1
        print('UNO: report sheet and two SVG graphics inserted; input cells preserved')
    finally:
        if doc:
            try:doc.setModified(False);doc.close(True)
            except Exception:pass
        try:desktop.terminate()
        except Exception:pass
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
