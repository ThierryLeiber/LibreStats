"""reports.common — LibreStats."""
from librestats.context import get_context
from librestats.ui.common import _doc, _message, _write


def _svg_plot(sheet, svg, y, height, width=18000):
    import uno, tempfile, os
    from pathlib import Path
    ctx=get_context().getComponentContext()
    provider=ctx.ServiceManager.createInstanceWithContext('com.sun.star.graphic.GraphicProvider',ctx)
    fd,path=tempfile.mkstemp(suffix='.svg'); os.close(fd)
    try:
        Path(path).write_text(svg,encoding='utf-8')
        prop=uno.createUnoStruct('com.sun.star.beans.PropertyValue'); prop.Name='URL'; prop.Value=uno.systemPathToFileUrl(path)
        graphic=provider.queryGraphic((prop,))
        if graphic is None: raise ValueError('SVG non importé')
        shape=_doc().createInstance('com.sun.star.drawing.GraphicObjectShape')
        sheet.getDrawPage().add(shape); shape.Graphic=graphic
        pos=uno.createUnoStruct('com.sun.star.awt.Point'); pos.X=300; pos.Y=y
        size=uno.createUnoStruct('com.sun.star.awt.Size'); size.Width=width; size.Height=height
        shape.setPosition(pos); shape.setSize(size)
    finally: os.unlink(path)


def _svg(title, lines, width=900, height=400):
    from html import escape
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><text x="20" y="25" font-family="sans-serif" font-size="18">{escape(title)}</text>'+''.join(lines)+'</svg>'


def _clean(v):
    import numpy as np
    if isinstance(v,(np.integer,int)): return int(v)
    if isinstance(v,(np.floating,float)): return float(v) if np.isfinite(v) else 'NA'
    return str(v) if v is not None else ''


def _table_rows(labels,A): return [(label,*map(_clean,row)) for label,row in zip(labels,A)]


def _plot_xy(title,x,ys,labels=None,scatter=False):
    import numpy as np
    from html import escape
    x=np.asarray(x,float); ys=[np.asarray(y,float) for y in ys]; xmin,xmax=x.min(),x.max(); ymin=min(y.min() for y in ys); ymax=max(y.max() for y in ys)
    xx=lambda z: 75+790*(z-xmin)/(xmax-xmin or 1); yy=lambda z: 330-275*(z-ymin)/(ymax-ymin or 1)
    lines=['<path d="M75 55 V330 H865" fill="none" stroke="#333"/>']; colors=['#17465c','#b36a19','#25836f','#8b5a9e']
    for t in range(6):
        a=xmin+(xmax-xmin)*t/5; b=ymin+(ymax-ymin)*t/5
        lines.append(f'<text x="{xx(a)}" y="350" text-anchor="middle" font-size="11">{a:.3g}</text><text x="5" y="{yy(b)+4}" font-size="11">{b:.3g}</text>')
    for i,y in enumerate(ys):
        c=colors[i%len(colors)]
        if not scatter: lines.append('<polyline points="'+' '.join(f'{xx(a)},{yy(b)}' for a,b in zip(x,y))+'" fill="none" stroke="'+c+'" stroke-width="2"/>')
        for a,b in zip(x,y): lines.append(f'<circle cx="{xx(a)}" cy="{yy(b)}" r="3" fill="{c}"/>')
        if labels: lines.append(f'<text x="{75+190*i}" y="380" fill="{c}">{escape(labels[i])}</text>')
    return _svg(title,lines)


