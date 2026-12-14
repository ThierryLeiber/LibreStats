"""Build a reproducible OXT from the registry. Run with ordinary Python 3.10+."""
from pathlib import Path
import json, zipfile, xml.etree.ElementTree as ET
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "librestats"
VERSION = "0.2.0a6.post7"
EXT_VERSION = "0.2.0.6.7"
ID = "org.librestats.extension"
OOR = "http://openoffice.org/2001/registry"
XML = "http://www.w3.org/XML/1998/namespace"
MAN = "http://openoffice.org/2001/manifest"
DESC = "http://openoffice.org/extensions/description/2006"
ET.register_namespace("oor", OOR)
ET.register_namespace("manifest", MAN)

def attr(ns, key): return "{" + ns + "}" + key

def xml(el):
    ET.indent(el, space="  ")
    return ET.tostring(el, encoding="utf-8", xml_declaration=True)

def node(parent, name, replace=False):
    props = {attr(OOR,"name"):name}
    if replace: props[attr(OOR,"op")] = "replace"
    return ET.SubElement(parent,"node",props)

def prop(parent,name,value,fr=None):
    p=ET.SubElement(parent,"prop",{attr(OOR,"name"):name})
    ET.SubElement(p,"value").text=value
    if fr is not None:
        ET.SubElement(p,"value",{attr(XML,"lang"):"fr"}).text=fr
        ET.SubElement(p,"value",{attr(XML,"lang"):"en-US"}).text=value

