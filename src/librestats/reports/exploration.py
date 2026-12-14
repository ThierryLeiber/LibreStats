"""SVG visual summaries, no matplotlib or platform-specific dependencies."""
from html import escape
from librestats.reports.common import _svg


def _short(name,length=16):
    name=str(name)
    return escape(name if len(name)<=length else name[:length-1]+'…')


def heatmap(matrix,names,title):
    import numpy as np
    p=len(names)
    if not 1<=p<=12: raise ValueError('Heatmap supports 1–12 variables.')
    size=min(30,300/p); x0=245; y0=87; lines=[]
    for j,name in enumerate(names):
        x=x0+(j+.5)*size
        lines.append(f'<text x="{x}" y="{y0-5}" font-size="10" text-anchor="start" transform="rotate(-55 {x} {y0-5})">{_short(name,15)}</text>')
    for i,name in enumerate(names):
        y=y0+i*size
        lines.append(f'<text x="{x0-6}" y="{y+size*.66}" text-anchor="end" font-size="11">{_short(name,28)}</text>')
        for j in range(p):
            r=float(matrix[i,j]); x=x0+j*size
            if not np.isfinite(r): color='#dddddd'; label='NA'; fg='#444444'
            else:
                base=np.array([39,103,158] if r>=0 else [174,72,41]); rgb=np.round(255+(base-255)*min(1,abs(r))).astype(int)
                color='#'+''.join(f'{v:02x}' for v in rgb); label=f'{r:.2f}'; fg='white' if abs(r)>.65 else '#222222'
            lines.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" fill="{color}" stroke="white"/><text x="{x+size/2}" y="{y+size*.66}" text-anchor="middle" font-size="{min(10,size*.30)}" fill="{fg}">{label}</text>')
    return _svg(title,lines)


def pair_matrix(X,names,C,N,title,limit=400):
    import numpy as np
    p=len(names)
    if not 1<=p<=6: raise ValueError('Pair plot supports 1–6 variables.')
    size=min(145,300/p); x0=250; y0=67; lines=[]
    rng=np.random.default_rng(42)
    def positions(x,start,width):
        return start+width*(x-x.min())/(np.ptp(x) or 1)
    for i,name in enumerate(names):
        lines.append(f'<text x="{x0-8}" y="{y0+(i+.5)*size}" text-anchor="end" font-size="11">{_short(name,25)}</text>')
        lines.append(f'<text x="{x0+(i+.5)*size}" y="{y0-5}" text-anchor="middle" font-size="10">{_short(name,9)}</text>')
        for j in range(p):
            x0j=x0+j*size; y0i=y0+i*size; pad=4; inner=size-2*pad
            lines.append(f'<rect x="{x0j}" y="{y0i}" width="{size}" height="{size}" fill="none" stroke="#cccccc"/>')
            mask=np.isfinite(X[:,i])&np.isfinite(X[:,j]); a=X[mask,j]; b=X[mask,i]
            if i==j and len(a):
                h,_=np.histogram(a,bins=min(10,max(3,int(np.sqrt(len(a)))))); w=inner/len(h)
                for k,v in enumerate(h):
                    hh=inner*v/max(1,h.max())
                    lines.append(f'<rect x="{x0j+pad+k*w}" y="{y0i+size-pad-hh}" width="{w*.92}" height="{hh}" fill="#4388bb"/>')
            elif i>j and len(a):
                if len(a)>limit:
                    idx=rng.choice(len(a),limit,replace=False)
                    xx=positions(a,x0j+pad,inner)[idx]; yy=y0i+size-pad-(positions(b,0,inner)[idx])
                else:
                    xx=positions(a,x0j+pad,inner); yy=y0i+size-pad-positions(b,0,inner)
                for x,y in zip(xx,yy): lines.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.7" fill="#17465c" opacity=".55"/>')
            elif i<j:
                r=C[i,j]; label=f'{r:.2f}' if np.isfinite(r) else 'NA'
                lines.append(f'<text x="{x0j+size/2}" y="{y0i+size*.48}" text-anchor="middle" font-size="{min(15,size*.25)}">{label}</text><text x="{x0j+size/2}" y="{y0i+size*.72}" text-anchor="middle" font-size="9">n={N[i,j]}</text>')
    return _svg(title,lines)
