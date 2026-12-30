"""Working aid: turn BCC 3.1 code into C-like pseudo code.   dec.py DLL seg start [end]  (hex)

Values are linear forms; memory loads are inlined; `A6` is the argument at bp+6, `L6` the local at bp-6, `D1234` the
module's own data, `sN_1234` another segment's.  Suffix .b byte, .d far pointer or long.
"""
import re, sys, bisect
sys.path.insert(0, sys.path[0])
import nelist as dis

SEGREG = {'es', 'ds', 'ss', 'cs'}
W = ['ax', 'bx', 'cx', 'dx', 'si', 'di', 'bp', 'sp']
JCC = {'je': '==', 'jne': '!=', 'jl': '<', 'jge': '>=', 'jle': '<=', 'jg': '>', 'jb': '<u', 'jae': '>=u', 'jbe': '<=u', 'ja': '>u',
       'js': '<0', 'jns': '>=0', 'jp': 'P', 'jnp': 'NP', 'jo': 'O', 'jno': 'NO'}
NEG = {'==': '!=', '!=': '==', '<': '>=', '>=': '<', '<=': '>', '>': '<=', '<u': '>=u', '>=u': '<u', '<=u': '>u', '>u': '<=u', '<0': '>=0', '>=0': '<0'}


class V:
    __slots__ = ('t', 'k')
    def __init__(self, t=None, k=0): self.t = {a: c for a, c in (t or {}).items() if c}; self.k = k
    def __add__(s, o): 
        t = dict(s.t)
        for a, c in o.t.items(): t[a] = t.get(a, 0) + c
        return V(t, s.k + o.k)
    def neg(s): return V({a: -c for a, c in s.t.items()}, -s.k)
    def mul(s, n): return V({a: c * n for a, c in s.t.items()}, s.k * n)
    def const(s): return not s.t
    def __eq__(s, o): return isinstance(o, V) and s.t == o.t and (s.k - o.k) & 0xffff == 0
    def __str__(s):
        k = ((s.k + 0x8000) & 0xffff) - 0x8000
        if not s.t: return str(k) if -10 <= k < 256 else hex(k & 0xffff) if k > 0 else f'{k}'
        out = ''
        for a, c in s.t.items():
            if c == 1: out += '+' + a
            elif c == -1: out += '-' + a
            else: out += f'{c:+}*{a}'
        out = out.lstrip('+')
        return out + (f'{k:+}' if k else '')
def T(s): return V({s: 1})
def K(n): return V({}, n)


