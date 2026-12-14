"""ui.common — LibreStats."""
from librestats.context import get_context


def _doc():
    doc = get_context().getDocument()
    if not doc.supportsService('com.sun.star.sheet.SpreadsheetDocument'):
        raise ValueError('Ouvrir un classeur Calc.')
    return doc


def _message(text, error=False):
    win = get_context().getDocument().getCurrentController().getFrame().getContainerWindow()
    from com.sun.star.awt.MessageBoxType import ERRORBOX, INFOBOX
    win.getToolkit().createMessageBox(win, ERRORBOX if error else INFOBOX, 1, 'LibreStats', str(text)).execute()


def _sheet(doc, name):
    sheets = doc.getSheets()
    if not sheets.hasByName(name):
        sheets.insertNewByName(name, sheets.getCount())
    return sheets.getByName(name)


def _write(doc, name, rows):
    sheet = _sheet(doc, name)
    cursor = sheet.createCursor(); cursor.gotoEndOfUsedArea(False)
    a = cursor.getRangeAddress()
    sheet.getCellRangeByPosition(0, 0, a.EndColumn, a.EndRow).clearContents(1023)
    width = max(map(len, rows))
    data = tuple(tuple(list(r)+['']*(width-len(r))) for r in rows)
    sheet.getCellRangeByPosition(0,0,width-1,len(data)-1).setDataArray(data)
    head = sheet.getCellRangeByPosition(0,0,width-1,0)
    head.CellBackColor = 0x17465C; head.CharColor = 0xFFFFFF; head.CharWeight = 150
    for j in range(width):
        sheet.getColumns().getByIndex(j).OptimalWidth = True
    return sheet


def _make_dialog(d,title,width,height,closeable=True):
    import uno
    ctx=get_context().getComponentContext(); sm=ctx.ServiceManager
    model=sm.createInstanceWithContext('com.sun.star.awt.UnoControlDialogModel',ctx)
    model.Width=width; model.Height=height; model.Title=title
    model.Closeable = closeable
    def add(name,typ,x,y,w,h,**kw):
        c=model.createInstance('com.sun.star.awt.UnoControl'+typ+'Model')
        for a,b in dict(Name=name,PositionX=x,PositionY=y,Width=w,Height=h,**kw).items():
            if a in ('StringItemList','SelectedItems'):
                uno.invoke(c,'setPropertyValue',(a,uno.Any('[]string' if a=='StringItemList' else '[]short',b)))
            else: c.setPropertyValue(a,b)
        model.insertByName(name,c)
    def peer():
        dialog=sm.createInstanceWithContext('com.sun.star.awt.UnoControlDialog',ctx)
        dialog.setModel(model); parent=d.getCurrentController().getFrame().getContainerWindow()
        dialog.createPeer(parent.getToolkit(),parent); return dialog
    return add,peer


def _ask(title,fields):
    d=_doc(); add,peer=_make_dialog(d,'LibreStats — '+title,320,40+22*len(fields))
    for i,(key,label,default) in enumerate(fields):
        add(key+'l','FixedText',8,8+22*i,150,13,Label=label); add(key,'Edit',160,6+22*i,152,16,Text=str(default))
    y=12+22*len(fields); add('ok','Button',180,y,63,16,Label='Analyser',PushButtonType=1,DefaultButton=True); add('cancel','Button',249,y,63,16,Label='Annuler',PushButtonType=2)
    dlg=peer()
    try:
        if dlg.execute()!=1: return None
        return {key:dlg.getControl(key).getText().strip() for key,_,_ in fields}
    finally: dlg.dispose()


def _raw():
    from librestats.ui.data import read_dataset
    dataset=read_dataset(_doc())
    return None if dataset is None else dataset.legacy()


def _num(raw):
    import numpy as np
    if any(not isinstance(v,(float,int)) for r in raw for v in r): raise ValueError('Valeurs numériques complètes requises.')
    X=np.asarray(raw,float)
    if not np.isfinite(X).all(): raise ValueError('Valeurs non finies.')
    return X


def _guard(fn):
    from functools import wraps
    @wraps(fn)
    def run(*args):
        try: return fn()
        except Exception as e: _message(str(e),True)
    return run


