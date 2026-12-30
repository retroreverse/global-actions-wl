"""Read a Borland OMF object: code, fixups (segment images with symbolic targets), publics, segments."""
from pathlib import Path


class Obj:
    def __init__(self, path):
        b = Path(path).read_bytes(); p = 0
        self.lnames = ['']; self.segs = [None]; self.grps = [None]; self.ext = [None]; self.data = {}; self.fix = {}; self.pubs = []; self.comments = []
        th = {}
        while p < len(b):
            t = b[p]; n = b[p + 1] | b[p + 2] << 8; r = b[p + 3:p + 2 + n]; p += 3 + n; wide = t & 1; k = t & ~1; q = 0
            def idx():
                nonlocal q
                v = r[q]; q += 1
                if v & 128: v = (v & 127) << 8 | r[q]; q += 1
                return v
            def name():
                nonlocal q
                l = r[q]; s = r[q + 1:q + 1 + l].decode('latin1'); q += 1 + l; return s
            def num():
                nonlocal q
                v = int.from_bytes(r[q:q + (4 if wide else 2)], 'little'); q += 4 if wide else 2; return v
            if k == 0x96:
                while q < len(r): self.lnames.append(name())
            elif k == 0x98:
                a = r[q]; q += 1
                if a >> 5 == 0: q += 3
                l = num(); nm = idx(); cl = idx(); idx()
                self.segs.append(dict(name=self.lnames[nm], cls=self.lnames[cl], len=l, acbp=a)); i = len(self.segs) - 1
                self.data[i] = bytearray(l); self.fix[i] = {}
            elif k == 0x9a:
                nm = self.lnames[idx()]; m = []
                while q < len(r): q += 1; m.append(idx())
                self.grps.append((nm, m))
            elif k in (0x8c, 0xb4):
                while q < len(r): self.ext.append(name()); idx()
            elif k == 0xb0:
                while q < len(r):
                    self.ext.append(name()); idx(); q += 1
                    for _ in range(1):
                        v = r[q]; q += 1 + {0x81: 2, 0x84: 3, 0x88: 4}.get(v, 0)
            elif k in (0x90, 0xb6):
                g = idx(); s = idx()
                if s == 0: q += 2
                while q < len(r): nm = name(); o = num(); idx(); self.pubs.append((s, o, nm))
            elif k == 0xa0:
                s = idx(); o = num(); self.data[s][o:o + len(r) - q] = r[q:]; cur = (s, o)
            elif k == 0xa2:
                s = idx(); o = num()
                def blk():
                    nonlocal q
                    rep = num(); c = r[q] | r[q + 1] << 8; q += 2
                    if c == 0: l = r[q]; x = r[q + 1:q + 1 + l]; q += 1 + l
                    else: x = b''.join(blk() for _ in range(c))
                    return x * rep
                x = b''
                while q < len(r): x += blk()
                self.data[s][o:o + len(x)] = x; cur = (s, o)
            elif k == 0x9c:
                while q < len(r):
                    c = r[q]; q += 1
                    if not c & 128:
                        fr = c & 64; m = c >> 2 & 7; i = idx() if (m < 3 or not fr) and not (fr and m >= 4) else 0
                        th[bool(fr), c & 3] = (m & (7 if fr else 3), i); continue
                    o = (c & 3) << 8 | r[q]; q += 1; loc = c >> 2 & 15; self_rel = not c & 64
                    f = r[q]; q += 1
                    if f & 128: th[True, f >> 4 & 3]
                    elif f >> 4 & 7 < 3: idx()
                    if f & 8: m, i = th[False, f & 3]
                    else: m = f & 3; i = idx()
                    d = 0
                    if not f & 4: d = num()
                    s, base = cur
                    self.fix[s][base + o] = (loc, self_rel, ('seg', 'grp', 'ext', 'abs')[m & 3], i, d)