def _newreport(base,sections):
    d=_doc(); name='LibreStats_'+base; i=2
    while d.Sheets.hasByName(name): name='LibreStats_'+base+'_'+str(i); i+=1
    rows=[]; heads=[]; plots=[]
    for title,table in sections:
        if rows: rows.append(('',))
        heads.append(len(rows)); rows.append((title,))
        if isinstance(table,str):
            plots.append((len(rows),table))
            if 'Dendrogramme —' in table:
                from librestats.modules.clustering import _dendro_dimensions
                _,height=_dendro_dimensions(table); rows.extend([('',)]*((height+499)//500+2))
            else:rows.extend([('',)]*22)
        else: rows.extend(tuple(_clean(v) for v in r) for r in table)
    sh=_write(d,name,rows); width=max(map(len,rows)); sh.getCellRangeByPosition(0,0,width-1,len(rows)-1).getRows().Height=500
    for h in heads:
        rng=sh.getCellRangeByPosition(0,h,width-1,h); rng.CellBackColor=0x17465C; rng.CharColor=0xffffff; rng.CharWeight=150
    sh.getColumns().getByIndex(0).Width=6500
    warnings=[]
    for row,svg in plots:
        try:
            if 'Dendrogramme —' in svg:
                from librestats.modules.clustering import _dendro_dimensions
                w,h=_dendro_dimensions(svg);_svg_plot(sh,svg,row*500,h,w)
            else:_svg_plot(sh,svg,row*500,8000)
        except Exception as e: warnings.append(str(e))
    d.CurrentController.setActiveSheet(sh); _message('Analyse terminée : '+name+ ('\nGraphiques : '+ '; '.join(warnings) if warnings else ''))


def _factor_svg(title,points,labels,vectors,vnames,axislabels,circle=False,supp=(),point_supp=()):
    import numpy as np
    from html import escape
    P=np.asarray(points,float).reshape(-1,2); V=np.asarray(vectors,float).reshape(-1,2)
    allp=np.vstack((P,V)); good=allp[np.isfinite(allp).all(1)]
    lim=1.15 if circle else max(1e-8,float(np.abs(good).max())*1.25) if good.size else 1
    # Equal scale in both directions, including after insertion into Calc.
    cx,cy=450,205; radius=155; scale=radius/lim
    xx=lambda v:cx+scale*v; yy=lambda v:cy-scale*v
    lines=[f'<path d="M{cx-radius} {cy} H{cx+radius} M{cx} {cy-radius} V{cy+radius}" stroke="#999" stroke-dasharray="4 3"/>']
    if circle:lines.append(f'<circle cx="{cx}" cy="{cy}" r="{scale}" fill="none" stroke="#777"/>')
    ticks=[-1,-.5,.5,1] if circle else [-lim*.8,-lim*.4,lim*.4,lim*.8]
    for t in ticks:
        lines.append(f'<path d="M{xx(t)} {cy-3} v6 M{cx-3} {yy(t)} h6" stroke="#888"/><text x="{xx(t)}" y="{cy+15}" text-anchor="middle" font-size="10" fill="#555">{t:.2g}</text><text x="{cx-6}" y="{yy(t)-4}" text-anchor="end" font-size="10" fill="#555">{t:.2g}</text>')
    for i,(x,y) in enumerate(P):
        if not np.isfinite([x,y]).all():continue
        color='#bd5725' if i in point_supp else '#17465c'
        lines.append(f'<circle cx="{xx(x)}" cy="{yy(y)}" r="3" fill="{color}"/>')
        if len(P)<=100:lines.append(f'<text x="{xx(x)+5}" y="{yy(y)-5}" font-size="11" fill="{color}">{escape(str(labels[i]))}</text>')
    for i,(x,y) in enumerate(V):
        if not np.isfinite([x,y]).all():continue
        color='#bd5725' if i in supp else '#25836f'; X,Y=xx(x),yy(y)
        ang=np.arctan2(Y-cy,X-cx); a=7
        lines.append(f'<path d="M{cx} {cy} L{X} {Y} M{X-a*np.cos(ang-.5)} {Y-a*np.sin(ang-.5)} L{X} {Y} L{X-a*np.cos(ang+.5)} {Y-a*np.sin(ang+.5)}" fill="none" stroke="{color}" stroke-width="2"/>')
        lines.append(f'<text x="{X+5}" y="{Y-5}" font-size="12" fill="{color}">{escape(str(vnames[i]))}</text>')
    lines.extend([f'<text x="450" y="390" text-anchor="middle" font-size="13">{escape(axislabels[0])}</text>',f'<text x="270" y="42" font-size="13">{escape(axislabels[1])}</text>'])
    if circle or point_supp:lines.append('<text x="620" y="55" font-size="12" fill="#bd5725">Orange : supplémentaires</text>')
    return _svg(title,lines)