def _choose_variables(title,names,groups,fields=()):
    # Each group: key, label, multiple, default indices.
    d=_doc(); width=340; h=25+83*len(groups)+22*len(fields)+24
    add,peer=_make_dialog(d,'LibreStats — '+title,width,h)
    y=8
    for key,label,multi,default in groups:
        add(key+'label','FixedText',8,y,324,12,Label=label)
        add(key,'ListBox',8,y+13,324,65,MultiSelection=multi,StringItemList=tuple(names),SelectedItems=tuple(default))
        y+=83
    for key,label,default in fields:
        add(key+'label','FixedText',8,y,205,13,Label=label)
        if isinstance(default,tuple):
            add(key,'ListBox',215,y-2,117,15,Dropdown=True,StringItemList=default,SelectedItems=(0,))
        else: add(key,'Edit',215,y-2,117,15,Text=str(default))
        y+=22
    add('ok','Button',198,y,63,16,Label='Continuer',PushButtonType=1,DefaultButton=True)
    add('cancel','Button',269,y,63,16,Label='Annuler',PushButtonType=2)
    dlg=peer()
    try:
        if dlg.execute()!=1:return None
        result={key:list(dlg.getControl(key).getSelectedItemsPos()) for key,_,_,_ in groups}
        for key,_,default in fields:
            c=dlg.getControl(key); result[key]=c.getSelectedItem() if isinstance(default,tuple) else c.getText().strip()
        return result
    finally:dlg.dispose()


def _subset(raw,ix):
    return [[r[i] for i in ix] for r in raw]


def _role_dialog(title,names,labels,defaults,fields=(),outputs=()):
    import unohelper
    from com.sun.star.awt import XActionListener
    roles=list(defaults); d=_doc(); add,peer=_make_dialog(d,'LibreStats — '+title,340,155+22*len(fields)+(38+16*((len(outputs)+1)//2) if outputs else 0))
    def items():return tuple(f'{labels[r]}  |  {name}' for r,name in zip(roles,names))
    add('hint','FixedText',8,7,324,12,Label='Sélectionner les lignes (Ctrl+clic), puis attribuer un rôle.')
    add('vars','ListBox',8,22,324,72,MultiSelection=True,StringItemList=items())
    for i,label in enumerate(labels):add('role'+str(i),'Button',8+109*i,98,105,16,Label=label)
    y=119
    for key,label,default in fields:
        if key=='rotation' and any(o[0]=='do_rotation' for o in outputs):
            add('do_rotation','CheckBox',8,y,324,14,Label='Rotation factorielle (facultative)',State=0)
            y+=16
        add(key+'label','FixedText',8,y,205,13,Label=label)
        if isinstance(default,tuple):add(key,'ListBox',215,y-2,117,15,Dropdown=True,StringItemList=default,SelectedItems=(0,))
        else:add(key,'Edit',215,y-2,117,15,Text=str(default))
        y+=22
    if outputs:
        add('outlabel','FixedText',8,y,324,13,Label='Résultats supplémentaires (facultatifs)')
        y+=18
        visible=[o for o in outputs if o[0]!='do_rotation']
        for i,(key,label,checked) in enumerate(visible):
            add(key,'CheckBox',8+164*(i%2),y+16*(i//2),324 if len(visible)==1 else 160,14,Label=label,State=int(checked))
        y+=16*((len(visible)+1)//2)+4
    add('ok','Button',198,y+7,63,16,Label='Continuer',PushButtonType=1,DefaultButton=True)
    add('cancel','Button',269,y+7,63,16,Label='Annuler',PushButtonType=2)
    dlg=peer()
    class Listener(unohelper.Base,XActionListener):
        def __init__(self,role):self.role=role
        def disposing(self,event):pass
        def actionPerformed(self,event):
            box=dlg.getControl('vars'); selected=tuple(box.getSelectedItemsPos())
            if not selected:return
            if labels[self.role]=='Dépendante Y':
                if len(selected)!=1:return _message('Sélectionner une seule variable Y.',True)
                for j,r in enumerate(roles):
                    if r==self.role:roles[j]=2
            for j in selected:roles[j]=self.role
            box.removeItems(0,box.getItemCount());box.addItems(items(),0);box.selectItemsPos(selected,True)
    listeners=[]
    try:
        for i in range(len(labels)):
            listener=Listener(i);listeners.append(listener);dlg.getControl('role'+str(i)).addActionListener(listener)
        if dlg.execute()!=1:return None
        result={'roles':roles}
        for key,_,default in fields:
            c=dlg.getControl(key);result[key]=c.getSelectedItem() if isinstance(default,tuple) else c.getText().strip()
        for key,_,_ in outputs:result[key]=bool(dlg.getControl(key).getState())
        return result
    finally:dlg.dispose()


def _xy_roles(names,title):
    if len(names)<2:raise ValueError('Au moins deux variables requises.')
    opt=_role_dialog(title,names,('Dépendante Y','Explicative X','Ignorée'),[1]*(len(names)-1)+[0])
    if opt is None:return None
    y=[i for i,r in enumerate(opt['roles']) if r==0]; x=[i for i,r in enumerate(opt['roles']) if r==1]
    if len(y)!=1 or not x:raise ValueError('Choisir une variable Y et au moins une X.')
    return y[0],x
