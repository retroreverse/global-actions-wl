"""Compile modules and compare each object's code with the original's segment, instruction by instruction.

    mc.py [-n] [-v] [-f from] [-c count] MODULE ...       -n: do not compile again
"""
import argparse, difflib, re, subprocess, sys, shutil
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE), str(HERE / 'tools')]
import dos, prepare
from omf import Obj
from nelist import Lst
WORK = HERE / 'work/mc'
PLACE = {'TTIGLA': (2, 0, None, 3)}
W = {1: 2, 2: 2, 3: 4, 0: 1, 4: 1, 5: 2, 11: 6}


def lines(code):
    """(addr, len, text) with switch tables cut out."""
    f = WORK / 'code.bin'; u = lambda q: code[q] | code[q + 1] << 8
    def part(a, b):
        o = subprocess.run(['objdump', '-D', '-z', '-b', 'binary', '-m', 'i8086', '-M', 'intel', f'--start-address={a}', f'--stop-address={b}', f],
                           capture_output=True, text=True).stdout
        L = []
        for l in o.splitlines():
            m = re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+?)\s*(?:\t(.*))?$', l)
            if not m: continue
            n = len(m[2].split())
            if m[3] is None and L: L[-1][1] += n; continue
            L.append([int(m[1], 16), n, re.sub(r'\s+', ' ', m[3] or '').strip()])
        return L
    f.write_bytes(code); L = part(0, len(code)); done = set()
    while True:
        new = None
        for i, (a, n, x) in enumerate(L):
            m = re.match(r'jmp WORD PTR cs:\[bx\+0x([0-9a-f]+)\]', x)
            if not m or a in done: continue
            T = int(m[1], 16); back = L[max(0, i - 14):i]
            if T < 0x200 and any(q[2].startswith('loop') for q in back):
                N = T // 2; T = next(int(q[2].split(',')[1], 16) for q in reversed(back) if q[2].startswith('mov bx,0x')); size = 4 * N
            else:
                c = [int(q[2].split(',')[1], 16) for q in reversed(back) if q[2].startswith('cmp bx,')]
                if not c: done.add(a); continue
                size = 2 * (c[0] + 1)
            done.add(a); new = (T, T + size); break
        if not new: return L
        nxt = min([q for q in done if q > new[1]] + [len(code)])
        L = [r for r in L if r[0] + r[1] <= new[0]] + [[new[0], new[1] - new[0], '.table %d' % size]] + part(new[1], len(code))


def canon(code, refs):
    """code: bytes with fixed-up fields zeroed for symbolic refs; refs {off: (width, name)}"""
    out = []
    for a, n, t in lines(bytes(code)):
        r = [refs[o][1] for o in range(a, a + n) if o in refs]
        m = re.match(r'(j\w+|loop\w*|call) (0x[0-9a-f]+)$', t)
        tgt = int(m[2], 16) if m else None
        key = m[1] if m else t
        if t.startswith('.table'): r = []
        if key == 'call' and out and out[-1][1] == 'push cs' and len(out) > 1 and out[-2][1] == 'nop':
            a = out[-2][0]; del out[-2:]; out.append((a, 'call <FAR local>', None)); continue
        if key == 'call' and r: m = None
        if t.startswith('call 0x0:0x0') and r: key = 'call'; r = [x.replace('FAR _', '_') for x in r]; out.append((a, f'call <{r[0]}>', None)); continue
        out.append((a, key + ('  <' + ' '.join(r) + '>' if r else ''), tgt))
    return out


def ref_side(l, mod):
    seg, lo, hi, ds = PLACE[mod]; d = l.ne.segs[seg - 1]['data']; hi = hi or len(d)
    code = bytearray(d[lo:hi]); refs = {}
    owner = lambda s, o: next((m for m, (g, a, b, x) in PLACE.items() if g == s and a <= o < (b or 1 << 16)), None)
    downer = {x: m for m, (g, a, b, x) in PLACE.items()}
    for o, r in l.rel.get(seg, {}).items():
        if not lo <= o < hi: continue
        w = l.ne.WIDTH[r['type']]; t = r['target']; off = o - lo; add = int.from_bytes(d[o:o + 2], 'little') if r['add'] else 0
        for i in range(w): code[off + i] = 0
        if t[0] == 'imp': nm = l.tname(t) + (f'+{add:x}' if add else '')
        elif r['type'] == 2: nm = 'SEG:' + str(downer.get(t[1]) or owner(t[1], t[2]) or t[1])
        else: nm = (l.exp.get((t[1], t[2])) if t[1] != seg or not lo <= t[2] < hi else None) or f'{t[1]}:{t[2]:x}'
        if r['type'] == 3 and t[0] == 'int': nm = 'FAR ' + ('local' if t[1] == seg and lo <= t[2] < hi else l.exp.get((t[1], t[2]), 'other'))
        refs[off] = (w, nm)
    return code, refs


def data_base(o):
    base = {}; at = 0
    for i, s in enumerate(o.segs):
        if s and s['cls'] == 'FAR_DATA': base[i] = at; at += s['len']
    return base


GLOBAL = {}                                               # name: (module, offset in its data segment)


