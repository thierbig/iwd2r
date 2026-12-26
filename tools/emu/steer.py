"""Where world.py's search goes next: what each untaken branch depends on.

world.search tries random values.  A big function hides most of its body
behind comparisons that no random draw meets (an item of type 0x27, a slot
equal to a third argument).  This module follows the original while it runs
and notes, for every register and memory cell, which draws of the made-up world
its value came from: a member, a stub's result, an argument.  At a conditional
branch it then knows the two numbers compared and the draws behind them, and it
proposes the values of those draws that turn the branch the other way.

    world.py 0xADDR --steer 2000

`Steer.entries` is {branch address: how it was met}, `Steer.proposals` the
next inputs, `Steer.report` the branches that never turned and why.
"""
import re
import struct

import capstone
from capstone import x86_const as cx

FULL = {}
for _full, _parts in (('eax', 'eax ax al ah'), ('ebx', 'ebx bx bl bh'), ('ecx', 'ecx cx cl ch'),
                      ('edx', 'edx dx dl dh'), ('esi', 'esi si'), ('edi', 'edi di'), ('ebp', 'ebp bp'),
                      ('esp', 'esp sp')):
    for _p in _parts.split():
        FULL[_p] = _full
POD = {'CPoint': 8, 'CSize': 8, 'POINT': 8, 'SIZE': 8, 'CRect': 16, 'RECT': 16}
NONE = frozenset()
COMPARES = {'s_strcmp', 's_compare', 's_comparenocase', 'c_stricmp', 'c_strncmp', 'c_strnicmp'}
SETS_FLAGS = set('cmp test add sub and or xor dec inc neg sar shr shl sbb adc'.split())
_INS = {}
SMALL = set('BYTE BOOLEAN CHAR char bool UCHAR SHORT WORD short USHORT'.split()) | \
    {'unsigned char', 'signed char', 'unsigned short'}
RESREF_COMPARES = {0x78AB40, 0x78ABB0}         # CResRef != and == characters


