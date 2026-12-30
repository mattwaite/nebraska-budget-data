"""Word positions for school filing pages. Cached, so it is safe to stop and rerun.

    sch_ocr.py funds    the fund tables near the front, 300 dpi, grid lines erased
    sch_ocr.py locate   every later page at low resolution, to find the general fund worksheet
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

S = __import__('os').path.dirname(__import__('os').path.abspath(__file__)) + '/'
PDF, W = S + 'school_pdfs/', S + 'sch_words/'
os.makedirs(W, exist_ok=True)
ENV = {'PATH': '/opt/homebrew/bin:/usr/bin:/bin', 'OMP_THREAD_LIMIT': '1'}
Image.MAX_IMAGE_PIXELS = None


def long_runs(b, n):
    """Pixels in horizontal runs of at least n dark pixels."""
    c = np.cumsum(np.pad(b.astype(np.int32), ((0, 0), (1, 0))), axis=1)
    full = (c[:, n:] - c[:, :-n]) >= n
    d = np.cumsum(np.pad(full.astype(np.int32), ((0, 0), (n, n))), axis=1)
    return (d[:, n:n + b.shape[1]] - np.pad(d, ((0, 0), (1, 0)))[:, 1:1 + b.shape[1]]) > 0


def clean(im):
    a = np.asarray(im.convert('L')).copy()
    dark = a < 150
    lines = long_runs(dark, 140) | long_runs(dark.T, 75).T
    # widen by a pixel each way to take the lines' soft edges too
    g = lines.copy()
    for ax in (0, 1):
        g |= np.roll(lines, 1, ax) | np.roll(lines, -1, ax)
    a[g] = 255
    return Image.fromarray(a)


def mask(im):
    """Also wipe shaded blocks: areas that are dark well beyond the size of a letter."""
    a = np.asarray(im.convert('L')).copy()
    d = (a < 150).astype(np.int64)
    k = max(20, im.size[0] // 60)
    c = np.pad(d.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    box = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    hot = np.pad(box > k * k * .5, ((0, k - 1), (0, k - 1))).astype(np.int32)
    h = np.zeros((hot.shape[0] + 1, hot.shape[1] + 1), np.int64)
    h[1:, 1:] = hot.cumsum(0).cumsum(1)
    H, W = hot.shape
    y0, x0 = np.maximum(np.arange(H) - k - 3, 0), np.maximum(np.arange(W) - k - 3, 0)
    y1, x1 = np.minimum(np.arange(H) + 4, H), np.minimum(np.arange(W) + 4, W)
    wide = h[np.ix_(y1, x1)] - h[np.ix_(y0, x1)] - h[np.ix_(y1, x0)] + h[np.ix_(y0, x0)]
    a[wide > 0] = 255
    return clean(Image.fromarray(a))


def tsv(png, psm):
    t = subprocess.run(['tesseract', png, '-', '--psm', str(psm), 'tsv'], capture_output=True, text=True, env=ENV, timeout=150).stdout
    out = []
    for l in t.splitlines()[1:]:
        w = l.split('\t')
        if len(w) > 11 and w[11].strip():
            x, y, ww, h = map(int, w[6:10])
            out.append([w[11], x, y, x + ww, y + h])
    return out


def render(f, p, dpi, d):
    o = f'{d}/{p}_{dpi}'
    if f.startswith('NORM_'):   # a page printed small, already enlarged
        i = Image.open(f'{S}norm/{f}.{p}.png')
        i.resize((int(i.width * dpi / 300), int(i.height * dpi / 300)), Image.LANCZOS).save(o + '.png')
        return o + '.png'
    subprocess.run(['pdftoppm', '-r', str(dpi), '-gray', '-f', str(p), '-l', str(p), '-singlefile', '-png', PDF + f, o], capture_output=True, timeout=120)
    return o + '.png' if os.path.exists(o + '.png') else None


def page_words(f, p, dpi, psm, wipe=True):
    path = f'{W}{f}.{p}.{dpi}.{psm}.{"m" if wipe == "m" else "c" if wipe else "r"}.json'
    if os.path.exists(path):
        return json.load(open(path))
    with tempfile.TemporaryDirectory(dir=S) as d:
        png = render(f, p, dpi, d)
        if not png:
            return None
        im = Image.open(png)
        if wipe:
            (mask if wipe == 'm' else clean)(im).save(png)
        r = {'size': im.size, 'words': tsv(png, psm)}
    json.dump(r, open(path, 'w'))
    return r


def funds(f):
    try:
        seen = 0
        for p in range(1, 10):
            r = page_words(f, p, 300, 6)
            if r is None:
                break
            t = ' '.join(w[0] for w in r['words'])
            if re.search(r'2023\s*-\s*2024\s+ACTUAL', t):
                seen = p
            elif seen or re.search(r'CORRESPONDENCE\s+INFORMATION', t):
                break
        return f, seen
    except Exception as e:
        return f, repr(e)[:100]


def locate(a):
    f, p = a
    try:
        r = page_words(f, p, 120, 6, False)
        t = ' '.join(w[0] for w in r['words']) if r else ''
        return f, p, bool(re.search(r'Instruction\s+Except|Office\s+of\s+the\s+Principal|Regular\s+Pupil\s+Transp', t, re.I))
    except Exception as e:
        return f, p, repr(e)[:80]


if __name__ == '__main__':
    F = sorted(x for x in os.listdir(PDF) if x.endswith('.pdf'))
    if sys.argv[1] == 'funds':
        with ProcessPoolExecutor(8) as ex:
            R = list(ex.map(funds, F))
        json.dump(R, open(S + 'sch_funds.json', 'w'))
        print('funds done', len(R), 'without a 2023-24 page:', [r for r in R if not r[1] or isinstance(r[1], str)])
    else:
        T = {r[0]: r for r in json.load(open(S + 'gf_text.json'))}
        old = [(f, p) for f in F if not T[f][3] and T[f][2] <= T[f][1] * .6 for p in range(6, min(T[f][1], 45) + 1)]
        jobs = old if sys.argv[1] == 'locate' else sorted({(f, p) for f in F if not T[f][3] for p in range(6, T[f][1] + 1)} - set(old))
        jobs.sort(key=lambda j: j[1])
        with ProcessPoolExecutor(5) as ex:
            R = list(ex.map(locate, jobs, chunksize=4))
        json.dump(R, open(S + 'sch_%s.json' % sys.argv[1], 'w'))
        print('pages', len(R), 'worksheet pages', sum(r[2] is True for r in R), 'filings', len({r[0] for r in R if r[2] is True}), 'errors', [r for r in R if isinstance(r[2], str)][:5])