def obj_side(o, mod, info):
    cs = next(i for i, s in enumerate(o.segs) if s and s['cls'] == 'CODE'); code = bytearray(o.data[cs]); refs = {}
    # the data class is laid out in order of segment definition
    base = data_base(o)
    local = {n for s, off, n in o.pubs if s == cs}
    pubs = {(s, off): n for s, off, n in o.pubs}
    info['pubs'] = sorted((off, n) for s, off, n in o.pubs if s == cs)
    info['data'] = sorted((base.get(s, 0) + off, n) for s, off, n in o.pubs if s != cs)
    for off, (loc, rel, kind, i, d) in o.fix[cs].items():
        w = W[loc]; cur = int.from_bytes(code[off:off + 2], 'little')
        if kind == 'seg' and i == cs and rel: code[off:off + 2] = ((cur + d - off - 2) & 65535).to_bytes(2, 'little'); continue
        if kind == 'seg' and i == cs and loc == 1: code[off:off + 2] = ((cur + d) & 65535).to_bytes(2, 'little'); continue
        if kind == 'seg' and i != cs and loc == 1: code[off:off + 2] = ((cur + d + base.get(i, 0)) & 65535).to_bytes(2, 'little'); continue
        if kind == 'ext' and o.ext[i] in GLOBAL and loc != 3:
            tm, at = GLOBAL[o.ext[i]]
            if loc == 1: code[off:off + 2] = ((cur + d + at) & 65535).to_bytes(2, 'little'); continue
            for k in range(w): code[off + k] = 0
            refs[off] = (w, 'SEG:' + tm); continue
        for k in range(w): code[off + k] = 0
        if kind == 'ext': nm = 'FAR local' if loc == 3 and o.ext[i] in local else o.ext[i].lower() + (f'+{(cur + d) & 65535:x}' if (cur + d) & 65535 and loc in (1, 3, 5) else '')
        elif loc == 3: nm = 'FAR local'
        else: nm = 'SEG:' + mod
        refs[off] = (w, nm)
    return code, refs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('-n', action='store_true'); ap.add_argument('-v', action='store_true'); ap.add_argument('-q', action='store_true', help='hide differences in numbers only')
    ap.add_argument('-f', type=lambda x: int(x, 16), default=0); ap.add_argument('-c', type=int, default=60); ap.add_argument('-w', type=int, default=14); ap.add_argument('mods', nargs='+')
    a = ap.parse_args(); WORK.mkdir(parents=True, exist_ok=True)
    if not a.n:
        prepare.stage(WORK)
        (WORK / 'M.BAT').write_bytes(('\r\n'.join(['@echo off', r'path k:\bc31\bin', r'if not exist TTIGLA.H k:\bbsv6\bbsmsx TTIGLA > MSX.LOG'] +
            [f'if exist {m}.OBJ del {m}.OBJ\r\nbcc +CC.CFG {m}.C > {m}.LOG' for m in a.mods] + ['exit']) + '\r\n').encode())
        dos.run(WORK, 'M.BAT')
    l = Lst(HERE / 'ref/TTIGLA.DLL')
    for m in PLACE:
        if (WORK / f'{m}.OBJ').exists():
            o = Obj(WORK / f'{m}.OBJ'); base = data_base(o)
            for g, off, n in o.pubs:
                if g in base: GLOBAL[n] = (m, base[g] + off)
    for m in a.mods:
        for x in (WORK / f'{m}.LOG').read_text('latin1').splitlines():
            if x.startswith(('Error', 'Fatal', 'Warning')): print(x)
        if not (WORK / f'{m}.OBJ').exists(): print(m, 'NO OBJECT'); continue
        o = Obj(WORK / f'{m}.OBJ'); info = {}
        A = canon(*ref_side(l, m)); B = canon(*obj_side(o, m, info)); lo = PLACE[m][1]
        if a.v: print(info['data']); print(o.segs)
        # map of addresses, to compare the targets of jumps
        sm = difflib.SequenceMatcher(None, [x[1] for x in A], [x[1] for x in B], autojunk=False); shown = 0; amap = {}
        for i, j, n in sm.get_matching_blocks():
            for k in range(n): amap[A[i + k][0]] = B[j + k][0]
        fn = lambda addr: ([n for off, n in info['pubs'] if off <= addr] or ['?'])[-1]
        ops = sm.get_opcodes(); tot = 0
        for op, i, j, k, q in ops:
            if op == 'equal':
                for z in range(j - i):
                    x, y = A[i + z], B[k + z]
                    if x[2] is not None and amap.get(x[2]) != y[2]:
                        tot += 1
                        if shown < a.c and x[0] + lo >= a.f: print(f'  ~ {x[0]+lo:04x}/{y[0]:04x} {fn(y[0])}: {x[1]} {x[2]+lo:x} vs {y[2]:x} (want {amap.get(x[2]) and hex(amap.get(x[2]))})'); shown += 1
                continue
            plain = lambda r: [re.sub(r'0x[0-9a-f]+|  <.*>', '#', x[1]) for x in r]
            if a.q and plain(A[i:j]) == plain(B[k:q]): continue
            tot += max(j - i, q - k)
            if A[min(i, len(A) - 1)][0] + lo < a.f or shown >= a.c: continue
            print(f'  -- {fn(B[min(k, len(B)-1)][0])}')
            hide = lambda t, f: re.sub(r'0x[0-9a-f]+', '<hidden>', t) if f == '_glareg' else t   # activation check
            here = fn(B[min(k, len(B) - 1)][0])
            for x in A[i:j][:a.w]: print(f'   - {x[0]+lo:04x} {hide(x[1], here)} {hex(x[2]+lo) if x[2] is not None else ""}'); shown += 1
            for x in B[k:q][:a.w]: print(f'   + {x[0]:04x} {hide(x[1], here)} {hex(x[2]) if x[2] is not None else ""}'); shown += 1
        print(f'{m}: code {A[-1][0]+1}/{B[-1][0]+1}  differing instructions {tot} of {len(A)}')


if __name__ == '__main__': main()
