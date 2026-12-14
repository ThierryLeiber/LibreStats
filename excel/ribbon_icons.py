"""Original RibbonX artwork. Build dependency: CairoSVG."""
from cairosvg import svg2png
from xml.etree import ElementTree as ET

ink, teal, amber = '#17465C', '#00877E', '#D77918'


def path(d, color=ink, width=2.5):
    return f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none"/>'


def dots(points,color=teal,r=2.5):
    return ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>' for x,y in points)


art = {
    'Stats': path('M5 26V18',ink,5)+path('M13 26V5',teal,5)+path('M21 26V11',amber,5)+path('M29 26V20',ink,4),
    'Ward': path('M8 16V4H24V12')+path('M3 27V16H13V27M19 27V12H29V27',teal)+dots([(3,27),(13,27)],ink)+dots([(19,27),(29,27)],amber),
    'Kmeans': dots([(5,6),(12,4),(9,12)],ink,3.5)+dots([(22,10),(28,15),(21,18)],teal,3.5)+dots([(6,23),(14,26)],amber,3.5),
    'ACP': path('M16 3V29M3 16H29',ink,1.6)+path('M6 26L26 6H19M26 6V13',teal)+path('M16 16L7 7V13M7 7H13',amber),
    'AFC': path('M3 3H29V29H3ZM3 16H29M16 3V29',ink,3)+dots([(10,10),(22,22)],teal,4),
    'ACM': dots([(7,8),(22,24)],teal,5)+path('M20 5H28V13H20Z',ink,3)+path('M4 27L9 18L14 27Z',amber,3),
    'OLS': path('M3 26L29 5',ink)+dots([(5,19),(11,24),(15,11),(24,15),(21,5)]),
    'Logit': path('M3 27C23 27 9 5 29 5',teal,4)+dots([(6,19),(26,13)],ink,3),
    'Poisson': path('M3 27Q23 27 28 3',ink,4)+dots([(6,20),(14,16),(20,8)],amber,3),
    'Tests': '<path d="M22 14Q26 24 30 25H22Z" fill="#D77918"/>'+path('M2 25C10 25 9 5 16 5S22 25 30 25',teal)+path('M2 26H30',ink)+path('M22 8V25',amber,2)
}
for name, ends in {'Single':(10,22),'Complete':(3,29),'Average':(6,26)}.items():
    art[name] = path(f'M{ends[0]} 16H{ends[1]}',ink,3)+dots([(3,10),(10,16),(3,22)],teal,3)+dots([(29,10),(22,16),(29,22)],amber,3)
    if name=='Complete':
        art[name] += path('M3 10H29M3 22H29',ink,2)
    if name=='Average':
        art[name] += path('M16 10V22',ink,3)


def embed(out):
    rels=ET.Element('Relationships',xmlns='http://schemas.openxmlformats.org/package/2006/relationships')
    for key,body in art.items():
        size=32 if key in ('Stats','Ward','ACP','OLS','Tests') else 16
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 32 32" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
        target=f'images/{key}.png'
        out.writestr('customUI/'+target,svg2png(bytestring=svg.encode()))
        ET.SubElement(rels,'Relationship',Id='icon'+key,Target=target,
                      Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/image')
    out.writestr('customUI/_rels/customUI.xml.rels',ET.tostring(rels))
