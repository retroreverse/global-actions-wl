"""Annotated listing of a 16-bit NE DLL's code segments, split in functions.

    nelist.py DLL [--map MAP] seg [start [end]]      hex offsets
"""
import os
import re, subprocess, sys, tempfile, bisect
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'tools')]
from ne import NE
GSBL = Path(os.environ.get('RETRO_WORKSPACE', '.')) / 'research/point-patches-fromtag/work/td/build/drive/BBSV6/DLIB/GSBLIMP.LIB'
DEFS = {'MAJORBBS': Path(os.environ.get('RETRO_WORKSPACE', '.')) / 'research/dos-ico/work/wg101d/dlib/majorbbs.def',
        'GALME': Path(os.environ.get('RETRO_WORKSPACE', '.')) / 'research/dos-ico/work/wg101d/dlib/gmedef.def'}
DATASEG = {1: 4, 2: 3}


def ordinals():
    out = {}
    for mod, path in DEFS.items():
        for m in re.finditer(r'^\s+(\S+)\s+@(\d+)', path.read_text('latin1'), re.M):
            out[mod, int(m[2])] = m[1].lower()
    from impdef import entries
    for mod, o, n in entries(GSBL): out[mod, o] = n.lower()
    return out


class Lst:
    def __init__(self, path):
        self.ne = NE(path); self.ords = ordinals()
        self.exp = {self.ne.entries[o]: n.lower() for n, o in self.ne.names if o in self.ne.entries}
        self.names = dict(self.exp)
        nf = HERE / 'work/names.txt'
        if nf.exists():
            for l in nf.read_text().splitlines():
                p = l.split()
                if len(p) >= 2: s, o = p[0].split(':'); self.names[int(s), int(o, 16)] = p[1]
        self.rel = {}
        for r in self.ne.rels: self.rel.setdefault(r['seg'], {})[r['off']] = r
        self.cache = {}

    def tname(self, t):
        if t[0] == 'imp': return self.ords.get((t[1], t[2]), f'{t[1]}.{t[2]}')
        if t[0] == 'int':
            s, o = t[1], t[2]
            return self.names.get((s, o), f's{s}:{o:x}')
        return str(t)

    def text(self, seg, off):
        d = self.ne.segs[seg - 1]['data']
        if off >= len(d): return None
        e = d.find(b'\0', off)
        s = d[off:e if e >= 0 else off + 80]
        if len(s) >= 1 and all(32 <= c < 127 or c in (7, 9, 10, 13, 27, 8, 12) or c > 127 for c in s): return s[:90].decode('latin1').encode('unicode_escape').decode()
        return None

    def raw(self, seg):
        if seg in self.cache: return self.cache[seg]
        d = bytearray(self.ne.segs[seg - 1]['data']); rel = self.rel.get(seg, {})
        for o, r in rel.items():
            if r['add'] and r['target'][0] != 'int': continue
            for i in range(NE.WIDTH[r['type']]): d[o + i] = 0
        t = tempfile.NamedTemporaryFile(delete=False); t.write(d); t.close()
        def part(a, b):
            o = subprocess.run(['objdump', '-D', '-b', 'binary', '-m', 'i8086', '-M', 'intel', f'--start-address={a}', f'--stop-address={b}', t.name], capture_output=True, text=True).stdout
            L = []
            for l in o.splitlines():
                m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*(?:\t(.*))?$', l)
                if not m: continue
                x = int(m[1], 16); n = len(m[2].split())
                if m[3] is None and L: L[-1][1] += n; continue
                L.append([x, n, re.sub(r'\s+', ' ', m[3] or '').strip()])
            return L
        L = part(0, len(d)); self.sw = getattr(self, 'sw', {}); u = lambda q: d[q] | d[q + 1] << 8
        done = set()
        while True:                                       # switch tables are data: cut them out one at a time
            new = None
            for i, (a, n, x) in enumerate(L):
                m = re.match(r'jmp WORD PTR cs:\[bx\+0x([0-9a-f]+)\]', x)
                if not m or a in done: continue
                T = int(m[1], 16)
                back = L[max(0, i - 14):i]
                if T < 0x200 and any(q[2].startswith('loop') for q in back):
                    N = T // 2; T = next(int(q[2].split(',')[1], 16) for q in reversed(back) if q[2].startswith('mov bx,0x'))
                    vals = [u(T + 2 * k) for k in range(N)]; tg = [u(T + 2 * N + 2 * k) for k in range(N)]; size = 4 * N
                else:
                    c = next(int(q[2].split(',')[1], 16) for q in reversed(back) if q[2].startswith('cmp bx,'))
                    N = c + 1; vals = list(range(N)); tg = [u(T + 2 * k) for k in range(N)]; size = 2 * N
                done.add(a); self.sw[seg, a] = (vals, tg); new = (T, T + size); break
            if not new: break
            nxt = min([q for q in done if q > new[1]] + [len(d)])
            L = [r for r in L if r[0] + r[1] <= new[0]] + [[new[0], new[1] - new[0], '.table']] + part(new[1], len(d))
        Path(t.name).unlink()
        self.cache[seg] = (d, L); return d, L

    def listing(self, seg):
        """(addr, len, text, [refs])"""
        d, L = self.raw(seg); rel = self.rel.get(seg, {})
        for a, n, t in L:
            refs = []
            for o in range(a, a + n):
                if o in rel:
                    r = rel[o]; k = {2: 'seg', 3: 'ptr', 5: 'off'}.get(r['type'], '?')
                    refs.append((k, self.tname(r['target']), r['target']))
            yield a, n, t.replace('WORD PTR ', 'w ').replace('BYTE PTR ', 'b ').replace('DWORD PTR ', 'd ').replace('PTR ds:', 'PTR ').replace('w ds:', 'w ').replace('b ds:', 'b ').replace('Dw ds:', 'Dw '), refs

    def starts(self, seg):
        s = {o for (g, o) in self.exp if g == seg}
        for r in self.ne.rels:
            t = r['target']
            if t[0] == 'int' and t[1] == seg and r['type'] == 3: s.add(t[2])
        d, L = self.raw(seg)
        end = False
        prev = None
        for a, n, t in L:
            if t.startswith('push') and re.search(r'push cs$', t): pass
            if t.startswith('call 0x') and ':' not in t: s.add(int(t.split()[1], 16))
        for i in range(len(L)):
            if L[i][2] == 'retf' or L[i][2] == 'ret' or L[i][2] == 'leave' and False:
                j = i + 1
                if j < len(L) and L[j][2] == '.table': j += 1
                if j < len(L): s.add(L[j][0])
        return sorted(s)


def show(l, seg, lo, hi, mask=lambda a: False):
    ds = DATASEG.get(seg)
    st = set(l.starts(seg))
    for a, n, t, refs in l.listing(seg):
        if a < lo or a >= hi: continue
        if a in st: print(f'\n;=== {seg}:{a:04x} {l.names.get((seg, a), "")}')
        note = ' '.join(f'<{k} {nm}>' for k, nm, _ in refs)
        if not refs:
            m = re.match(r'(?:push|mov \w+,) ?(?:0x)([0-9a-f]+)$', t)
            if m and int(m[1], 16) > 32:
                s = l.text(ds, int(m[1], 16)) if ds else None
                if s and len(s) > 0: note = f'; "{s}"'
        if mask(a): t = re.sub(r'0x[0-9a-f]{2,}', '0x##', t); note = re.sub(r'"[^"]*"', '"##"', note)
        print(f'{a:04x} {t}  {note}'.rstrip())


if __name__ == '__main__':
    p = sys.argv[1:]; l = Lst(p[0]); seg = int(p[1])
    lo = int(p[2], 16) if len(p) > 2 else 0; hi = int(p[3], 16) if len(p) > 3 else 1 << 16
    show(l, seg, lo, hi)
