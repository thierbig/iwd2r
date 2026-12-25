"""Shared fixture for the OpenGL half of the video mode (exe 0x7BD140..0x7BEE98,
src/CVideo3d.cpp).

OpenGL is called through static pointer cells, so every GL call is a stub that
records its name and all its arguments; the whole ordered stream is compared.
Engine callees are stubbed the same way.  Pointers to fixture objects are
recorded by name (`chitin+0x7ea`), rectangles and texture lists by content.

Writes to the fixture objects are recorded by a tracker: at the end the run
adds, for every touched run of bytes, [object, offset, final bytes].  Offsets
come from the build PDB on our side.
"""
import struct
from pathlib import Path

T, S, C = 'thiscall', 'stdcall', 'cdecl'

# name: (exe cell, signature part of our decorated name, args)
GL = {
    'glBegin': (0x907524, 'P6GXI', 1),
    'glBindTexture': (0x907528, 'P6GXII', 2),
    'glBlendFunc': (0x907530, 'P6GXII', 2),
    'glColor4f': (0x9075A8, 'P6GXMMMM', 4),
    'glDeleteTextures': (0x907600, 'P6GXHPBI', 2),
    'glDisable': (0x907610, 'P6GXI', 1),
    'glEnable': (0x907634, 'P6GXI', 1),
    'glEnd': (0x90763C, 'P6GXXZ', 0),
    'glGetError': (0x9076AC, 'P6GIXZ', 0),
    'glPixelStorei': (0x907820, 'P6GXIH', 2),
    'glTexEnvf': (0x90799C, 'P6GXIIM', 3),
    'glTexImage2D': (0x9079C8, 'P6GXIHHHHHIIPBX', 9),
    'glTexParameterf': (0x9079CC, 'P6GXIIM', 3),
    'glVertex3f': (0x907A14, 'P6GXMMM', 3),
}

# name: (exe address, our symbol, convention, args); 'cell' is a pointer
# variable on both sides, 'iat' an import of the exe that is a cdecl function
# of our platform layer
FN = {
    'CheckResults3d': (0x7BEA80, '?CheckResults3d@CVidMode@@QAEHH@Z', T, 1),
    'DeleteDisposableTextures': (0x7BEDE0, '?DeleteDisposableTextures@CVidMode@@QAEXXZ', T, 0),
    'RenderPointer3d': (0x7BE300, '?RenderPointer3d@CVidInf@@QAEHI@Z', T, 1),
    'RenderPointerImage': (0x79FBA0, '?RenderPointerImage@CVidInf@@QAEXPAVCVidCell@@HHHHVCRect@@@Z', T, 9),
    'SetBitsPerPixels': (0x7958B0, '?SetBitsPerPixels@CVideo@@QAEXGE@Z', T, 2),
    'Font_SetColor': (0x7930F0, '?SetColor@CVidFont@@QAEXIIH@Z', T, 3),
    'Font_SetResRef': (0x793170, '?SetResRef@CVidFont@@QAEXABVCResRef@@HH@Z', T, 3),
    'Font_Register': (0x7A05A0, '?RegisterFont@CVidFont@@QAEHXZ', T, 0),
    'Font_Unload': (0x7A0880, '?Unload@CVidFont@@QAEXXZ', T, 0),
    'Font_TextOut3d': (0x7A1210, '?TextOut3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z', T, 6),
    'GetCurrentBitsPerPixels': (0x780CB0, '?GetCurrentBitsPerPixels@CUtil@@SAHXZ', C, 0),
    'UtilAssert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z', C, 4),
    'SwapBuffers': (('cell', 0xA0E170), '?SwapBuffers@CChitin3d@@2P6GHPAUHDC__@@@ZA', S, 1),
    'GetSystemMetrics': (('iat', 0x8474E4), '?GetSystemMetrics@@YAHH@Z', S, 1),
    'EnumDisplaySettingsA': (('iat', 0x847350), '?EnumDisplaySettingsA@@YAHPBDIPAUDEVMODEA@@@Z', S, 3),
    'ChangeDisplaySettingsA': (('iat', 0x847500), '?ChangeDisplaySettingsA@@YAHPAUDEVMODEA@@I@Z', S, 2),
    'MessageBoxA': (('iat', 0x8474E8), '?MessageBoxA@@YAHPAUHWND__@@PBD1I@Z', S, 4),
}

