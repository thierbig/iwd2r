"""Several calls in a row on one side: build an object with its own
constructor and setters, then ask it questions.

The exe's std::set, std::map, std::vector and std::list (VC6) and ours
(current MSVC) share no layout, so a case cannot plant one image for both.
It can let each side build its own: Seq writes a small caller that makes the
calls one after another, runs everything for real, and records what each call
returned.  The containers are read back by content (`tree`, `chain`), never by
address.

    q = Seq(side, pe, addrs, ctx, {'ctor': 0x447B60, ...})
    obj = q.block(0x40)
    q.call('ctor', obj, 10, 1)
    q.call('IsGeneric', obj, ret=lambda v: v & 0xFF)
    q.see('types', lambda: q.tree(obj + q.at(8, 'CDamageReduction', 'm_damageTypes')))
    return q.done()

`addrs` holds `<name>_orig` / `<name>_ours` for every function called.
"""
import struct
from pathlib import Path

CODE_LO, CODE_SZ = 0x16000000, 0x10000
RES_LO = CODE_LO + 0x8000
EXE_NIL, EXE_NIL_REFS = 0x8D13F4, 0x8D13F8       # VC6: one nil node for every tree of a type, and its users
ESP = 30                                         # UC_X86_REG_ESP


def functions(groups=(), **table):
    """CASE['extra'] for {name: (exe address, our symbol)}, with these helper
    groups of lib_model."""
    import lib_model
    out = {f'{n}_orig': a for n, (a, _s) in table.items()}
    out.update({f'{n}_ours': ('map', s) for n, (_a, s) in table.items()})
    out.update(lib_model.extra('mem', 'mem_ours', *groups))
    out.update({'m_new1_ours': ('map', '??2@YAPAXI@Z'), 'm_delete1_ours': ('map', '??3@YAXPAX@Z'),
                'memmove_ours': ('import', 'memmove')})
    return out


