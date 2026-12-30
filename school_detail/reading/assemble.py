"""Put every proved table together and test year-to-year continuity."""
import json
from collections import defaultdict, Counter

import eye_check as E

EMPTY = {('Exeter-Milligan-Friend_Public_Schools_B2526.pdf', '2024-2025'),
         ('Exeter-Milligan-Friend_Public_Schools_B2526.pdf', '2023-2024'),
         ('Lawrence-Nelson_Public_Schools_B2526.pdf', '2023-2024'),
         ('Sandy_Creek_Schools_B2526.pdf', '2023-2024')}
Y = ('2023-2024', '2024-2025', '2025-2026')


def load():
    by = defaultdict(dict)
    for r in json.load(open('sch_solved.json')):
        if r[3] and not r[4]:
            by[(r[0], r[2])][r[1]] = (r[3], 'software', r[5], r[6])
    for fn in ('sch_solved2.json', 'sch_solved3.json'):
        for (f, p, y), T, b, h in json.load(open(fn)):
            if T and not b:
                by[(f, y)].setdefault(p, (T, 'software', [], h))
    for (f, y), (p, T, _, _) in E.load().items():
        by[(f, y)] = {p: (T, 'eye', [], '')}
    return by


def breaks(a, b):
    """Funds whose year-end balance is not next year's opening balance."""
    out = []
    for n in dict.fromkeys(list(a) + list(b)):
        x, y = a.get(n, {}).get('end') or 0, b.get(n, {}).get('beg') or 0
        if n != 'TOTAL' and abs(x - y) > 2:
            out.append((n, x, y))
    return out


if __name__ == '__main__':
    by = load()
    print('missing', [(f[:30], y) for f in E.chk for y in Y if (f, y) not in by and (f, y) not in EMPTY])
    for (f, y), v in sorted(by.items()):
        if len({round(t[0]['TOTAL']['spend']) for t in v.values()}) > 1:
            print('pages differ', f[:30], y, {p: [round(t[0]['TOTAL'].get(c) or 0) for c in ('beg', 'spend', 'end')] for p, t in v.items()})
    fx = [(f[:24], y, x) for (f, y), v in by.items() for t in v.values() for x in t[2]]
    print('repairs', len(fx), fx[:10])
    q, L = Counter(), []
    for f in E.chk:
        for a, b in zip(Y, Y[1:]):
            A, B = by.get((f, a)), by.get((f, b))
            if not A or not B:
                continue
            A, B = list(A.values())[-1], list(B.values())[0]
            if B[1] == 'eye':
                q['next year read by eye'] += 1
                continue
            br = breaks(A[0], B[0])
            q['match' if not br else 'differs'] += 1
            if br:
                L.append((f[:26], b[:4], br[:3], len(br)))
    print(q)
    for x in L[:50]:
        print(x)