class Trace:
    """The taint of one run of the original."""

    def __init__(self, world, va, size, read, shared):
        import unicorn
        from unicorn import x86_const as ux
        self.w, self.va, self.end, self.code, self.sh = world, va, va + size, read, shared
        self.uc = world.m.uc
        self.ur = {n: getattr(ux, 'UC_X86_REG_' + n.upper()) for n in FULL}
        self.regs, self.mem, self.fpu, self.flags = {}, {}, NONE, None
        self.ret, self.prev, self.open = None, None, None
        self.types, self.cur, self.consts, self.branches, self.whole = {}, {}, {}, {}, {}
        self.origin = {}                       # register -> the address it was read from
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
        self.md.detail = True
        answer, fill = world.answer, world.fill

        def answered(name, ret, params, ecx, raw, virtual=False):
            before = dict(world.count)
            out = answer(name, ret, params, ecx, raw, virtual)
            short = name if virtual or '::' not in name else name.split('::')[-1]
            k = before.get(name, 0)
            if world.count.get(name, 0) > k:
                self.ret = self.know(f'{short}#{k}.ret', ret, out)
            elif world.last_pure:
                self.ret = self.know(world.last_pure, ret, out)
            return out

        def filled(key, t, at, how):
            out = fill(key, t, at, how)
            if t in POD:
                for j in range(0, POD[t], 4):
                    self.put(at + j, 4, self.know(f'{key}.{j}', 'int', self.dword(at + j)))
            elif t not in ('CString', 'CResRef') and not t.startswith('std::'):
                n = 4 if t.endswith('*') else world.scalar_size(t)
                self.put(at, n, self.know(key, t, self.dword(at)))
            return out
        world.answer, world.fill = answered, filled
        for spec in world.m.stubs.values():
            if spec['name'].split('#')[0] in COMPARES:
                spec['action'] = self.compared(spec['action'], spec['name'].split('#')[0])
        self.back_at = {}                      # return address -> what the name comparison asked
        for spec in world.m.stubs.values():
            if spec['name'].split('#')[0] == 's_ctor_lit':
                spec['action'] = self.from_chars(spec['action'])
        self.uc.hook_add(unicorn.UC_HOOK_CODE, self.step, begin=0x401000, end=0x84C000)

    def compared(self, act, name):
        """A library comparison of two texts: its result comes from the draws of both."""
        def action(m, a):
            lib = self.w.lib
            try:
                x = lib.get(a[0]) if name in ('s_compare', 's_comparenocase') else lib.chars(a[0])
                y = lib.chars(a[1])
            except Exception:
                return act(m, a)
            out = act(m, a)
            keys = set()
            for t, other in ((x, y), (y, x)):
                for key in self.w.texts.get(t, ())[-8:]:
                    self.know(key, 'CString', t)
                    self.consts.setdefault(key, set()).add(other)
                    keys.add(key)
            self.ret = frozenset(keys)
            return out
        return action

    def from_chars(self, act):
        """A CString made of a character array: the array is what the search may change."""
        def action(m, a):
            hit = self.w.label_at(a[1]) if len(a) > 1 else None
            if hit and hit[0].endswith('.0x0'):
                self.w.texts.setdefault(self.w.lib.chars(a[1]), []).append(hit[0][:-4])
                self.types[hit[0][:-4]] = 'chars'
            return act(m, a)
        return action

    def names(self, at, other):
        """The draws behind a CResRef at an address that is compared with `other`."""
        out = self.load(at, 8)
        try:
            text = self.w.lib.chars(other)
            mine = bytes(self.uc.mem_read(at, 8)).split(b'\0')[0]
        except Exception:
            return out
        for key in out:
            if self.types.get(key) == 'CResRef':
                self.consts.setdefault(key, set()).add(text)
        for key in self.w.texts.get(text, ())[-8:]:
            self.know(key, 'CString', text)
            self.consts.setdefault(key, set()).add(mine)
            out |= {key}
        return out

    def know(self, key, typ, value):
        self.types.setdefault(key, typ)
        self.cur.setdefault(key, value)
        return frozenset((key,))

    def named(self, v):
        """'&label:type' of the object a number is the address of, as `set` takes it."""
        hit = self.w.object_at(v)
        return f'&{hit[0]}:{hit[1]}' if hit else None

    def dword(self, at):
        try:
            return struct.unpack('<I', self.uc.mem_read(at, 4))[0]
        except Exception:
            return 0

    def put(self, at, n, taint):
        for i in range(n):
            self.mem[at + i] = taint

    def load(self, at, n):
        out = self.mem.get(at)
        if out is not None:
            return out
        hit = self.w.label_at(at)
        if hit is None:
            esp = self.w.m.entry_esp
            if esp < at < esp + 0x80:
                k = (at - esp - 4) // 4
                name = self.w.arg_names.get(k)
                if name:
                    return self.know(name[0], name[1], self.dword(at & ~3))
            return NONE
        try:
            v = int.from_bytes(self.uc.mem_read(at, n), 'little')
        except Exception:
            v = 0
        key, typ, sub = hit
        if n < 4 and typ not in SMALL and typ not in ('CString', 'CResRef', 'count') and sub + n <= 4:
            self.whole[key] = self.dword(at - sub)      # a part of a dword the world draws at once: key@byte:bytes
            key = f'{key}@{sub}:{n}'
        return self.know(key, typ, v)

    def operand(self, ins, op):
        """(value, taint, size)"""
        if op.type == cx.X86_OP_IMM:
            return op.imm & 0xFFFFFFFF, NONE, op.size
        if op.type == cx.X86_OP_REG:
            name = ins.reg_name(op.reg)
            if name not in FULL:
                return 0, self.fpu, op.size
            return self.uc.reg_read(self.ur[name]), self.regs.get(FULL[name], NONE), op.size
        at, via = self.address(ins, op)
        try:
            v = int.from_bytes(self.uc.mem_read(at, op.size), 'little')
        except Exception:
            v = 0
        t = self.load(at, op.size)
        return v, (t | via if 0x401000 <= at < 0x900000 else t), op.size

    def address(self, ins, op):
        at, via = op.mem.disp, NONE
        for r, k in ((op.mem.base, 1), (op.mem.index, op.mem.scale)):
            if r:
                name = ins.reg_name(r)
                at += self.uc.reg_read(self.ur[name]) * k
                via |= self.regs.get(FULL[name], NONE)
        return at & 0xFFFFFFFF, via

    def named_by(self, ins, op, taint):
        """A name compared by its two dwords: the static name it is compared with."""
        keys = [k for k in taint if self.types.get(k) == 'CResRef']
        if not keys:
            return
        at = self.address(ins, op)[0] if op.type == cx.X86_OP_MEM else \
            self.origin.get(FULL.get(ins.reg_name(op.reg))) if op.type == cx.X86_OP_REG else None
        for off in (0, -4) if at else ():      # its first or its second half
            try:
                text = bytes(self.uc.mem_read(at + off, 8)).split(b'\0')[0]
            except Exception:
                continue
            if text and all(48 <= c < 123 for c in text):
                for k in keys:
                    self.consts.setdefault(k, set()).add(text)

    def assign(self, ins, op, taint):
        if op.type == cx.X86_OP_REG:
            name = ins.reg_name(op.reg)
            if name in FULL and FULL[name] != 'esp':
                self.regs[FULL[name]] = taint
        elif op.type == cx.X86_OP_MEM:
            self.put(self.address(ins, op)[0], op.size, taint)

    def step(self, uc, addr, _size, _ud):
        if self.open is not None:              # where the last branch of the body went
            self.branches.setdefault(self.open[0], []).append((addr, *self.open[1:]))
            self.open = None
        if addr in self.w.m.stubs:
            self.prev = 'stub'
            return
        if self.prev == 'call' or self.prev == 'stub':
            if self.ret is not None:
                self.regs['eax'] = self.ret
            elif self.prev == 'stub' or addr == self.back:
                self.regs['eax'] = NONE
            self.ret = None
        if addr in RESREF_COMPARES:            # this = the name, one argument: characters
            esp = uc.reg_read(self.ur['esp'])
            self.back_at[self.dword(esp)] = self.names(uc.reg_read(self.ur['ecx']), self.dword(esp + 4))
        elif addr in self.back_at:
            self.regs['eax'] = self.back_at.pop(addr)
        ins = _INS.get(addr)
        if ins is None:
            ins = next(self.md.disasm(self.code(addr, 16), addr), None)
            if ins is None:
                return
            _INS[addr] = ins = (ins, ins.mnemonic, ins.operands, addr + ins.size)
        ins, mn, ops, after = ins
        self.prev = None
        if mn == 'call':
            self.prev, self.back = 'call', after
            return
        if mn == 'jmp':
            if ops[0].type != cx.X86_OP_IMM and self.va <= addr < self.end:
                r = ops[0].mem.index if ops[0].type == cx.X86_OP_MEM else 0
                if r:
                    name = ins.reg_name(r)
                    self.open = (addr, ('jump', self.uc.reg_read(self.ur[name]), 0,
                                        self.regs.get(FULL[name], NONE), NONE, 4), 'jmp')
            return
        if mn[0] == 'j':
            if self.va <= addr < self.end:
                self.open = (addr, self.flags, mn)
            return
        if mn[0] == 'f':
            if mn == 'fnstsw':
                self.regs['eax'] = self.fpu
            elif ops and ops[0].type == cx.X86_OP_MEM:
                if mn.startswith('fst') or mn.startswith('fist'):
                    self.put(self.address(ins, ops[0])[0], ops[0].size, self.fpu)
                else:
                    t = self.operand(ins, ops[0])[1]
                    self.fpu = t if mn.startswith(('fld', 'fild')) else self.fpu | t
            return
        if mn.startswith('rep') or mn[:4] in ('movs', 'stos', 'cmps', 'scas') and mn not in ('movsx',):
            self.string(ins, mn)
            return
        if mn == 'push':
            v, t, _n = self.operand(ins, ops[0])
            self.put(uc.reg_read(self.ur['esp']) - 4, 4, t)
            return
        if mn == 'pop':
            self.assign(ins, ops[0], self.mem.get(uc.reg_read(self.ur['esp']), NONE))
            return
        if mn.startswith('set'):
            f = self.flags
            self.assign(ins, ops[0], f[3] | f[4] if f else NONE)
            return
        if mn == 'cdq':
            self.regs['edx'] = self.regs.get('eax', NONE)
            return
        if mn in ('mul', 'div', 'idiv') or mn == 'imul' and len(ops) == 1:
            t = self.operand(ins, ops[0])[1] | self.regs.get('eax', NONE)
            self.regs['eax'] = self.regs['edx'] = t
            return
        if not ops:
            return
        if mn == 'lea':
            self.assign(ins, ops[0], self.address(ins, ops[1])[1])
            return
        got = [self.operand(ins, o) for o in ops]
        if mn in ('cmp', 'test'):
            a, b = got[0], got[1]
            mask = (1 << 8 * a[2]) - 1
            self.flags = (mn, a[0] & mask, b[0] & mask, a[1], b[1], a[2])
            for i, t in ((1, a[1]), (0, b[1])):
                self.named_by(ins, ops[i], t)
            if a[2] == 4 and mn == 'cmp' and (a[0] or b[0]):
                for t, v in ((a[1], b[0]), (b[1], a[0])):
                    name = self.named(v)
                    for key in t if name else ():
                        self.consts.setdefault(key, set()).add(name)
            for t, v in ((a[1], b[0]), (b[1], a[0])):
                for key in t:
                    self.consts.setdefault(key, set()).add(v & mask)
            return
        if mn.startswith('mov'):
            if ops[0].type == cx.X86_OP_REG and ops[1].type == cx.X86_OP_MEM:
                self.origin[FULL.get(ins.reg_name(ops[0].reg))] = self.address(ins, ops[1])[0]
            self.assign(ins, ops[0], got[1][1])
            return
        if mn == 'xchg':
            self.assign(ins, ops[0], got[1][1])
            self.assign(ins, ops[1], got[0][1])
            return
        if mn in ('xor', 'sub') and len(ops) == 2 and ops[0].type == ops[1].type == cx.X86_OP_REG \
                and ops[0].reg == ops[1].reg:
            self.assign(ins, ops[0], NONE)
            return
        t = NONE
        for g in got:
            t |= g[1]
        if mn == 'sbb' and self.flags:
            t |= self.flags[3] | self.flags[4]
        self.assign(ins, ops[0], t)
        if mn in SETS_FLAGS:
            a, b = got[0][0], got[1][0] if len(got) > 1 else 1
            mask = (1 << 8 * got[0][2]) - 1
            if mn == 'sub':
                self.flags = ('cmp', a & mask, b & mask, got[0][1], got[1][1], got[0][2])
            else:
                r = {'add': a + b, 'inc': a + 1, 'dec': a - 1, 'and': a & b, 'or': a | b, 'xor': a ^ b,
                     'neg': -a, 'shr': (a & mask) >> (b & 31), 'shl': a << (b & 31), 'sar': (a & mask) >> (b & 31)}.get(mn, a)
                self.flags = ('and' if mn == 'and' else 'res', (a if mn == 'and' else r) & mask, (b if mn == 'and' else 0) & mask,
                              t, NONE, got[0][2])

    def string(self, ins, mn):
        uc, ur = self.uc, self.ur
        n = uc.reg_read(ur['ecx']) if mn.startswith('rep') else 1
        unit = 4 if mn.endswith('d') else 2 if mn.endswith('w') else 1
        src, dst = uc.reg_read(ur['esi']), uc.reg_read(ur['edi'])
        n = min(n, 0x400)
        if 'movs' in mn:
            for i in range(0, n * unit, unit):
                self.put(dst + i, unit, self.load(src + i, unit))
        elif 'stos' in mn:
            for i in range(0, n * unit, unit):
                self.put(dst + i, unit, self.regs.get('eax', NONE))
        elif 'cmps' in mn:
            ta = self.load(src, unit)
            tb = self.load(dst, unit)
            va, vb = self.dword(src), self.dword(dst)
            for t, other in ((ta, dst), (tb, src)):
                for key in t:
                    if self.types.get(key) == 'CResRef':
                        try:
                            self.consts.setdefault(key, set()).add(bytes(uc.mem_read(other, 8)).split(b'\0')[0])
                        except Exception:
                            pass
            self.flags = ('cmp', va, vb, ta, tb, 4)