class Seq:
    def __init__(self, side, pe, addrs, ctx, nils=(EXE_NIL,), refs=(EXE_NIL_REFS,)):
        import lib_model
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        self.side, self.addrs, self.ctx = side, addrs, ctx
        self.m = m = Machine(side, pe, CODE_LO, 'thiscall', blk_alloc(16), 16, [])
        m.uc.mem_map(CODE_LO, CODE_SZ)
        self.lib = lib_model.Lib(m, side, {k: v for k, v in addrs.items() if not k.startswith(('m_new', 'm_delete'))})
        self.code, self.results, self.named = bytearray(), 0, {}
        self.spare = CODE_LO + 0xC000
        if side == 'orig':
            for a in (0x7F9A11, 0x7F9AAD):      # std::_Lockit
                m.add_stub({'name': 'Lockit', 'kind': 'code', 'addr': a, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                            'action': lambda _m, a: (a[0], None)})
            nil = self.block(0x20)              # the first tree of the program made it; one for all types here
            m.uc.mem_write(nil, struct.pack('<5I', 0, 0, 0, 0, 1))
            for a, count in zip(nils, refs):
                self.poke(a, nil)
                self.poke(count, 1)
            self.nils = {self.u32(a) for a in nils}
        # the heap works, and what a container takes from it is not compared
        self.live = set()                       # allocated and not freed yet
        for key, act in (('m_new', self._new), ('m_delete', self._delete), ('m_new1', self._new),
                         ('m_delete1', self._delete), ('m_delete#ours', self._delete)):
            if f'{key}_{side}' in addrs:
                m.add_stub({'name': key, 'kind': 'code', 'addr': addrs[f'{key}_{side}'], 'conv': 'cdecl',
                            'nargs': 1, 'pop': 0, 'action': act})

        if side == 'ours':                      # a vector moves its elements
            m.add_stub({'name': 'memmove', 'kind': 'iat', 'addr': addrs['memmove_ours'], 'conv': 'cdecl', 'nargs': 3,
                        'pop': 0, 'action': self._memmove})

    def _new(self, _m, a):
        at = self.block(a[0])
        self.live.add(at)
        return at, None

    def _delete(self, _m, a):
        self.live.discard(a[0])
        return 0, None

    @staticmethod
    def _memmove(m, a):
        m.uc.mem_write(a[0], bytes(m.uc.mem_read(a[1], a[2])) if a[2] else b'')
        return a[0], None

    # -- memory -------------------------------------------------------------
    def block(self, size):
        """Zeroed memory whose writes are not compared."""
        return self.lib.big_block(size)

    def u32(self, a):
        return struct.unpack('<I', self.m.uc.mem_read(a, 4))[0]

    def i32(self, a):
        return struct.unpack('<i', self.m.uc.mem_read(a, 4))[0]

    def poke(self, a, *values):
        self.m.uc.mem_write(a, struct.pack('<%dI' % len(values), *(v & 0xFFFFFFFF for v in values)))

    def half(self, a, value):
        self.m.uc.mem_write(a, struct.pack('<H', value & 0xFFFF))

    def at(self, exe, cls, member):
        """The offset of a member: `exe` in the original, the PDB's in ours."""
        if self.side == 'orig':
            return exe
        import layout
        return layout.our_offsets(Path(self.ctx['pdb']), cls)[member][0]

    def size(self, exe, cls):
        if self.side == 'orig':
            return exe
        import layout
        table = layout.load_pdb_types(Path(self.ctx['pdb']))
        return table['types'][str(table['classes'][cls])]['sizeof']

    def stub(self, fn, conv, nargs, action):
        """A stand-in for `fn`: action(args) -> (result, what is compared or None)."""
        self.m.add_stub({'name': fn, 'kind': 'code', 'addr': self.addrs[f'{fn}_{self.side}'], 'conv': conv,
                         'nargs': nargs, 'pop': 4 * nargs if conv == 'thiscall' else 0,
                         'action': lambda _m, a: action(a)})

    def iat(self, name, slot, nargs, result):
        """An import only the original calls; not compared."""
        if self.side == 'orig':
            self.m.add_stub({'name': name, 'kind': 'iat', 'addr': slot, 'conv': 'stdcall', 'nargs': nargs,
                             'pop': 4 * nargs, 'action': lambda _m, a: (result(a), None)})

    def vtable(self, obj, slots):
        """Virtual functions that are stand-ins: {offset: (name, conv, nargs, action)}."""
        table = self.block(max(slots) + 4)
        self.poke(obj, table)
        for off, (name, conv, nargs, action) in slots.items():
            at, self.spare = self.spare, self.spare + 16
            self.m.uc.mem_write(at, b'\xC3')
            self.poke(table + off, at)
            self.m.add_stub({'name': name, 'kind': 'code', 'addr': at, 'conv': conv, 'nargs': nargs,
                             'pop': 0 if conv == 'cdecl' else 4 * nargs, 'action': lambda _m, a, act=action: act(a)})

    def name(self, at):
        """The name of an address given in `named`."""
        return self.named.get(at, hex(at))

    def object(self, cls, pad=0, leave=()):
        """An object of `cls` filled with 0xCD, compared member by member after
        the last call as {exe offset: byte}.  `leave` names (first, last) exe
        ranges that are looked at another way (pointers, containers)."""
        import world
        fwd, _back, size, _names = world.field_maps(cls, self.ctx['pdb'])
        obj = self.block(max(size, world.class_size(cls)) + pad)
        self.m.uc.mem_write(obj, b'\xCD' * max(size, world.class_size(cls)))
        joined, cls_virtual = dict(world.join(cls, self.ctx['pdb'])), world.is_virtual(cls)

        def look():
            out = {}
            for e, o in sorted(joined.items()):
                if e < 4 and cls_virtual or any(lo <= e < hi for lo, hi in leave):
                    continue
                v = self.m.uc.mem_read(obj + (e if self.side == 'orig' else o), 1)[0]
                if v != 0xCD:
                    out[f'{e:#x}'] = v
            return out
        self.see(cls, look)
        return obj

    def text(self, at):
        """The characters of the CString at `at`."""
        return self.lib.chars(self.u32(at)).decode('latin-1')

    # -- the calls ----------------------------------------------------------
    def call(self, fn, this, *args, ret=None, conv='thiscall'):
        """One call.  `ret` turns the raw result into what is compared."""
        c = self.code
        for a in reversed(args):
            c += b'\x68' + struct.pack('<I', a & 0xFFFFFFFF)
        if conv == 'thiscall':
            c += b'\xB9' + struct.pack('<I', this)
        c += b'\xB8' + struct.pack('<I', self.addrs[f'{fn}_{self.side}']) + b'\xFF\xD0'
        if conv == 'cdecl' and args:
            c += b'\x81\xC4' + struct.pack('<I', 4 * len(args))
        cell = RES_LO + 4 * self.results
        self.results += 1
        c += b'\xA3' + struct.pack('<I', cell)
        if ret:
            self.m.at_end.append(lambda: [fn, [ret(self.u32(cell))]])
        return cell

    def pointer(self, fn, cell):
        """`fn()` on the object an earlier call returned."""
        self.code += b'\x8B\x0D' + struct.pack('<I', cell) + b'\xB8' \
            + struct.pack('<I', self.addrs[f'{fn}_{self.side}']) + b'\xFF\xD0'

    def then(self, action):
        """Something this side does between two calls (plants a container)."""
        at, self.spare = self.spare, self.spare + 16
        self.m.uc.mem_write(at, b'\xC3')
        self.m.add_stub({'name': 'then', 'kind': 'code', 'addr': at, 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                         'action': lambda _m, _a: (action(), (0, None))[1]})
        self.code += b'\xB8' + struct.pack('<I', at) + b'\xFF\xD0'

    def see(self, name, read):
        """Something to compare after the last call."""
        self.m.at_end.append(lambda: [name, [read()]])

    def done(self):
        self.m.uc.mem_write(CODE_LO, bytes(self.code) + b'\xC3')
        return self.m

    # -- containers by content ----------------------------------------------
    def tree(self, at, read=None):
        """The values of a std::set/map object, in order."""
        read = read or self.i32
        if self.side == 'orig':                 # {allocator, compare}, head, multi, size; node {left, parent, right, value}
            head, size, val = self.u32(at + 4), self.u32(at + 0xC), 0xC
        else:                                   # head, size; node {left, parent, right, colour, isnil, value}
            head, size, val = self.u32(at), self.u32(at + 4), 0x10

        def nil(n):
            return n in self.nils if self.side == 'orig' else bool(self.m.uc.mem_read(n + 0xD, 1)[0])

        def walk(n):
            if nil(n):
                return []
            return walk(self.u32(n)) + [read(n + val)] + walk(self.u32(n + 8))
        out = walk(self.u32(head + 4))
        assert len(out) == size, f'{len(out)} nodes, size {size}'
        return out

    def plant_tree(self, at, values):
        """Put up to three values in the empty std::set/map of dwords at `at`."""
        values = sorted(values)
        orig = self.side == 'orig'
        nodes = [self._new(None, [0x14])[0] for _v in values]
        head = self.u32(at + 4 if orig else at)
        nil = min(self.nils) if orig else head
        root = len(values) // 2
        for i, (n, v) in enumerate(zip(nodes, values)):
            kids = [nodes[j] if i == root and 0 <= j < len(values) else nil for j in (root - 1, root + 1)]
            up = head if i == root else nodes[root]
            if orig:
                self.poke(n, kids[0], up, kids[1], v, int(i == root))
            else:
                self.poke(n, kids[0], up, kids[1], int(i == root), v)
        if values:
            self.poke(head, nodes[0], nodes[root], nodes[-1])
            self.poke(at + (0xC if orig else 4), len(values))

    def string(self, at):
        """The characters of the std::string at `at`."""
        if self.side == 'orig':                 # allocator, characters, length, room
            chars, n = self.u32(at + 4), self.u32(at + 8)
        else:                                   # characters or where they are, length, room
            n = self.u32(at + 0x10)
            chars = self.u32(at) if self.u32(at + 0x14) > 15 else at
        return bytes(self.m.uc.mem_read(chars, n)).decode('latin-1') if n else ''

    def vector(self, at, first, count, stride):
        """Make the std::vector at `at` hold `count` elements built at `first`."""
        end = first + count * stride
        self.poke(at, *((0, first, end, end) if self.side == 'orig' else (first, end, end)))

