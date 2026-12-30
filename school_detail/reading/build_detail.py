"""Write school_detail/ in the data repo from the proved readings."""
import csv
import html
import json
import os
import re

import cont
import eye_check as E

REPO = '../../'
OUT = REPO + 'school_detail/'
os.makedirs(OUT, exist_ok=True)
Y = cont.A.Y
BASIS = dict(zip(Y, ('actual', 'actual_or_estimated', 'adopted_budget')))
ORDER = ['General', 'Depreciation', 'Employee Benefit', 'Contingency', 'Activities', 'School Nutrition', 'Bond',
         'Special Building', 'Qualified Capital Purpose Undertaking', 'Cooperative', 'Student Fee', 'CICF',
         'Capital Projects', 'Elementary Learning Center']
CATS = [('pre', 'resources_before_property_tax'), ('tax', 'property_tax'), ('res', 'resources'),
        ('sped', 'spending_special_education'), ('non', 'spending_other'), ('spend', 'spending'),
        ('reserve', 'cash_reserve'), ('end', 'ending_balance')]
LINES = {2: 'Instruction, except special education', 3: 'Special education instruction',
         4: 'Student support, special education', 6: 'Student support, other', 7: 'Instructional support',
         9: 'Board of Education', 10: 'Executive administration', 11: 'District legal services',
         12: 'Office of the principal', 13: 'Business services', 14: 'Buildings and grounds',
         15: 'Vehicle purchase and maintenance', 16: 'Student transportation, regular',
         17: 'Student transportation, special education', 19: 'Community services',
         20: 'Categorical grants from corporations', 21: 'State categorical programs', 22: 'Debt services',
         23: 'Federal programs', 25: 'Transfers to other funds', 26: 'Interfund loans or repayments'}

LC = next(f for f in E.chk if f.startswith('Learning_Comm'))
LCT = {'2025-2026': (7, [('General', 742186, 0, 470000, 272186), ('Capital Projects', 1547125, 1281323.83, 874000, 1954448.83),
                         ('Elementary Learning Center', 24751148.42, 12891772.81, 20482990.38, 17159930.85)], 41213556.06, 21826990.38),
       '2024-2025': (9, [('General', 730186, 0, 470000, None), ('Capital Projects', 1155644, 1247259, 855778, None),
                         ('Elementary Learning Center', 25664844, 12546833, 13460528.58, None)], 41344766, 14786306.58),
       '2023-2024': (11, [('General', 821541, 0, 573355, None), ('Capital Projects', 925627, 1102381, 872364, None),
                          ('Elementary Learning Center', 23217576, 11189452, 8742184, None)], 37256577, 10187903)}
for y, (p, fs, res, sp) in LCT.items():
    T = {}
    for n, pre, tax, out, keep in fs:
        T[n] = {'pre': pre, 'tax': tax, 'res': pre + tax, 'spend': out}
        T[n]['reserve' if keep is not None else 'end'] = keep if keep is not None else pre + tax - out
    T['TOTAL'] = {c: sum(r.get(c, 0) for r in T.values()) for c in T['General']}
    assert abs(T['TOTAL']['res'] - res) < 1 and abs(T['TOTAL']['spend'] - sp) < 1, y
    cont.by[(LC, y)] = {p: (T, 'eye')}

rows, filings, split_missing, typed = [], [], [], []
LOG = {}
for f, p, y, _, log in json.load(open('sch_named.json')):
    LOG[(f, y, p)] = log