DATA = {
    'gchitin': (0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
    'scrw': (0x8BA31C, '?SCREENWIDTH@CVideo@@2GA'),
    'scrh': (0x8BA31E, '?SCREENHEIGHT@CVideo@@2GA'),
    'fps': (0x8BA318, '?FPS@CVideo@@2IA'),
    'teximage': (0x907B20, '?texImageData@CVideo3d@@2PAIA'),
}

# MFC list helpers: calls in the exe, RemoveHead inline in ours
LIST_EXTRA = {
    'addtail_orig': 0x7FBE4E, 'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    'removehead_orig': 0x7FBE77,
    'delete_ours': ('map', '??3@YAXPAXI@Z'),
}


def extra(*names, data=('gchitin',)):
    out = {}
    for n in names:
        if n in GL:
            cell, sig, _a = GL[n]
            out[n + '_orig'], out[n + '_ours'] = cell, ('map', f'?{n}@CVideo3d@@2{sig}{"A" if sig.endswith("Z") else "@ZA"}')
        else:
            exe, sym, _c, _a = FN[n]
            out[n + '_orig'] = exe[1] if isinstance(exe, tuple) else exe
            out[n + '_ours'] = ('map', sym)
    for n in data:
        out[n + '_orig'], out[n + '_ours'] = DATA[n][0], ('map', DATA[n][1])
    return out


def f32(v):
    return struct.unpack('<I', struct.pack('<f', v))[0]


class Fixture:
    """One side of one case.

    this     size of the object under test, or 0 for a static function; the
             object is fixture block 'obj' and is tracked like the others.
    args     [(name, bytes, 'ref' | 'val')].
    engine   False leaves CChitin::pActiveEngine NULL.
    """

    def __init__(self, side, pe, addrs, names, conv, args=(), this=0, engine=True):
        from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO          # the same block addresses on both sides
        self.side, self.addrs = side, addrs
        self.off = {}
        if side == 'ours':
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            for cls in ('CChitin', 'CVideo', 'CWarp', 'CVidMode', 'CVidInf'):
                self.off[cls] = {n: o for n, (o, _s) in layout.our_offsets(pdb, cls).items()}
        else:
            self.off = EXE_OFF
        self.blocks = []
        self.chitin = self.block('chitin', 0x1C60)
        self.engine = self.block('engine', 0x40)
        self.vm = self.block('vidmode', 0x100)
        self.obj = self.block('obj', max(this, 0x10))
        ab = []
        for name, data, mode in args:
            addr = blk_alloc(max(len(data), 4))
            ab.append((name, addr, max(len(data), 4), mode))
        # the machine's own `this` region is left at 4 bytes: the tracker
        # below covers the whole object with its member offsets
        m = self.m = Machine(side, pe, addrs[side], conv, self.obj, 4, ab)
        self.args = {n: a for n, a, _s, _m in ab}
        for name, data, _mode in args:
            m.set_arg(name, 0, data)
        self.put(addrs['gchitin_' + side], '<I', self.chitin)
        self.put(self.chitin + self.o('CChitin', 'pActiveEngine'), '<I', self.engine if engine else 0)
        self.put(self.engine + self.o('CWarp', 'pVidMode'), '<I', self.vm)
        self.tracked = []
        m.at_end.append(self._touched)
        for n in names:
            self.stub(n)

    # -- memory ------------------------------------------------------------
    def block(self, name, size):
        from machine import blk_alloc
        addr = blk_alloc(size)
        self.blocks.append((name, addr, size))
        return addr

    def o(self, cls, member):
        return self.off[cls][member]

    def ch(self, member):
        """Address of a CChitin member; `cVideo.x` reaches into the CVideo."""
        if member.startswith('cVideo.'):
            return self.chitin + self.o('CChitin', 'cVideo') + self.o('CVideo', member[7:])
        return self.chitin + self.o('CChitin', member)

    def put(self, addr, fmt, *vals):
        self.m.uc.mem_write(addr, struct.pack(fmt, *vals))

    def get(self, addr, fmt='<I'):
        v = struct.unpack(fmt, self.m.uc.mem_read(addr, struct.calcsize(fmt)))
        return v[0] if len(v) == 1 else list(v)

    def cell(self, name):
        return self.addrs[f'{name}_{self.side}']

    def store(self, addr, fmt, *vals):
        """A write made by a stubbed callee: seen by the tracker."""
        data = struct.pack(fmt, *vals)
        self.m.uc.mem_write(addr, data)
        self.m._rec_write_bytes(addr, data)

    def who(self, v):
        """A pointer by name, any other value in hex."""
        for name, addr, size in self.blocks:
            if addr <= v < addr + size:
                return name if v == addr else f'{name}+{v - addr:#x}'
        for name, addr in self.args.items():
            if v == addr:
                return 'arg:' + name
        if self.m.pe.section_of(v - 0x400000) and v > 0x400000:
            for n in DATA:
                if self.addrs.get(f'{n}_{self.side}') == v:
                    return 'data:' + n
        return hex(v)

    def _touched(self):
        """Every byte run the function (or a stub) wrote into a fixture block."""
        touched = set()
        for _r, off, size, _v in self.m.writes:
            if _r == 'this':
                off += self.obj
            elif _r != 'other':
                continue
            touched.update(range(off, off + size))
        out = []
        for name, addr, size in self.blocks:
            run = []
            for i in range(size + 1):
                if i < size and addr + i in touched:
                    run.append(i)
                elif run:
                    out.append([name, hex(run[0]),
                                bytes(self.m.uc.mem_read(addr + run[0], len(run))).hex()])
                    run = []
        return ['written', out]

    # -- stubs -------------------------------------------------------------
    def stub(self, name, ret=0, action=None, noreturn=False):
        """Stub a table entry; the default action records every argument.
        action(fixture, raw args) -> (return value, record)."""
        if name in GL:
            conv, nargs, kind = S, GL[name][2], 'iat'
        else:
            exe, _sym, conv, nargs = FN[name]
            kind = 'iat' if isinstance(exe, tuple) else 'code'
            if self.side == 'ours' and isinstance(exe, tuple) and exe[0] == 'iat':
                kind, conv = 'code', C
        if action is None:
            action = SPECIAL.get(name)
        self._add(name, kind, self.cell(name), conv, nargs, ret, action, noreturn)

    def slot(self, vtbl, off, name, nargs, ret=0, action=None):
        """A virtual callee: one slot of a fixture vtable."""
        self._add(name, 'iat', vtbl + off, T, nargs, ret, action, False)

    def _add(self, name, kind, addr, conv, nargs, ret, action, noreturn):
        def run(_m, raw):
            if action:
                return action(self, raw)
            return ret, [self.who(a) for a in raw]
        spec = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv, 'nargs': nargs,
                'pop': 0 if conv == C else 4 * nargs, 'action': run}
        if noreturn:
            # the line number, the file name and the text of the expression
            # are the compiler's
            spec.update(noreturn=True, arg_masks=[0, 0, 0, 0])
        self.m.add_stub(spec)

    def model_locks(self, **objects):
        """Critical sections behind a CSingleLock.  Both CSingleLock classes run
        for real and call the locked object's virtual Lock/Unlock (MFC slots
        0xC/0x14, 0x7E6CED/0x7E6D04; ours 4/8), which are recorded here.
        objects: {name: address of the CCriticalSection}."""
        names = {v: k for k, v in objects.items()}
        lock, unlock = (0xC, 0x14) if self.side == 'orig' else (4, 8)
        vt = self.block('cs_vtbl', 0x20)
        for addr in objects.values():
            self.put(addr, '<I', vt)
        self.slot(vt, lock, 'Lock', 1, action=lambda _f, a: (1, [names[a[0]], a[1]]))
        self.slot(vt, unlock, 'Unlock', 0, action=lambda _f, a: (1, [names[a[0]]]))

    def vtable(self, obj, size=0x140):
        """A fixture vtable for an object; `slot` fills the entries it needs."""
        vt = self.block('vtbl', size)
        self.put(obj, '<I', vt)
        return vt

    # -- the CPtrList of disposable textures --------------------------------
    def list_set(self, base, values):
        """MFC node layout (next, previous, data) behind the object's
        vptr, head, tail, count."""
        self.list_nodes = [self.block('node', 0xC) for _ in range(len(values) + 1)]
        nodes = self.list_nodes[:len(values)]
        for i, (n, v) in enumerate(zip(nodes, values)):
            self.put(n, '<III', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, v)
        self.put(base + 4, '<III', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes))

    def list_get(self, base):
        head, tail, count = self.get(base + 4, '<III')
        out, prev, n = [], 0, head
        while n:
            nxt, prv, v = self.get(n, '<III')
            assert prv == prev, 'broken back link'
            out.append(v)
            prev, n = n, nxt
        assert prev == tail, 'broken tail'
        return [count, out]