def build(output=None):
    groups=json.loads((SRC/"registry.json").read_text(encoding="utf-8"))
    a=ET.Element(attr(OOR,"component-data"),{attr(OOR,"name"):"Addons",attr(OOR,"package"):"org.openoffice.Office"})
    top=node(node(node(a,"AddonUI"),"OfficeMenuBar"),ID,True)
    prop(top,"Title","LibreStats"); prop(top,"Context","com.sun.star.sheet.SpreadsheetDocument")
    sub=node(top,"Submenu")
    bridge='"""Generated LibreOffice macro bridge."""\nfrom librestats.runtime import configure\nconfigure()\nfrom librestats.registry import dispatch\n'
    commands=[]
    for i,g in enumerate(groups):
        section=node(sub,f"g{i:03}",True);prop(section,"Title",g['en'],g['fr']);prop(section,"Context","com.sun.star.sheet.SpreadsheetDocument")
        items=node(section,"Submenu")
        for j,c in enumerate(g['commands']):
            name=c['id']; assert name.isidentifier() and name not in commands
            commands.append(name)
            item=node(items,f"m{j:03}",True);prop(item,"Title",c['en'],c['fr']);prop(item,"Target","_self")
            prop(item,"URL",f"service:org.librestats.Command?{name}")
            prop(item,"Context","com.sun.star.sheet.SpreadsheetDocument")
            bridge+=f"\ndef {name}(*args):\n    return dispatch(XSCRIPTCONTEXT, {name!r})\n"
    labels=ET.Element(attr(OOR,"component-data"),{attr(OOR,"name"):"CalcCommands",attr(OOR,"package"):"org.openoffice.Office.UI"})
    actions=node(node(labels,"UserInterface"),"Commands")
    sections=json.loads((SRC/"toolbar.json").read_text(encoding="utf-8"))
    ui=a[0]
    toolbar=node(node(ui,"OfficeToolBar"),ID,True)
    items=toolbar
    notebook=node(node(ui,"OfficeNotebookBar"),ID,True)
    images=node(ui,"Images")
    bridge+='\nfrom librestats.ui.toolbar import show\n'
    for i,(key,fr,en,modules) in enumerate(sections):
        name="toolbar_"+key
        commands.append(name)
        url=f"service:org.librestats.Command?{name}"
        action=node(actions,url,True)
        prop(action,"Label",en+" ▾",fr+" ▾")
        prop(action,"Properties","1")
        button=node(items,f"b{i:02}",True)
        prop(button,"Title",en+" ▾",fr+" ▾")
        prop(button,"URL",url)
        prop(button,"Target","_self")
        prop(button,"Context","com.sun.star.sheet.SpreadsheetDocument")
        tab=node(notebook,f"b{i:02}a",True)
        prop(tab,"Title",en+" ▾",fr+" ▾")
        prop(tab,"URL",url)
        prop(tab,"Target","_self")
        prop(tab,"Context","com.sun.star.sheet.SpreadsheetDocument")
        prop(tab,"Style","Icon")
        caption=node(notebook,f"b{i:02}b",True)
        prop(caption,"Title",en+" ▾",fr+" ▾")
        prop(caption,"URL",url.replace("toolbar_","caption_"))
        prop(caption,"Target","_self")
        prop(caption,"Context","com.sun.star.sheet.SpreadsheetDocument")
        prop(caption,"Style","Text")
        image=node(images,ID+"."+key,True)
        prop(image,"URL",url)
        data=node(image,"UserDefinedImages")
        for size,kind in [(16,"Small"),(26,"Big")]:
            prop(data,"Image"+kind+"URL",f"%origin%/icons/{key}{size}.png")
        bridge+=f"\ndef {name}(*args):\n    return show(XSCRIPTCONTEXT, {key!r})\n"
    bridge+='\ng_exportedScripts = ('+', '.join(commands)+',)\n'
    state=ET.Element(attr(OOR,"component-data"),{attr(OOR,"name"):"CalcWindowState",attr(OOR,"package"):"org.openoffice.Office.UI"})
    bar=node(node(node(state,"UIElements"),"States"),"private:resource/toolbar/addon_"+ID,True)
    prop(bar,"UIName","LibreStats","LibreStats")
    for option,value in dict(Docked="true",Visible="false",DockingArea="0",DockPos="0,3",Style="2").items():
        prop(bar,option,value)
    man=ET.Element(attr(MAN,"manifest"))
    for path,kind in [("Scripts/python/Command.py","application/vnd.sun.star.uno-component;type=Python"),("CalcCommands.xcu","application/vnd.sun.star.configuration-data"),("CalcWindowState.xcu","application/vnd.sun.star.configuration-data"),("Addons.xcu","application/vnd.sun.star.configuration-data"),("Scripts/python/","application/vnd.sun.star.framework-script")]:
        ET.SubElement(man,attr(MAN,"file-entry"),{attr(MAN,"full-path"):path,attr(MAN,"media-type"):kind})
    d=ET.Element("description",{"xmlns":DESC});ET.SubElement(d,"identifier",{"value":ID});ET.SubElement(d,"version",{"value":EXT_VERSION}); dn=ET.SubElement(d,"display-name");ET.SubElement(dn,"name",{"lang":"en"}).text="LibreStats 0.2.0 alpha 6.7"
    icon=ET.SubElement(d,"icon"); ET.SubElement(icon,"default",{"{http://www.w3.org/1999/xlink}href":"icons/librestats-42.png"})
    files={"Scripts/python/Command.py":(ROOT/"extension/Command.py").read_bytes(),"CalcCommands.xcu":xml(labels),"CalcWindowState.xcu":xml(state),"Addons.xcu":xml(a),"META-INF/manifest.xml":xml(man),"description.xml":xml(d),"Scripts/python/LibreStats.py":bridge.encode()}
    files["icons/librestats-42.png"]=(ROOT/"assets/icons/librestats-42.png").read_bytes()
    files["icons/librestats.svg"]=(ROOT/"assets/icons/librestats.svg").read_bytes()
    for p in sorted((ROOT/"assets/toolbar").glob("*.png")):
        files["icons/"+p.name]=p.read_bytes()
    for p in sorted(SRC.rglob("*")):
        if p.is_file() and p.suffix in (".py",".json"):
            files["Scripts/python/pythonpath/librestats/"+p.relative_to(SRC).as_posix()]=p.read_bytes()
    output=Path(output or ROOT/"dist"/"LibreStats.oxt");output.parent.mkdir(parents=True,exist_ok=True)
    if output.name != "LibreStats.oxt": raise ValueError("Keep the installed name LibreStats.oxt (macro URI).")
    with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for path,data in sorted(files.items()):
            info=zipfile.ZipInfo(path,(2020,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
    print(output)
    return output
if __name__ == "__main__": build()
