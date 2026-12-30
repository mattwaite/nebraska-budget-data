"""Read a sheet of an .xlsx file with the standard library only."""
import re
import zipfile
import xml.etree.ElementTree as ET
N = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
def sheets(path):
    z = zipfile.ZipFile(path)
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        ss = [''.join(t.text or '' for t in si.iter(N + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml'))]
    rel = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
    out = {}
    for s in ET.fromstring(z.read('xl/workbook.xml')).iter(N + 'sheet'):
        t = rel[[v for k, v in s.attrib.items() if k.endswith('}id')][0]]
        rows = []
        for r in ET.fromstring(z.read('xl/' + t.replace('/xl/', ''))).iter(N + 'row'):
            row = {}
            for c in r:
                v = c.find(N + 'v'); col = re.match('[A-Z]+', c.get('r')).group()
                if c.get('t') == 'inlineStr': row[col] = ''.join(x.text or '' for x in c.iter(N + 't'))
                elif v is not None: row[col] = ss[int(v.text)] if c.get('t') == 's' else v.text
            rows.append(row)
        out[s.get('name')] = rows
    return out