def _delete_textures(f, a):
    n = a[0]
    return 0, [n, [f.get(a[1] + 4 * i) for i in range(n)]]


def _text_out(f, a):
    return 1, [f.who(a[0]), f.who(a[1]), a[2], a[3], f.get(a[4], '<4i'), a[5], a[6]]


def _set_res_ref(f, a):
    return 0, [f.who(a[0]), bytes(f.m.uc.mem_read(a[1], 8)), a[2], a[3]]


def _set_bpp(f, a):
    return 0, [f.who(a[0]), a[1] & 0xFFFF, a[2] & 0xFF]


SPECIAL = {'glDeleteTextures': _delete_textures, 'Font_TextOut3d': _text_out,
           'Font_SetResRef': _set_res_ref, 'SetBitsPerPixels': _set_bpp}

# Members the cases plant or read, at their offsets in the original's objects
# (each one is a displacement in the listing of 0x7BD140..0x7BEE98).
EXE_OFF = {
    'CChitin': {'m_nScreenWidth': 0x100, 'm_nScreenHeight': 0x104, 'field_2EC': 0x2EC,
                'field_2F4': 0x2F4, 'pActiveEngine': 0x3C4, 'cVideo': 0x7EA,
                'm_bPointerUpdated': 0x1902, 'm_ptPointer': 0x1906, 'm_csPointerPosition': 0x194A},
    'CVideo': {'m_hDC': 0x12A, 'field_13E': 0x13E, 'm_pCurrentVidMode': 0x15E},
    'CWarp': {'pVidMode': 4},
    'CVidMode': {'m_nPointerNumber': 8, 'm_csRenderPointer': 0x28, 'm_disposableTexturesCritSect': 0x4A,
                 'm_lDisposableTextureIds': 0x6A, 'm_pPointerVidCell': 0x8A,
                 'm_nBrightnessCorrection': 0xA8, 'm_nGammaCorrection': 0xA9,
                 'm_bPointerEnabled': 0xD4, 'm_bPointerInside': 0xD8, 'm_rPointerStorage': 0xE4},
    'CVidInf': {'m_nVRamSurfaces': 0x67C},
}

GL_DRAW = ('glDisable', 'glEnable', 'glBlendFunc', 'glBegin', 'glColor4f', 'glVertex3f', 'glEnd',
           'CheckResults3d')


def draw_case(exe, name, sym, convention='cdecl', names=GL_DRAW, returns='void', data=('gchitin',), **more):
    """CASE table of one function of this family."""
    case = {
        'name': name, 'short': name, 'exe': exe, 'ours': ('map', sym), 'convention': convention,
        'this_class': None, 'this_size': 0, 'members': (), 'field_mapped': False,
        'extra': {**extra(*names, data=data), **more.pop('extra', {})},
        'returns': returns, 'vptr_norm': False, 'image': [],
    }
    case.update(more)
    return case


def vertices(rows):
    """VERTEX_DESC array: fX, fY, then the four colour floats."""
    return b''.join(struct.pack('<6f', *r) for r in rows)