class Dec:
    def __init__(self, lst, seg):
        self.l = lst; self.seg = seg; self.ds = dis.DATASEG[seg]
        self.rows = list(lst.listing(seg)); self.addr = [r[0] for r in self.rows]
        self.reg = {}; self.n = 0

    # --- operands
    def memname(self, segv, lin, size):
        suf = {1: '.b', 2: '', 4: '.d'}[size]
        s = str(segv)
        if s == 'ss' and lin.t == {'bp': 1}:
            k = lin.k; nm = f'A{k:x}' if k > 0 else f'L{-k:x}'
        elif s == 'ds' and not lin.t: nm = self.l.names.get((self.ds, lin.k & 0xffff), f'D{lin.k & 0xffff:x}')
        elif s.startswith('seg:') and not lin.t:
            m = re.match(r'seg:s(\d+)', s)
            if m: nm = self.l.names.get((int(m[1]), lin.k & 0xffff), f's{m[1]}_{lin.k & 0xffff:x}')
            else: nm = f'?{s}_{lin}'
        elif not re.match(r'seg:s\d',s) and lin.t and any(a.startswith('&') for a in lin.t) and s.startswith('seg:'):
            a = next(a for a in lin.t if a.startswith('&')); rest = lin + T(a).neg()
            nm = a[1:] + ('' if not rest.t and not rest.k else f'[{rest}]')
        else:
            b = self.pair(s, lin)
            if b: nm = f'{b[0]}->[{b[1]}]'
            elif s in ('ds',) or re.match(r'seg:s\d',s):
                sg = self.ds if s == 'ds' else int(re.match(r'seg:s(\d+)', s)[1])
                k = lin.k & 0xffff; rest = V(lin.t)
                nm = self.l.names.get((sg, k), f'D{k:x}' if s == 'ds' else f's{sg}_{k:x}') + f'[{rest}]'
            elif s == 'ss': 
                rest = lin + T('bp').neg(); k = rest.k; nm = (f'A{k:x}' if k > 0 else f'L{-k:x}') + f'[{V(rest.t)}]'
            else: nm = f'({s}:{lin})'
        nm += suf
        self.reg[nm] = (s, lin, size)
        return nm

    def pair(self, s, lin):
        for a, c in lin.t.items():
            if c != 1: continue
            if a.startswith('#') and s == a + '.hi': return a, lin + T(a).neg()
            if a.startswith('lo(') and s == 'hi(' + a[3:]: return a[3:-1], lin + T(a).neg()
            r = self.reg.get(a); q = self.reg.get(s)
            if r and q and r[0] == q[0] and q[1] == r[1] + K(2): return a, lin + T(a).neg()
        return None

    def far(self, hi, lo):
        h = str(hi)
        if h == 'ds' and not lo.t:
            k = lo.k & 0xffff; tx = self.l.text(self.ds, k); nm = self.l.names.get((self.ds, k))
            if nm: return '&' + nm
            if tx is not None and len(tx) > 0: return f'&D{k:x}"{tx}"'
            return f'&D{k:x}'
        if h == 'ss':
            if 'bp' in lo.t: r = lo + T('bp').neg(); return '&' + (f'A{r.k:x}' if r.k > 0 else f'L{-r.k:x}') + (f'[{V(r.t)}]' if r.t else '')
        if h.startswith('seg:'):
            m = re.match(r'seg:s(\d+)', h)
            if m and (not lo.t or not any(a.startswith('&') for a in lo.t)):
                k = lo.k & 0xffff; sg = int(m[1]); nm = self.l.names.get((sg, k), f's{sg}_{k:x}')
                return '&' + nm + (f'[{V(lo.t)}]' if lo.t else '')
            return str(lo)
        if h == 'ds':
            k = lo.k & 0xffff; return '&' + self.l.names.get((self.ds, k), f'D{k:x}') + f'[{V(lo.t)}]'
        b = self.pair(h, lo)
        if b: return b[0] + ('' if not b[1].t and not b[1].k else ('+' + str(b[1])).replace('+-', '-'))
        if hi == K(0) and lo == K(0): return 'NULL'
        if hi.const() and lo.const(): return f'{((hi.k & 0xffff) << 16 | lo.k & 0xffff)}L'
        return None

    def parsemem(self, op, refs):
        m = re.match(r'(?:(w|b|d|Dw|Fw|Qw) )?(?:(es|cs|ss|ds):)?\[([^\]]+)\]$', op)
        lin = K(0); sg = None; size = None
        if m:
            size = {'w': 2, 'b': 1, 'd': 4, 'Dw': 4}.get(m[1]); sg = m[2]
            for p in re.findall(r'[+-]?[^+-]+', m[3]):
                sign = -1 if p[0] == '-' else 1; p = p.lstrip('+-')
                if p.startswith('0x'): lin = lin + K(sign * int(p, 16))
                else: lin = lin + (T('bp') if p == 'bp' else self.r[p])
            if sg is None: sg = 'ss' if 'bp' in m[3] else 'ds'
        else:
            m = re.match(r'(?:(w|b|d|Dw) )?(?:(es|cs|ss|ds):)?(0x[0-9a-f]+)$', op)
            if not m or not (m[1] or m[2] or op == m[3]): return None
            size = {'w': 2, 'b': 1, 'd': 4, 'Dw': 4}.get(m[1]); sg = m[2] or 'ds'; lin = K(int(m[3], 16))
        for k, nm, tg in refs:
            if k == 'off': lin = lin + T('&' + nm.lstrip('_')) if tg[0] != 'int' else lin
        sv = self.r[sg] if sg == 'es' else sg
        return sv, lin, size

    def get(self, op, refs, size=2, immref=True):
        op = op.strip()
        if op in W: return T('bp') if op == 'bp' else self.r[op]
        if op in SEGREG: return self.r['es'] if op == 'es' else T(op)
        if re.match(r'[abcd][lh]$', op):
            v = self.r[op[0] + 'x']
            if v.const(): return K(v.k & 255 if op[1] == 'l' else v.k >> 8 & 255)
            s = str(v)
            if op[1] == 'l':
                m = re.match(r'(?:sx|zx)\((.*)\)$', s)
                if m and len(v.t) == 1: return T(m[1])
                if s.endswith('.b') and len(v.t) == 1 and not v.k: return v
                return T(f'lob({s})')
            return T(f'hib({s})')
        if re.match(r'(0x[0-9a-f]+)$', op) and immref != 'mem':
            k = int(op, 16); 
            for kk, nm, tg in refs:
                if kk == 'seg': return T('seg:' + re.sub(r'^_', '', nm) if not nm.startswith('s') or ':' not in nm else 'seg:' + nm.split(':')[0]) if tg[0] != 'int' else T(f'seg:s{tg[1]}')
                if kk == 'off': return T('&' + nm.lstrip('_')) + K(k) if tg[0] != 'int' else K(k)
            return K(((k + 0x8000) & 0xffff) - 0x8000)
        m = self.parsemem(op, refs)
        if not m: return T('?' + op)
        sv, lin, sz = m; sz = sz or size
        return T(self.memname(sv, lin, sz))

    def put(self, op, v, refs, size=2):
        op = op.strip()
        if op in W: 
            if op in ('si', 'di'):
                if str(v) == op: return
                self.emit(f'{op} = {v}'); self.r[op] = T(op); self.kill(op); return
            self.r[op] = v; return
        if op == 'es': self.r['es'] = v; return
        if op in ('ds', 'ss'): return
        if re.match(r'[abcd][lh]$', op):
            x = op[0] + 'x'; o = self.r[x]
            if op[1] == 'l': self.r[x] = v if not o.const() or not v.const() or True else v; self.half[x] = o
            else:
                if v.const() and v.k == 0: self.r[x] = T(f'zx({self.r[x]})') if not self.r[x].const() else K(self.r[x].k & 255)
                else: self.r[x] = T(f'mk({v},{self.r[x]})')
            return
        sv, lin, sz = self.parsemem(op, refs); sz = sz or size
        nm = self.memname(sv, lin, sz)
        # pair stores: hi then lo
        self.emit(f'{nm} = {v}', store=(str(sv), lin, sz, v))
        self.kill(nm)

    def kill(self, nm):
        for x in list(self.r):
            v = self.r[x]
            if any(nm == a or (nm in a and not nm.startswith('#') and re.search(r'(?<![\w.])' + re.escape(nm) + r'(?![\w.])', a)) for a in v.t) and x != nm:
                self.r[x] = V({(f'old({a})' if nm in a and not a.startswith('old') else a): c for a, c in v.t.items()}, v.k)

    def emit(self, s, store=None):
        self.out.append([self.cur, s, store])

    # --- function
    def func(self, lo, hi):
        i0 = bisect.bisect_left(self.addr, lo); i1 = bisect.bisect_left(self.addr, hi)
        R = self.rows[i0:i1]; ad = [r[0] for r in R]; idx = {a: i for i, a in enumerate(ad)}
        # block leaders
        lead = {lo}; tgt = {}
        for i, (a, n, t, refs) in enumerate(R):
            m = re.match(r'(j\w+|loop\w*) (0x[0-9a-f]+)$', t)
            if m:
                q = int(m[2], 16); tgt[i] = q; lead.add(q)
                if i + 1 < len(R): lead.add(ad[i + 1])
            elif t.startswith('jmp') and i + 1 < len(R):
                lead.add(ad[i + 1])
                for q in self.l.sw.get((self.seg, a), ((), ()))[1]: lead.add(q)
            elif t == '.table' or t.startswith('ret') and i + 1 < len(R): 
                if i + 1 < len(R): lead.add(ad[i + 1])
        L = sorted(x for x in lead if x in idx); blocks = []
        for k, a in enumerate(L):
            e = idx[L[k + 1]] if k + 1 < len(L) else len(R); blocks.append((idx[a], e))
        bi = {a: k for k, a in enumerate(L)}
        succ = []
        for k, (b, e) in enumerate(blocks):
            t = R[e - 1][2]; s = []
            if e - 1 in tgt:
                if tgt[e - 1] in bi: s.append(bi[tgt[e - 1]])
                if not t.startswith('jmp') and k + 1 < len(blocks): s.append(k + 1)
            elif t.startswith('jmp') and (self.seg, R[e - 1][0]) in self.l.sw:
                s += [bi[q] for q in dict.fromkeys(self.l.sw[self.seg, R[e - 1][0]][1]) if q in bi]
            elif t.startswith(('ret', 'jmp', '.table')): pass
            elif k + 1 < len(blocks): s.append(k + 1)
            succ.append(s)
        pred = [[] for _ in blocks]
        for k, s in enumerate(succ):
            for q in s: pred[q].append(k)
        # liveness of ax bx cx dx es
        RR = ['ax', 'bx', 'cx', 'dx', 'es']
        def usedef(t, refs):
            u, d = set(), set()
            p = t.split(' ', 1); op = p[0]; args = [x.strip() for x in p[1].split(',')] if len(p) > 1 else []
            def rs(x): 
                o = set()
                for q in RR:
                    if re.search(r'\b' + q + r'\b', x) or q != 'es' and re.search(r'\b' + q[0] + '[lh]\\b', x): o.add(q)
                return o
            if op in ('mov', 'lea', 'les', 'movzx', 'pop'):
                if args and args[0] in RR: d.add(args[0])
                elif args: 
                    u |= rs(args[0])
                for x in args[1:]: u |= rs(x)
                if op == 'les': d.add('es')
            elif op in ('xor', 'sub') and len(args) == 2 and args[0] == args[1]: d |= rs(args[0])
            elif op == 'cwd': u.add('ax'); d.add('dx')
            elif op == 'cbw': u.add('ax')
            elif op in ('imul', 'mul', 'div', 'idiv') and len(args) == 1: u |= {'ax'} | ({'dx'} if 'div' in op else set()) | rs(args[0]); d |= {'ax', 'dx'}
            elif op == 'imul' and len(args) == 3: u |= rs(args[1]); d |= rs(args[0])
            elif op == 'call': 
                nm = refs[0][1] if refs else ''
                if '@' in nm: u |= {'ax', 'bx', 'cx', 'dx'}
                d |= {'ax', 'bx', 'cx', 'dx', 'es'}
            elif op in ('rep', 'repnz', 'repz'): u |= {'cx', 'es', 'ax'}; d.add('cx')
            else:
                for x in args: u |= rs(x)
            return u, d
        use = []; de = []
        for b, e in blocks:
            u, d = set(), set()
            for i in range(b, e):
                x, y = usedef(R[i][2], R[i][3]); u |= x - d; d |= y
            use.append(u); de.append(d)
        livein = [set() for _ in blocks]; ch = True
        while ch:
            ch = False
            for k in reversed(range(len(blocks))):
                o = set().union(*[livein[q] for q in succ[k]]) if succ[k] else set()
                n = use[k] | (o - de[k])
                if n != livein[k]: livein[k] = n; ch = True
        epi = set()
        for k, (b, e) in enumerate(blocks):
            if all(re.match(r'(pop (ds|si|di|bp|es)|leave|retf?|mov sp,bp)', R[i][2]) for i in range(b, e)) and R[e - 1][2].startswith('ret'): epi.add(k)
        state = {}; self.stmts = []; self.uses = {}
        body = []
        for k, (b, e) in enumerate(blocks):
            self.out = []; self.half = {}
            ps = pred[k]
            if k in epi and k: 
                body.append((L[k], [], None, k)); 
                if len(ps) == 0: pass
                continue
            if len(ps) == 1 and ps[0] in state: self.r = dict(state[ps[0]][0]); self.st = list(state[ps[0]][1]); self.em = dict(state[ps[0]][2])
            else:
                self.r = {x: T(x.upper()) for x in RR}; self.st = []; self.em = {}
                same = [state[p] for p in ps if p in state]
                if same and len(same) == len(ps):
                    for x in RR:
                        if all(q[0][x] == same[0][0][x] for q in same): self.r[x] = same[0][0][x]
            self.r['si'] = T('si'); self.r['di'] = T('di')
            cond = None; flags = None; term = None
            for i in range(b, e):
                a, n, t, refs = R[i]; self.cur = a
                p = t.split(' ', 1); op = p[0]; args = p[1].split(',') if len(p) > 1 else []
                try: x = self.step(op, args, refs, t, a)
                except Exception as ex: self.emit(f'/* {t} {refs} !! {ex!r} */'); x = None
                if x and x[0] == 'flags': flags = x
                if i in tgt or op.startswith('ret') or op == 'jmp':
                    if i not in tgt: term = ('ret', self.retv()) if op.startswith('ret') else ('ijmp', self.swtext(a))
                    elif op == 'jmp': term = ('goto', tgt[i])
                    elif op in JCC: term = ('if', self.cond(op, flags), tgt[i])
                    else: term = ('if', t.split()[0] + ' ' + str(self.r['cx']), tgt[i])
            # carry
            if self.st and any(len(pred[q]) > 1 for q in succ[k]) and not all(q in epi for q in succ[k]):
                self.emit('PUSH ' + ', '.join(self.args(len(self.st)))); self.st = []
            for q in succ[k]:
                if q in epi: continue
                if len(pred[q]) > 1:
                    for x in sorted(livein[q] & set(RR)):
                        if str(self.r[x]) != x.upper() and self.em.get(x) != str(self.r[x]):
                            self.em[x] = str(self.r[x])
                            self.emit(f'{x.upper()} = {self.r[x]}  /*->{L[q]:x}*/')
            state[k] = (dict(self.r), list(self.st), dict(self.em))
            if term and term[0] == 'goto' and term[1] in bi and bi[term[1]] in epi: term = ('ret', self.retv())
            if term is None and k + 1 < len(blocks) and k + 1 in epi: term = ('ret', self.retv())
            if term and term[0] == 'if' and term[2] in bi and bi[term[2]] in epi: term = ('ifret', term[1], self.retv())
            body.append((L[k], self.out, term, k))
        return self.render(body, L)

    def swtext(self, a):
        v, t = self.l.sw.get((self.seg, a), ((), ()))
        g = {}
        for x, y in zip(v, t): g.setdefault(y, []).append(x)
        return f'switch ({self.r["bx"]}) ' + '; '.join(','.join(map(str, x)) + f': L{y:x}' for y, x in g.items())

    def retv(self):
        a = self.r['ax']; d = self.r['dx']
        f = self.far(d, a)
        s = str(a)
        if s == 'AX': return ''
        if f and str(d) != 'DX': return f
        return s

    def cond(self, op, fl):
        if not fl: return f'{op}?'
        _, a, b, kind = fl; r = JCC[op]
        if kind == 'test': return f'({a} & {b}) {r} 0' if str(a) != str(b) else f'{a} {r} 0'
        if kind == 'res': return f'{a} {r} 0'
        return f'{a} {r} {b}'

    def step(self, op, args, refs, t, a):
        r = self.r
        if t.startswith('jmp w cs') or t == '.table': return
        if op in JCC or op == 'jmp' and not t.startswith('jmp ') is False and re.match(r'jmp 0x', t): return
        if op in ('nop', 'leave', 'enter', 'ret', 'retf', 'cld'): return
        if op == 'mov':
            sz = 1 if re.match(r'[abcd][lh]$', args[0]) or re.match(r'[abcd][lh]$', args[1]) else 2
            d, s = args
            if d == 'ds' or (d == 'bp'): return
            if re.match(r'0x', d): d = 'ds:' + d if sz else d
            if s.startswith('0x') and re.match(r'(al|ax)$', d) and not refs and 0: pass
            immref = True
            rf = [x for x in refs]
            # which operand has the reloc
            if len(refs) == 2: v = self.get(s, [refs[1]], sz); self.put(d, v, [refs[0]], sz); return
            if re.match(r'\w\w$', d): v = self.get(s, refs, sz); self.put(d, v, [], sz)
            elif s.startswith('0x') and refs and refs[0][0] in ('seg',): self.put(d, self.get(s, refs, sz), [], sz)
            else: v = self.get(s, [], sz); self.put(d, v, refs, sz)
            return
        if op == 'push':
            if args[0] in ('cs',): return
            if args[0] in ('bp',): return
            if args[0] in ('si', 'di', 'ds') and not self.out and not self.st and a - self.fstart < 16: return
            self.st.append(self.get(args[0], refs)); return
        if op == 'pop':
            v = self.st.pop() if self.st else None
            if args[0] in ('ds', 'bp', 'si', 'di') : return
            if args[0] == 'cx' and self.calls and self.calls[-1][1] == a: return
            if v is not None: self.put(args[0], v, refs)
            return
        if op in ('les', 'lds'):
            sv, lin, _ = self.parsemem(args[1], refs)
            lo = self.memname(sv, lin, 2); hi = self.memname(sv, lin + K(2), 2)
            self.put(args[0], T(lo), []); r['es'] = T(hi); return
        if op == 'lea':
            sv, lin, _ = self.parsemem(args[1], refs); self.put(args[0], lin, []); return
        if op == 'cbw': r['ax'] = T(f'{r["ax"]}') if r['ax'].const() is False else r['ax']; r['ax'] = T(f'sx({r["ax"]})') if not r['ax'].const() else r['ax']; return
        if op == 'cwd': r['dx'] = T(f'sgn({r["ax"]})'); return
        if op in ('add', 'sub', 'adc', 'sbb', 'and', 'or', 'xor', 'cmp', 'test'):
            d, s = args
            if d == 'sp':
                n = int(s, 16)
                if op == 'add': self.pops(n // 2, a)
                return
            sz = 1 if re.match(r'(b |[abcd][lh]$)', d) or re.match(r'(b |[abcd][lh]$)', s) else 2
            if op == 'xor' and d == s: self.put(d, K(0), []); return ('flags', K(0), K(0), 'cmp')
            x = self.get(d, refs if not re.match(r'\w\w$', d) else [], sz); y = self.get(s, refs if re.match(r'\w\w$', d) else [], sz)
            if op == 'cmp': return ('flags', x, y, 'cmp')
            if op == 'test' or (op == 'or' and d == s): return ('flags', x, y, 'test')
            if op == 'add': v = x + y
            elif op == 'sub': v = x + y.neg()
            else: v = T(f'({x} {dict(adc="+c", sbb="-c", **{"and": "&", "or": "|", "xor": "^"})[op]} {y})')
            self.put(d, v, refs if not re.match(r'\w\w$', d) else [], sz)
            return ('flags', v, K(0), 'res')
        if op in ('inc', 'dec', 'neg', 'not'):
            sz = 1 if re.match(r'(b |[abcd][lh]$)', args[0]) else 2
            x = self.get(args[0], refs, sz)
            v = x + K(1) if op == 'inc' else x + K(-1) if op == 'dec' else x.neg() if op == 'neg' else T(f'~{x}')
            self.put(args[0], v, refs, sz); return ('flags', v, K(0), 'res')
        if op in ('shl', 'shr', 'sar', 'rcl', 'rcr'):
            sz = 1 if re.match(r'(b |[abcd][lh]$)', args[0]) else 2
            x = self.get(args[0], refs, sz); n = args[1]
            if op == 'shl' and re.match(r'(0x[0-9a-f]+|1)$', n): v = x.mul(1 << int(n, 16))
            else: v = T(f'({x} {dict(shl="<<", shr=">>u", sar=">>", rcl="<<c", rcr=">>c")[op]} {self.get(n, []) if not n.isdigit() else n})')
            self.put(args[0], v, refs, sz); return ('flags', v, K(0), 'res')
        if op == 'imul' and len(args) == 3:
            x = self.get(args[1], refs); self.put(args[0], x.mul(int(args[2], 16)), []); return
        if op in ('imul', 'mul'):
            y = self.get(args[0], refs); v = T(f'({r["ax"]} * {y})'); r['dx'] = T(f'hi{v}'); r['ax'] = v; return
        if op in ('idiv', 'div'):
            y = self.get(args[0], refs); x = r['ax']; hi = r['dx']
            r['ax'] = T(f'({x} / {y})'); r['dx'] = T(f'({x} % {y})'); return
        if op == 'xchg':
            x, y = self.get(args[0], refs), self.get(args[1], refs); self.put(args[0], y, refs); self.put(args[1], x, refs); return
        if op == 'call':
            self.n += 1; id = f'#{self.n}'
            if refs and refs[0][0] == 'ptr': nm = refs[0][1].lstrip('_')
            elif refs: nm = '*' + str(self.get(args[0], refs))
            elif re.match(r'0x[0-9a-f]+$', args[0]): nm = self.l.names.get((self.seg, int(args[0], 16)), f'f{int(args[0], 16):04x}').lstrip('_')
            else: nm = '*' + str(self.get(args[0], refs))
            idx = self.rows[bisect.bisect_left(self.addr, a) + 1:][:2]
            n = 0
            q = [x[2] for x in idx]
            if q and q[0].startswith('add sp,'): n = int(q[0][7:], 16) // 2
            elif q and q[0] == 'pop cx': n = 1; self.calls.append((id, idx[0][0]))
            extra = ''
            if nm.endswith('@') or 'f_l' in nm:
                extra = f' /*dx:ax={r["dx"]}:{r["ax"]} cx:bx={r["cx"]}:{r["bx"]}*/'
                if 'div' in nm or 'mod' in nm: n2 = 4; ar = self.args(4); self.st = self.st[:-4]; 
                elif 'scopy' in nm: ar = self.args(4); self.st = self.st[:-4]
                else: ar = []
                self.emit(f'{id} = {nm}({", ".join(ar)}){extra}')
            else:
                ar = self.args(n)
                self.emit(f'{id} = {nm}({", ".join(ar)})')
            self.uses[id] = 0
            for x in ('ax',): r[x] = T(id)
            r['dx'] = T(id + '.hi'); r['bx'] = T('BX?'); r['cx'] = T('CX?'); r['es'] = T('ES?')
            return
        self.emit(f'/* {t} {[x[1] for x in refs]} */')

    def args(self, n):
        s = self.st[-n:][::-1] if n else []; out = []; i = 0
        miss = n - len(s)
        while i < len(s):
            if i + 1 < len(s):
                f = self.far(s[i + 1], s[i])
                if f == 'NULL' and True: f = None
                if f and not (s[i].const() and s[i + 1].const()): out.append(f); i += 2; continue
            out.append(str(s[i])); i += 1
        return out + (['PUSHED'] if miss > 0 else [])

    def pops(self, n, a):
        self.st = self.st[:-n] if n <= len(self.st) else []

    # --- output
    def render(self, body, L):
        # merge hi/lo stores
        flat = []
        for ba, out, term, k in body:
            o2 = []
            for s in out:
                if s[2] and o2 and o2[-1][2]:
                    p, q = o2[-1][2], s[2]
                    lo = hi = None
                    if p[0] == q[0] and p[2] == q[2] == 2:
                        if p[1] == q[1] + K(2): hi, lo = p, q
                        elif q[1] == p[1] + K(2): hi, lo = q, p
                    if hi:
                        f = self.far(hi[3], lo[3]) or f'({hi[3]}:{lo[3]})'
                        nm = o2[-1][1].split(' = ')[0] if lo is p else s[1].split(' = ')[0]
                        o2[-1] = [o2[-1][0], f'{nm}.d = {f}', None]; continue
                o2.append(s)
            flat.append([ba, [x[1] for x in o2], term])
        # inline single-use call results in the same block
        for b in flat:
            st = b[1]; tail = '' if not b[2] else ' '.join(str(x) for x in b[2][1:])
            i = 0
            while i < len(st):
                m = re.match(r'(#\d+) = (.*)$', st[i], re.S)
                if m:
                    pat = re.compile(re.escape(m[1]) + r'(?!\d)(\.hi)?')
                    where = [j for j in range(i + 1, len(st)) if pat.search(st[j])]
                    n = sum(len(pat.findall(st[j])) for j in where) + len(pat.findall(tail))
                    other = any(pat.search(x) for c in flat if c is not b for x in c[1] + ([' '.join(map(str, c[2][1:]))] if c[2] else []))
                    if n == 0 and not other: st[i] = m[2]
                    elif n == 1 and not other:
                        if where: st[where[0]] = pat.sub(lambda _: m[2], st[where[0]]); del st[i]; continue
                        elif b[2]:
                            b[2] = tuple(pat.sub(lambda _: m[2], x) if isinstance(x, str) else x for x in b[2]); del st[i]; continue
                i += 1
        # fold  if(c) goto A; goto B; A:
        i = 0
        while i + 1 < len(flat):
            a, b = flat[i], flat[i + 1]
            if a[2] and a[2][0] == 'if' and not b[1] and b[2] and b[2][0] in ('goto', 'ret') and i + 2 < len(flat) and a[2][2] == flat[i + 2][0]:
                m = re.match(r'(.*) (\S+) (\S+)$', a[2][1])
                c = self.negc(a[2][1])
                jumped = any(x[2] and x[2][0] in ('goto', 'if') and x[2][-1] == b[0] for x in flat)
                if not jumped:
                    a[2] = ('if', c, b[2][1]) if b[2][0] == 'goto' else ('ifret', c, b[2][1]); del flat[i + 1]; continue
            i += 1
        self.swt = {q for (sg, a), (v, t) in self.l.sw.items() if sg == self.seg for q in t}
        used = {x[2][-1] for x in flat if x[2] and x[2][0] in ('goto', 'if')}
        return self.struct(flat, used)

    def negc(self, c):
        m = re.match(r'(.*) (==|!=|<=u|>=u|<u|>u|<=|>=|<|>|<0|>=0) (\S.*)$', c, re.S)
        # choose the top level operator: last one at depth 0
        d = 0; best = None
        for q in re.finditer(r'[()\[\]]| (==|!=|<=u|>=u|<u|>u|<=|>=|<|>|<0|>=0) ', c):
            if q[0] in '([': d += 1
            elif q[0] in ')]': d -= 1
            elif d == 0: best = q
        if best: return c[:best.start()] + f' {NEG[best[1]]} ' + c[best.end():]
        return f'!({c})'

    def struct(self, flat, used):
        pos = {b[0]: i for i, b in enumerate(flat)}
        out = []
        jumps = [(i, b[2][-1]) for i, b in enumerate(flat) if b[2] and b[2][0] in ('goto', 'if')]
        def go(i, j, ind, consumed):
            while i < j:
                a, st, term = flat[i]
                tj = [x for x in jumps if x[1] == a and x[0] not in consumed]
                if tj or a in self.swt: out.append('  ' * max(ind - 1, 0) + f' L{a:x}:')
                for s in st: out.append('  ' * ind + s + ';')
                if term:
                    if term[0] == 'ret': out.append('  ' * ind + f'return {term[1]};')
                    elif term[0] == 'ifret': out.append('  ' * ind + f'if ({term[1]}) return {term[2]};')
                    elif term[0] == 'ijmp': out.append('  ' * ind + f'/* {term[1]} */')
                    elif term[0] == 'goto': 
                        if i not in consumed: out.append('  ' * ind + f'goto L{term[1]:x};')
                    else:
                        q = pos.get(term[2])
                        if q is not None and i < q <= j:
                            # body i+1..q entered only from inside
                            inner_ok = all((i <= x[0] < q) or not (i < pos.get(x[1], -1) < q) for x in jumps)
                            if inner_ok:
                                last = flat[q - 1][2]; els = None
                                if last and last[0] == 'goto' and pos.get(last[1], -1) > q and pos[last[1]] <= j and q - 1 > i:
                                    r = pos[last[1]]
                                    if all((q <= x[0] < r) or not (q < pos.get(x[1], -1) < r) for x in jumps): els = r
                                out.append('  ' * ind + f'if ({self.negc(term[1])}) {{')
                                if els:
                                    go(i + 1, q, ind + 1, consumed | {i, q - 1})
                                    out.append('  ' * ind + '} else {'); go(q, els, ind + 1, consumed | {i, q - 1})
                                    out.append('  ' * ind + '}'); consumed = consumed | {i, q - 1}; i = els; continue
                                go(i + 1, q, ind + 1, consumed | {i}); out.append('  ' * ind + '}'); consumed = consumed | {i}; i = q; continue
                        out.append('  ' * ind + f'if ({term[1]}) goto L{term[2]:x};')
                i += 1
        go(0, len(flat), 1, frozenset())
        return out


def main():
    l = dis.Lst(sys.argv[1]); seg = int(sys.argv[2]); lo = int(sys.argv[3], 16); hi = int(sys.argv[4], 16) if len(sys.argv) > 4 else lo + 1
    D = Dec(l, seg); st = l.starts(seg) + [l.ne.segs[seg - 1]['size']]
    for a, b in zip(st, st[1:]):
        if lo <= a < hi:
            D.fstart = a; D.calls = []; D.n = 0
            nm = l.names.get((seg, a), '')
            f0 = [t for x, n, t, r in l.listing(seg) if a <= x < a + 8 and t.startswith('enter')]
            print(f'\n//=== {seg}:{a:04x} f{a:04x} {nm} {f0[0] if f0 else ""}')
            print('\n'.join(D.func(a, b)))


if __name__ == '__main__': main()