GF = json.load(open('gf_final.json')) if os.path.exists('gf_final.json') else {}
blank = {}
for f, c in E.chk.items():
    who = [c['county_name'], c['subdivision_name'], '2025-2026']
    start, notes, used, renamed = len(typed), [], [], 0
    for y in Y:
        v = cont.by.get((f, y))
        if not v:
            assert (f, y) in cont.A.EMPTY, (f, y)
            blank.setdefault(f, []).append(y)
            continue
        p = min(v)
        T, how = v[p][0], v[p][1]
        if f.startswith('Isanti') and y == '2025-2026':
            p = 2  # page 5 is the struck-out copy; the same figures are on page 2
        if f.startswith('Boyd') and 'Other fund: not named' in T:
            T['CICF'] = T.pop('Other fund: not named')
        T = {n: r for n, r in T.items() if n in ('General', 'TOTAL') or max(abs(x or 0) for x in r.values()) > 1}
        assert set(T) <= set(ORDER) | {'TOTAL'}, (f, set(T))
        g = T['General']
        if abs((g.get('sped') or 0) + (g.get('non') or 0) - g['spend']) > 2 or not g.get('sped'):
            split_missing.append((f[:30], y, g.get('sped'), g.get('non'), g['spend']))
            g.pop('sped', None)
            g.pop('non', None)
        total = {k: 0 for k, _ in CATS}
        for n in sorted(set(T) - {'TOTAL'}, key=ORDER.index):
            for k, cat in CATS:
                x = T[n].get(k)
                if x:
                    rows.append(who + [y, BASIS[y], 'funds', n, cat, round(x, 2), 'yes', p])
                    if how == 'eye':
                        typed.append(rows[-1])
                    total[k] += x
        for k, cat in CATS:
            if k in ('sped', 'non') or not total[k]:
                continue
            assert abs(total[k] - (T['TOTAL'].get(k) or 0)) <= 2, (f, y, k)
            rows.append(who + [y, BASIS[y], 'funds', 'Total', cat, round(T['TOTAL'][k], 2), 'yes', p])
            if how == 'eye':
                typed.append(rows[-1])
        used.append(how)
    sheet = GF.get(f)
    if sheet:
        used.append(sheet['how'])
        for j, y in enumerate(Y):
            if not sheet['ties'][j]:
                notes.append('General fund worksheet for %s does not match the fund table; left out' % y)
                continue
            for name, v in sheet['rows']:
                if v[j]:
                    rows.append(who + [y, BASIS[y], 'general_fund', name, '', round(v[j], 2), 'yes', sheet['page']])
                    if sheet['how'] == 'eye':
                        typed.append(rows[-1])
    if f in blank:
        notes.append('Form is blank for ' + ' and '.join(blank[f]))
    if f.startswith(('Blue_Hill', 'Broken_Bow')):
        notes.append('Special education split left out: the amendment did not update it')
    if f.startswith('Omaha'):
        notes.append('Form shows no special education amount for 2024-2025')
    if f == LC:
        notes.append('Different form; the corrected pages are used, not the struck-out originals')
    if c['amended']:
        notes.append('Amended ' + c['amended'])
    filings.append(who + ['page image' if set(used) == {'eye'} else 'software' if 'eye' not in used else 'software and page image',
                          len(typed) - start, 'yes' if sheet else 'no', '; '.join(notes), c['report_link']])

with open(OUT + 'school_detail.csv', 'w', newline='') as h:
    w = csv.writer(h, lineterminator='\n')
    w.writerow('county_name,subdivision_name,filing_year,budget_year,column,table,item,category,amount,totals_agree,pdf_page'.split(','))
    w.writerows(rows)
with open(OUT + 'filings.csv', 'w', newline='') as h:
    w = csv.writer(h, lineterminator='\n')
    w.writerow('county_name,subdivision_name,filing_year,read_from,cells_entered_by_claude,general_fund_worksheet,notes,report_link'.split(','))
    w.writerows(filings)
with open(OUT + 'claude_entered.csv', 'w', newline='') as h:
    w = csv.writer(h, lineterminator='\n')
    w.writerow('county_name,subdivision_name,filing_year,budget_year,column,table,item,category,amount,totals_agree,pdf_page'.split(','))
    w.writerows(typed)
print(len(rows), 'rows', len(filings), 'filings;', sum(r[5] == 'yes' for r in filings), 'worksheets;', 'typed figures', sum(r[4] for r in filings))
print('no special education split', len(split_missing), split_missing)
