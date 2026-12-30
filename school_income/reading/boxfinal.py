# Settled boxes: (state aid, motor vehicle taxes). Typed from the page where the programs failed or disagreed.
import collections
import csv
import json

from boxread import M, aid, m, mvp, paid, read

EYE = {'Cozad': (1941825, 500000), 'North Platte': (9115739, 2310000), 'Anselmo': (823102, 140000), 'Axtell': (850000, 110000), 'Brady': (767749, 90000), 'Crawford': (420886, 110000),
       'Creighton Comm': (584000, 168000), 'Dorchester': (508321, 110000), 'Falls City': (1420286, 575000),
       'Garden County': (358395, 222000), 'Isanti': (4016575, 1500), 'Lawrence-N': (362849, 148499),
       'Leyton': (595429, 75000), 'Lincoln Public': (82566211, 24000000), 'Loomis': (1229054, 13000),
       'Loup City': (470493, 180000), 'Loup County': (135858, 0), 'Meridian': (1200023, 10000),
       'Minatare': (2787236, 50000), 'Morrill': (830994, 160000), 'Osceola': (490110, 175000), 'Palmer': (1654077, 96000),
       'Papillion': (0, 0), 'Pender': (1246526, 245000), 'Perkins': (659133, 375000), 'Red Cloud': (727423, 80000),
       'Sandy Creek': (737985, None), 'Scottsbluff': (18426446, 1495000), 'Scribner': (264650, 195000),
       'Shickley': (383841, 128800), 'Stapleton': (390906, 0), 'Superior': (646011, 260000), 'TriCounty': (1332544, 270000),
       'UMO': (7551401, 1500), 'Wallace': (275000, 85000), 'Winnebago': (7485328, 18500), 'Winside': (926560, 11900)}
OPEN = {'Gretna': 24002983, 'Sterling': 1727078, 'Exeter': 0}
R = '../../school_detail/'
F = collections.defaultdict(dict)
for r in csv.DictReader(open(R + 'school_detail.csv')):
    if r['item'] == 'General' and r['table'] == 'funds':
        k = r['subdivision_name'], r['budget_year'][:4]
        F[k][r['category']] = float(r['amount'])
        F[k]['p'] = r['pdf_page']


def final():
    X = read()
    out = {}
    for n, r in X.items():
        ids = [m[n]] + (['76-0068-000'] if n.startswith('Exeter') else [])
        off = (sum(paid[x][2] for x in ids), sum(float(aid[x]['M']) for x in ids))
        mp = sum(mvp.get(x, 0) for x in ids)
        e = [k for k in EYE if n.startswith(k)]
        if e:
            a, v = EYE[e[0]]
        else:
            A = [r[x]['aid'] for x in r]
            a = next(z for t in off for z in A if z is not None and abs(z - t) <= 1)
            V = [r[x]['mv'] for x in r if r[x]['mv'] is not None]
            v = max(V, key=V.count)
            assert V.count(v) > 1 and .5 < v / mp < 1.7, n
        b = F[n, '2025']
        o = [OPEN[k] for k in OPEN if n.startswith(k)]
        beg = o[0] if o else F[n, '2024'].get('ending_balance', 0)
        out[n] = dict(ids=ids, aid=a, mv=v, off=off, typed=bool(e), beg=beg, tax=b.get('property_tax', 0),
                      pre=b['resources_before_property_tax'], res=b['resources'], page=b['p'])
    return out


if __name__ == '__main__':
    O = final()
    q = collections.Counter()
    json.dump(O, open('boxfinal.json', 'w'), indent=0)
    for n, x in O.items():
        rest = x['pre'] - x['beg'] - x['aid'] - (x['mv'] or 0)
        s = min(abs(x['aid'] - t) for t in x['off'])
        q['aid exact' if s <= 1 else 'aid differs'] += 1
        if s > 1:
            print('AID', n, x['aid'], x['off'])
        if rest < 0 or rest / x['res'] > .45:
            print('REST', n, int(rest), {k: x[k] for k in ('pre', 'beg', 'aid', 'mv', 'tax', 'res')})
    print(q, sum(x['aid'] for x in O.values()))
    o = json.load(open('afr.json'))
    V = {(y, a, c): v for y in o for a, c, v in o[y]['rows']}
    d = [(aid[i]['B'], paid[i][1], V.get(('2024', i, '01-1-03110-000'), 0)) for i in paid]
    print('2024-25 aid list = report', sum(abs(b - c) <= 2 for a, b, c in d), [x for x in d if abs(x[1] - x[2]) > 2][:14])
    i = m['Valentine Community Schools']
    print('Valentine 2023-24', {c: V.get(('2023', i, '01-1-0%s-000' % c)) for c in ('1100', '1125', '1510', '3110', '3120', '3130', '3131', '3400', '4530')})
    print('Valentine', {c: v for (y, a, c), v in V.items() if a == i and y == '2023' and c.startswith('01')})