def put(sets, key, v, typ, whole):
    if '@' in key:                             # some bytes of a dword: the others stay
        key, _, part = key.partition('@')
        sub, n = (int(x) for x in part.split(':'))
        old = sets[key] if isinstance(sets.get(key), int) else whole.get(key, 0)
        mask = ((1 << 8 * n) - 1) << 8 * sub
        v = old & 0xFFFFFFFF & ~mask | v << 8 * sub & mask
    if typ == 'chars':                         # an array of characters is drawn by the dword
        v = (v + b'\0').ljust((len(v) + 4) & ~3, b'\0')
        for i in range(0, len(v), 4):
            sets[f'{key}.{i:#x}'] = struct.unpack_from('<I', v, i)[0]
    else:
        sets[key] = v


def kind_of(text):
    """What a printed difference is about: the first calls that differ, without their numbers."""
    lines = [re.sub(r'0x[0-9a-f]+|=[0-9a-f]+\b|#\d+', '', x.strip()) for x in text.split('\n')]
    hits = [re.sub(r'^\[\d+\] ', '', x)[:90] for x in lines if re.match(r'(\[\d+\] )?(orig|ours|ERROR)\b', x)]
    return ' / '.join(hits[:2]) or text[:80]


class Steer:
    def __init__(self, ranges, blocks, succ, fixed, dom, dic, rng, null_ok):
        self.ranges = [(re.compile(rx), values) for rx, values in ranges.items()]
        self.blocks, self.succ, self.fixed, self.dom = blocks, succ, fixed, dom
        self.dic, self.rng, self.null_ok = dic, rng, null_ok
        self.entries, self.tries, self.done, self.queue = {}, {}, set(), {}

    def learn(self, inp, trace):
        """Keep, for each branch met, a few inputs that met it and how."""
        for at, hits in trace.branches.items():
            row = self.entries.setdefault(at, [])
            went = {h[0] for h in hits}
            self.done.update(went & self.blocks)
            if len(row) < 24 or self.rng.random() < 0.1:
                few = hits if len(hits) <= 6 else hits[:3] + self.rng.sample(hits[3:], 3)
                row.append((inp, few, trace.types, trace.cur, trace.consts, trace.whole))
                if len(row) > 24:
                    del row[self.rng.randrange(24)]

    def frontier(self, seen):
        return [at for at, row in self.entries.items() if any(s not in seen for s in self.succ.get(at, ()))]

    def allowed(self, key, typ, v):
        key, _, part = key.partition('@')
        if part:
            return key not in self.fixed and key not in self.dom and isinstance(v, int) \
                and not any(rx.search(key) for rx, _v in self.ranges)
        if key in self.fixed or key.endswith('.m_id') or key.endswith('.count') and not isinstance(v, int):
            return False
        if isinstance(v, str):
            return typ.endswith(('*', '&')) and v[1:].split(':')[0] != key and '&' + key + '.' not in v
        if key.endswith('.count') and v > 6 or key.endswith('.field_142') and not 0 < v < 13:
            return False
        if any(rx.search(key) and v not in values for rx, values in self.ranges):
            return False
        if key in self.dom and v not in self.dom[key]:
            return False
        if typ.endswith(('*', '&')) and v in (0, None):
            return self.null_ok(key)
        return True

    def values(self, key, typ, hit, cur, consts):
        """Values of one draw that may turn the branch, the likely ones first."""
        f = hit[1]
        if typ in ('CString', 'CResRef', 'chars'):
            return [v for v in consts.get(key, ()) if isinstance(v, bytes)] + [b'', b'NONE']
        if typ.endswith(('*', '&')):
            return [None, 0] + [v for v in consts.get(key, ()) if isinstance(v, str)]
        now = cur.get(key, 0)
        now = now if isinstance(now, int) else 0
        out = []
        if f:
            kind, a, b, ta, tb, size = f
            half, full = 1 << 8 * size - 1, 1 << 8 * size
            d = b - a if key in ta else a - b
            d = (d + half) % full - half
            if kind == 'jump':
                out += [now - a + k for k in self.rng.sample(range(64), 12)]
            elif kind in ('test', 'and'):
                other = b if key in ta else a
                low = other & -other
                out += [now | other, now & ~other, now ^ low, now | low, 1, 0] + \
                    ([now | other << 8, now & ~(other << 8), now | other << 16] if size == 1 else [])
            else:
                out += [now + d, now + d + 1, now + d - 1]
            out += [0, 1] if kind == 'res' else []
        more = [v for v in consts.get(key, ()) if isinstance(v, int)]
        self.rng.shuffle(more)
        out += more[:6]
        out += [self.rng.choice(self.dic), self.rng.randrange(16), now ^ (1 << self.rng.randrange(16))]
        return out

    def propose(self, seen):
        """One input aimed at the least tried of the untaken branches."""
        front = self.frontier(seen)
        if not front:
            return None
        rng = self.rng
        least = sorted(front, key=lambda x: (self.tries.get(x, 0), rng.random()))
        at = least[min(int(rng.expovariate(0.7)), len(least) - 1)]
        known = any(h[1] and h[1][3] | h[1][4] for h in self.entries[at][-1][1])
        self.tries[at] = self.tries.get(at, 0) + (1 if known else 4)     # a test of a new object: hardly ever turns
        queue = self.queue.setdefault(at, [])
        if not queue:
            inp, hits, types, cur, consts, whole = rng.choice(self.entries[at])
            want = [h for h in hits if h[1] and h[1][3] | h[1][4]]
            hit = rng.choice(want or hits)
            keys = sorted(hit[1][3] | hit[1][4]) if hit[1] else []
            if len(keys) > 6:
                keys = rng.sample(keys, 6)
            lots = []
            for key in keys:
                for v in self.values(key, types.get(key, 'int'), hit, cur, consts):
                    if isinstance(v, int):
                        v &= 0xFFFFFFFF
                    if self.allowed(key, types.get(key, 'int'), v) and (key, v) not in lots:
                        lots.append((key, v))
            for key, v in lots:
                s = dict(inp['set'])
                put(s, key, v, types.get(key), whole)
                queue.append({'seed': inp['seed'], 'set': s})
                if self.tries[at] > 30:        # one value does not do it: change others of the path with it
                    if rng.random() < 0.3:
                        mate = rng.choice(self.entries[rng.choice(list(self.entries))])[0]
                        s.update({k: x for k, x in mate['set'].items() if k not in s and k not in self.fixed})
                    path = [k for k in consts if k not in self.fixed and k != key]
                    for k in rng.sample(path, min(len(path), rng.choice((1, 1, 2, 3)))):
                        v = rng.choice(self.values(k, types.get(k, 'int'), (0, None), cur, consts))
                        if self.allowed(k, types.get(k, 'int'), v):
                            put(s, k, v & 0xFFFFFFFF if isinstance(v, int) else v, types.get(k), whole)
            if not lots:                       # nothing known behind it: any draw the run read
                pool = [k for k in types if k not in self.fixed and '.m_id' not in k]
                for _ in range(6):
                    if pool:
                        key = rng.choice(pool)
                        v = rng.choice(self.values(key, types[key], (0, None), cur, consts))
                        if self.allowed(key, types[key], v):
                            s = dict(inp['set'])
                            put(s, key, v & 0xFFFFFFFF if isinstance(v, int) else v, types.get(key), whole)
                            queue.append({'seed': inp['seed'], 'set': s})
                queue.append({'seed': rng.randrange(1000), 'set': dict(inp['set'])})
            queue.reverse()
        return queue.pop() if queue else None

    def report(self, seen, limit=40):
        for at in sorted(self.frontier(seen))[:limit]:
            inp, hits, types, cur, consts, _whole = self.entries[at][-1]
            want = [h for h in hits if h[1] and h[1][3] | h[1][4]] or hits
            f = want[0][1]
            miss = [s for s in self.succ[at] if s not in seen]
            what = f'{f[0]} {f[1]:#x} {f[2]:#x} by {" ".join(sorted(f[3] | f[4]))[:150]}' if f else 'no compare'
            print(f'    {at:x} {want[0][2]} never {" ".join("%x" % m for m in miss[:3])} '
                  f'({self.tries.get(at, 0)} tries): {what}')
