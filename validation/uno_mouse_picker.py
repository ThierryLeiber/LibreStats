"""Linux X11 smoke test, requires Xvfb, generic VCL and Python UNO/Pillow.
Run in a 1280x900 display; coordinates depend on the LibreOffice theme.
No synthetic UNO completion callbacks. Do not run against production profiles.
"""
import sys,time,subprocess,tempfile,pathlib,os,threading,ctypes,ctypes.util
sys.path.append('/usr/lib/python3/dist-packages')
import uno
from librestats.ui.data import _pick_range
from librestats.context import invoke
from types import SimpleNamespace
with tempfile.TemporaryDirectory() as tmp:
    profile=(pathlib.Path(tmp)/'profile').as_uri(); name='tlpicker'+str(os.getpid())
    p=subprocess.Popen(['/usr/bin/libreoffice','-env:UserInstallation='+profile,'--nologo','--nodefault','--norestore','--nofirststartwizard','--accept=pipe,name='+name+';urp;StarOffice.ComponentContext'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    doc=None
    try:
        loc=uno.getComponentContext();res=loc.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver',loc)
        for i in range(80):
            try:ctx=res.resolve('uno:pipe,name='+name+';urp;StarOffice.ComponentContext');break
            except Exception:time.sleep(.15)
        else: raise RuntimeError('No connection')
        desktop=ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop',ctx);doc=desktop.loadComponentFromURL('private:factory/scalc','_blank',0,());sh=doc.Sheets.getByIndex(0);sh.Name='Data';sh.getCellRangeByName('A1:C4').setDataArray((('id','x','y'),('a',1,2),('b',3,4),('c',5,6)))
        c=doc.CurrentController;win=c.Frame.ContainerWindow;win.setPosSize(0,0,1200,850,15);win.setVisible(True)
        context=SimpleNamespace(getDocument=lambda:doc,getComponentContext=lambda:ctx)
        result=[]
        def pick():
            try:result.append(invoke(context,_pick_range,doc))
            except BaseException as e:result.append(repr(e))
        t=threading.Thread(target=pick,daemon=True);t.start();time.sleep(1.5)
        from PIL import ImageGrab; ImageGrab.grab().save(str(pathlib.Path(tmp)/'picker.png'))
        print('Screenshot ready',flush=True)
        # Escape via X11 (not an invented event or mocked UNO callback).
        X=ctypes.CDLL('libX11.so.6');T=ctypes.CDLL('libXtst.so.6');X.XOpenDisplay.restype=ctypes.c_void_p;X.XOpenDisplay.argtypes=[ctypes.c_char_p];d=X.XOpenDisplay(None);assert d
        X.XKeysymToKeycode.argtypes=[ctypes.c_void_p,ctypes.c_ulong];X.XKeysymToKeycode.restype=ctypes.c_uint;T.XTestFakeKeyEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong];X.XFlush.argtypes=[ctypes.c_void_p]
        T.XTestFakeMotionEvent.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_ulong];T.XTestFakeButtonEvent.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,ctypes.c_ulong]
        def move(x,y):T.XTestFakeMotionEvent(d,-1,x,y,0);X.XFlush(d);time.sleep(.12)
        def button(state):T.XTestFakeButtonEvent(d,1,state,0);X.XFlush(d);time.sleep(.12)
        if '--cancel' in sys.argv:
            key=X.XKeysymToKeycode(d,0xff1b);T.XTestFakeKeyEvent(d,key,1,0);T.XTestFakeKeyEvent(d,key,0,0);X.XFlush(d)
        else:
            move(155,178);button(1);move(256,230);button(0)
        time.sleep(.4)
        ImageGrab.grab().save(str(pathlib.Path(tmp)/'picker-selected.png'))
        # no second click
        t.join(3)
        if t.is_alive():
            c.abortRangeSelection();t.join(3)
            raise AssertionError('No native completion event')
        print('Native result:',result,flush=True)
        if '--cancel' in sys.argv:assert result==[None],result
        else:assert len(result)==1 and result[0] and result[0].replace('$','')=='Data!B1:C4',result
    finally:
        if doc:
            try:doc.setModified(False);doc.close(True)
            except Exception:pass
        try:desktop.terminate()
        except Exception:pass
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.terminate()
