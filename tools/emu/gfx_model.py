"""A small drawing world for the video cases: g_pChitin with its CVideo, one
CVidInf as the current mode, DirectDraw surfaces with real pixels behind them,
and a recording OpenGL.

A drawing function stepped over with canned stubs proves only that it calls
something.  Here the callees below it run for real on both sides (the video
mode carries each image's own CVidInf vtable) and what is compared is the
result: the pixels left in the surfaces, and the calls that leave the program
(DirectDraw and OpenGL), recorded by CONTENT -- rectangles, colours, texel
bytes -- never by address.

Use:

    STUBS = {'draw3d': (0x7BC500, '?DrawRect3d@...', 'thiscall', 3)}
    CASE = gfx_model.case(0x7980E0, '?DrawRect@...', 'CVidMode::DrawRect',
                          returns='u32', stubs=STUBS)
    def build(side, inp, pe, addrs, ctx):
        g = gfx_model.Gfx(side, pe, addrs, ctx, bpp=16)
        g.start([arg, ...])           # makes g.m
        return g.m

DirectDraw is COM in the exe (stdcall, `this` on the stack, the full slot
list) and a plain C++ class in ours (platform/ddraw_shim.h: thiscall, fewer
slots), so each side gets its own vtable over the same Python models.
"""
import struct
from pathlib import Path

HEAP = 0x11000000
CHITIN, ENGINE, MODE = HEAP + 0x30000, HEAP + 0x35000, HEAP + 0x35100
SURF_TABLE, SURF_OBJ, SURF_VT, TRAP_VT = (HEAP + 0x35600, HEAP + 0x35700,
                                          HEAP + 0x35800, HEAP + 0x35900)
SCRATCH = HEAP + 0x35F00                # a case maps writes it does not compare here
OBJECTS = HEAP + 0x36000                # bump area for the case's own objects
PIXELS, PIXEL_STEP = HEAP + 0x80000, 0x10000
SURFACELOST, SURFACEBUSY = 0x887601C2, 0x887601AE

# Members the exe classes inherit from the CResHelper template, which has no
# offset comments (pRes as each class's Render reads it), and CVidPalette's.
EXE_BASE = {'CVidPalette': {'m_nAUCounter': 0, 'm_nAUCounterBase': 4, 'm_pPalette': 8, 'm_nEntries': 0xC, 'm_nType': 0x14, 'm_bPaletteOwner': 0x16},
            'CVidCell': {'pRes': 0xA8}, 'CVidFont': {'pRes': 0xA8}, 'CVidBitmap': {'pRes': 0xA4}}

# name: (exe pointer cell, our static member, argument kinds)
GL = {
    'glBegin': (0x907524, '?glBegin@CVideo3d@@2P6GXI@ZA', 'i'),
    'glBindTexture': (0x907528, '?glBindTexture@CVideo3d@@2P6GXII@ZA', 'ii'),
    'glBlendFunc': (0x907530, '?glBlendFunc@CVideo3d@@2P6GXII@ZA', 'ii'),
    'glClear': (0x90753C, '?glClear@CVideo3d@@2P6GXI@ZA', 'i'),
    'glClearColor': (0x907544, '?glClearColor@CVideo3d@@2P6GXMMMM@ZA', 'ffff'),
    'glClearDepth': (0x907548, '?glClearDepth@CVideo3d@@2P6GXN@ZA', 'd'),
    'glColor4f': (0x9075A8, '?glColor4f@CVideo3d@@2P6GXMMMM@ZA', 'ffff'),
    'glCullFace': (0x9075F8, '?glCullFace@CVideo3d@@2P6GXI@ZA', 'i'),
    'glDeleteTextures': (0x907600, '?glDeleteTextures@CVideo3d@@2P6GXHPBI@ZA', 'ip'),
    'glDisable': (0x907610, '?glDisable@CVideo3d@@2P6GXI@ZA', 'i'),
    'glEnable': (0x907634, '?glEnable@CVideo3d@@2P6GXI@ZA', 'i'),
    'glEnd': (0x90763C, '?glEnd@CVideo3d@@2P6GXXZA', ''),
    'glFrontFace': (0x907690, '?glFrontFace@CVideo3d@@2P6GXI@ZA', 'i'),
    'glGenTextures': (0x90769C, '?glGenTextures@CVideo3d@@2P6GXHPAI@ZA', 'ip'),
    'glGetError': (0x9076AC, '?glGetError@CVideo3d@@2P6GIXZA', ''),
    'glLineWidth': (0x907780, '?glLineWidth@CVideo3d@@2P6GXM@ZA', 'f'),
    'glLoadIdentity': (0x907788, '?glLoadIdentity@CVideo3d@@2P6GXXZA', ''),
    'glMatrixMode': (0x9077CC, '?glMatrixMode@CVideo3d@@2P6GXI@ZA', 'i'),
    'glOrtho': (0x907808, '?glOrtho@CVideo3d@@2P6GXNNNNNN@ZA', 'dddddd'),
    'glPixelStorei': (0x907820, '?glPixelStorei@CVideo3d@@2P6GXIH@ZA', 'ii'),
    'glPointSize': (0x907830, '?glPointSize@CVideo3d@@2P6GXM@ZA', 'f'),
    'glPolygonStipple': (0x90783C, '?glPolygonStipple@CVideo3d@@2P6GXPBE@ZA', 'p'),
    'glPushMatrix': (0x90785C, '?glPushMatrix@CVideo3d@@2P6GXXZA', ''),
    'glScissor': (0x907900, '?glScissor@CVideo3d@@2P6GXHHHH@ZA', 'iiii'),
    'glShadeModel': (0x907908, '?glShadeModel@CVideo3d@@2P6GXI@ZA', 'i'),
    'glTexCoord2f': (0x907940, '?glTexCoord2f@CVideo3d@@2P6GXMM@ZA', 'ff'),
    'glTexEnvf': (0x90799C, '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA', 'iif'),
    'glTexImage2D': (0x9079C8, '?glTexImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA', 'iiiiiiiip'),
    'glTexParameterf': (0x9079CC, '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA', 'iif'),
    'glTexSubImage2D': (0x9079E0, '?glTexSubImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA', 'iiiiiiiip'),
    'glVertex3f': (0x907A14, '?glVertex3f@CVideo3d@@2P6GXMMM@ZA', 'fff'),
    'glViewport': (0x907A50, '?glViewport@CVideo3d@@2P6GXHHHH@ZA', 'iiii'),
}
GL_TEXELS = {'glTexImage2D': (3, 4, 6), 'glTexSubImage2D': (4, 5, 6)}

# name: (exe slot, our slot, arguments without `this`)
SURFACE = {
    'AddRef': (0x04, 0x00, 0), 'Release': (0x08, 0x04, 0),
    'Lock': (0x64, 0x08, 4), 'Unlock': (0x80, 0x0C, 1),
    'Blt': (0x14, 0x10, 5), 'BltFast': (0x1C, 0x14, 5),
    'Flip': (0x2C, 0x18, 2), 'SetColorKey': (0x74, 0x20, 2),
    'GetColorKey': (0x40, 0x24, 2), 'Restore': (0x6C, 0x40, 0), 'IsLost': (0x60, 0x44, 0),
}

# USER32 helpers the exe imports and ours has in platform/.
USER32 = {'InflateRect': (0x8474BC, 3), 'IsRectEmpty': (0x8474C0, 1),
          'SetRectEmpty': (0x8474C4, 1), 'OffsetRect': (0x8474C8, 3),
          'SetRect': (0x8474CC, 5), 'IntersectRect': (0x8474D0, 3),
          'CopyRect': (0x8474D8, 2), 'EqualRect': (0x8474F4, 2),
          'PtInRect': (0x8474F8, 3), 'UnionRect': (0x847508, 3)}
# The ones our build imports as well, and its C runtime.
OURS_USER32 = ('PtInRect', 'IntersectRect', 'SetRectEmpty')
OURS_CRT = {'memset': ('vcruntime140.dll!memset', 3), 'memcpy': ('vcruntime140.dll!memcpy', 3),
            'memmove': ('vcruntime140.dll!memmove', 3),
            'malloc': ('api-ms-win-crt-heap-l1-1-0.dll!malloc', 1),
            'free': ('api-ms-win-crt-heap-l1-1-0.dll!free', 1)}
EXE_CRT = {'malloc': (0x7FC95B, 1), 'free': (0x7FC984, 1)}      # operator new/delete
CRITSECT = {'Leave': 0x8472C8, 'Enter': 0x8472CC, 'Delete': 0x8472D0, 'Init': 0x8472D4}

TEXELS = (0x907B20, '?texImageData@CVideo3d@@2PAIA')     # 512 * 512 dwords
VT_CELL = (0x85DD44, '??_7CVidCell@@6B@')

BASE = {
    'dxblt': (0x7B67E0, '?DxBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
    'dxfast': (0x7B6810, '?DxBltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
    'gch': (0x8CF6D8, '?g_pChitin@@3PAVCChitin@@A'),
    'vt_inf': (0x85DF88, '??_7CVidInf@@6B@'),
    'assert': (0x780C00, '?UtilAssert@CUtil@@SAXHPBD00@Z'),
}


# CSingleLock, stepped over: ours locks in places where the exe does not.
LOCK_STUBS = {
    'Lock': (0x7E6CE2, '?Lock@CSingleLock@@QAEHI@Z', 'thiscall', 1),
    'Unlock': (0x7E6CF7, '?Unlock@CSingleLock@@QAEHXZ', 'thiscall', 0),
    'LockCtor': (0x7E6CBB, None, 'thiscall', 2),
    'LockDtor': (None, '??1CSingleLock@@QAE@XZ', 'thiscall', 0),
}


def case(exe, sym, name, returns, stubs=None, data=None, gl=False, convention='thiscall',
         image=()):
    """The CASE table.  stubs: key -> (exe, our symbol, convention, nargs);
    data: key -> (exe address, our symbol) for globals a case plants."""
    extra = {}
    table = dict(BASE, **(data or {}))
    table.update({'st_' + k: (v[0][1] if isinstance(v[0], tuple) else v[0], v[1])
                  for k, v in (stubs or {}).items()})
    if gl:
        table.update({'gl_' + k: v[:2] for k, v in GL.items()})
    for n in OURS_USER32:
        extra['imp_%s_ours' % n] = ('import', 'user32.dll!' + n)
    for n, (imp, _k) in OURS_CRT.items():
        extra['imp_%s_ours' % n] = ('import', imp)
    for k, (o, u) in table.items():
        if o is not None:
            extra[k + '_orig'] = o
        if u is not None:
            extra[k + '_ours'] = u if isinstance(u, tuple) else ('map', u)
    return {'name': name, 'short': name, 'exe': exe, 'ours': ('map', sym),
            'convention': convention, 'this_class': None, 'this_size': 0,
            'members': (), 'field_mapped': False, 'extra': extra,
            'returns': returns, 'vptr_norm': False, 'image': list(image)}


def _s32(v):
    return v - 0x100000000 if v & 0x80000000 else v


_OFFS = {}


class Gfx:
    def __init__(self, side, pe, addrs, ctx, bpp=32, is3d=0, w=48, h=40,
                 surfaces=2, fmt565=True, stubs=None, gl=False, crt=True):
        self.side, self.pe, self.addrs, self.ctx = side, pe, addrs, ctx
        self.bpp, self.is3d, self.w, self.h = bpp, is3d, w, h
        self.nsurf, self.fmt565 = surfaces, fmt565
        self.stubs, self.gl = stubs or {}, gl
        self.crt = crt                       # False: lib_model brings new, delete and memcpy
        self.pitch = (w * (bpp // 8) + 11) & ~3
        self.top = OBJECTS
        self.pokes = []
        self.lock_rc, self.blt_rc = [], []
        self._freed, self._names, self._list = [], None, None
        self.color_key = (0, 0)
        self.shadow = 0x0841 if bpp == 16 else 0x101008     # the mode's shadow colour
        self.fade, self.global_tint, self.brightness, self.gamma = 20, 0xFFFFFF, 0, 0
        self.m = None

    # -- layout -----------------------------------------------------------
    def off(self, cls, *path):
        """Offset of a member on this side; path walks (member, class) pairs."""
        key = (self.side, cls)
        if key not in _OFFS:
            import layout
            if self.side == 'orig':
                src = Path(__file__).resolve().parents[2] / 'src'
                _OFFS[key] = layout.exe_offsets_dir(cls, src)
            else:
                _OFFS[key] = {n: o for n, (o, _s) in
                              layout.our_offsets(Path(self.ctx['pdb']), cls).items()}
        if self.side == 'orig' and path[0] in EXE_BASE.get(cls, ()):
            o = EXE_BASE[cls][path[0]]
        else:
            o = _OFFS[key][path[0]]
        return o + self.off(*path[1:]) if len(path) > 1 else o

    def alloc(self, size):
        a = self.top
        self.top = (a + size + 15) & ~15
        assert self.top < PIXELS
        return a

    def poke(self, addr, fmt, *vals):
        self.pokes.append((addr, struct.pack('<' + fmt, *vals)))

    def blob(self, data, size=0):
        a = self.alloc(max(len(data), size, 4))
        self.pokes.append((a, bytes(data)))
        return a

    def vid_image(self, cls, size, tint=0xFFFFFF, add=0, light=0xFFFFFF):
        """A CVidImage-derived object as its constructor leaves it: no palette
        yet, white tint, no range affects."""
        a = self.blob(b'', size)
        affects = a + self.off('CVidImage', 'm_paletteAffects')
        self.poke(affects, '3I', tint, add, light)
        return a

    def res(self, cls, demands=1, **fields):
        """A CRes-derived object with the given members set."""
        a = self.blob(b'', 0x100)
        self.poke(a + self.off('CRes', 'field_40'), 'i', demands)
        for n, v in fields.items():
            self.poke(a + self.off(cls, n), 'I', v & 0xFFFFFFFF)
        return a

    def string(self, text):
        """The address of a CString holding `text`."""
        chars = self.blob(struct.pack('<iii', 1, len(text), len(text)) + text + b'\0') + 12
        cell = self.blob(struct.pack('<I', chars))
        self._cells = dict(getattr(self, '_cells', {}), **{cell: chars})
        return cell

    def read_blob(self, cell):
        """The character pointer inside a string() cell, before the run."""
        return self._cells[cell]

    def freed(self, names):
        """Record which of the named blocks the function frees."""
        def rec():
            return ['freed', [names.get(p, 'node') for p in self._freed if p in names]]
        self._names = rec

    def list_at(self, key, items, names):
        """Plant a CPtrList at the global `key`; returns the node addresses.
        Both builds keep {vtable, head, tail, count} and {next, prev, data}."""
        nodes = [self.blob(b'', 12) for _ in items]
        for i, (n, v) in enumerate(zip(nodes, items)):
            self.poke(n, '3I', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, v)
        self._list = (self.a(key), nodes, names)
        self.poke(self.a(key) + 4, '6I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes), 0, 0, 10)
        return nodes

    def rect(self, r):
        return self.blob(struct.pack('<4i', *r))

    def a(self, key):
        return self.addrs[key + '_' + self.side]

    def pixels(self, i):
        return PIXELS + i * PIXEL_STEP

    # -- the world --------------------------------------------------------
    def start(self, args=(), this=0, conv='thiscall'):
        from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
        BLK_PTR[0] = BLK_LO
        dummy = blk_alloc(16)
        blocks = [('a%d' % i, blk_alloc(4), 4, 'val') for i in range(len(args))]
        m = self.m = Machine(self.side, self.pe, self.addrs[self.side], conv,
                             dummy, 4, blocks)
        m.this_addr = this or dummy
        m.this_size = 0                       # objects live in the heap region
        for (n, _a, _s, _m), v in zip(blocks, args):
            m.set_arg(n, 0, struct.pack('<I', v & 0xFFFFFFFF))
        w = lambda a, fmt, *v: m.uc.mem_write(a, struct.pack('<' + fmt, *v))
        w(self.a('gch'), 'I', CHITIN)
        vid = CHITIN + self.off('CChitin', 'cVideo')
        w(vid + self.off('CVideo', 'm_nBpp'), 'H', self.bpp)
        w(vid + self.off('CVideo', 'm_bIs3dAccelerated'), 'I', self.is3d)
        w(vid + self.off('CVideo', 'm_pCurrentVidMode'), 'I', MODE)
        w(CHITIN + self.off('CChitin', 'pActiveEngine'), 'I', ENGINE)
        w(ENGINE + self.off('CWarp', 'pVidMode'), 'I', MODE)
        w(MODE, 'I', self.a('vt_inf'))
        mode = lambda n, fmt, v: w(MODE + self.off('CVidInf', n), fmt, v)
        if self.bpp == 16 and self.fmt565:
            f = (0xF800, 0x7E0, 0x1F, 11, 5, 0, 5, 6, 5)
        elif self.bpp == 16:
            f = (0x7C00, 0x3E0, 0x1F, 10, 5, 0, 5, 5, 5)
        else:
            f = (0xFF0000, 0xFF00, 0xFF, 16, 8, 0, 8, 8, 8)
        self.masks = f[:3]
        for i, c in enumerate('RGB'):
            mode('m_dw%sBitMask' % c, 'I', f[i])
            mode('m_dw%sBitShift' % c, 'I', f[3 + i])
            mode('m_dw%sBitCount' % c, 'I', f[6 + i])
        for n, c in zip(('field_C2', 'field_C6', 'field_CA'), f[6:]):
            mode(n, 'I', 8 - c)
        mode('field_24', 'I', self.shadow)
        mode('m_nFade', 'B', self.fade)
        mode('rgbGlobalTint', 'I', self.global_tint)
        mode('m_nBrightnessCorrection', 'B', self.brightness)
        mode('m_nGammaCorrection', 'B', self.gamma)
        mode('m_nSurfaces', 'I', self.nsurf)
        mode('pSurfaces', 'I', SURF_TABLE)
        for i in range(self.nsurf):
            w(SURF_TABLE + 4 * i, 'I', SURF_OBJ + 16 * i)
            w(SURF_OBJ + 16 * i, 'I', SURF_VT)
            m.uc.mem_write(self.pixels(i), bytes(
                (x * 7 + y * 13 + i * 5 + 3) & 0xFF
                for y in range(self.h) for x in range(self.pitch)))
        self._next = STUB_PAGE + 0x800
        trap = self._model('ddraw slot not modelled', 'cdecl', 0, lambda *_: 0)
        for s in range(0, 0x84, 4):
            w(SURF_VT + s, 'I', trap)
        for n, (so, su, k) in SURFACE.items():
            fn = getattr(self, '_' + n.lower(), None)
            conv_, n_ = ('stdcall', k + 1) if self.side == 'orig' else ('thiscall', k)
            a = self._model('surface.' + n, conv_, n_, fn or self._plain(n))
            w(SURF_VT + (so if self.side == 'orig' else su), 'I', a)
        if self.side == 'orig':
            for n, (cell, k) in USER32.items():
                w(cell, 'I', self._model(n, 'stdcall', k, getattr(self, '_u_' + n), rec=False))
            for n, cell in CRITSECT.items():
                w(cell, 'I', self._model(n, 'stdcall', 1, lambda *_: 0, rec=False))
            for n, (at, k) in EXE_CRT.items() if self.crt else ():
                self._model(n, 'cdecl', k, getattr(self, '_c_' + n), at=at, rec=False)
        else:
            for n in OURS_USER32:
                w(self.a('imp_' + n), 'I', self._model(n, 'stdcall', USER32[n][1],
                                                       getattr(self, '_u_' + n), rec=False))
            for n, (_i, k) in OURS_CRT.items():
                w(self.a('imp_' + n), 'I', self._model(n, 'cdecl', k, getattr(self, '_c_' + n),
                                                       rec=False))
        # An assertion never comes back in ours: end the run there, both sides.
        self.m.add_stub({'name': 'UtilAssert', 'kind': 'code', 'addr': self.a('assert'),
                         'conv': 'cdecl', 'nargs': 4, 'arg_masks': [0] * 4, 'noreturn': True})
        if self.gl:
            for n, (_o, _u, kinds) in GL.items():
                size = sum(2 if c == 'd' else 1 for c in kinds)
                w(self.a('gl_' + n), 'I', self._model(n, 'stdcall', size, self._glfn(n, kinds)))
        for k, spec in self.stubs.items():
            if spec is LOCK_STUBS.get(k):
                if spec[self.side == 'ours'] is not None:
                    self._model(k, spec[2], spec[3], lambda *_: 1, at=self.a('st_' + k), rec=False)
                continue
            if spec[self.side == 'ours'] is None:
                continue
            fn = getattr(self, 'on_' + k, None)
            mine = spec[self.side == 'ours']
            conv = spec[2] if isinstance(spec[2], str) else spec[2][self.side == 'ours']
            cell = self.a('st_' + k) if isinstance(mine, tuple) else None      # an import slot
            at = self._model(k, conv, spec[3], fn or (lambda *_: 0),
                             at=None if cell else self.a('st_' + k),
                             pop=spec[4] if len(spec) > 4 else None)
            if cell:
                w(cell, 'I', at)
        for addr, data in self.pokes:
            m.uc.mem_write(addr, data)
        if self._names:
            m.at_end.append(self._names)
        if self._list:
            m.at_end.append(self._walk)
            nodes = self._list[1]            # a removed node keeps different links
            m.heap_map = lambda off: (SCRATCH - HEAP if any(
                n <= off + HEAP < n + 12 for n in nodes) else off)
        return m

    def _walk(self):
        base, _n, names = self._list
        head, tail, count = self.read(base + 4, '3I')
        out, last = [], 0
        while head and len(out) < 50:
            last, (head, _p, v) = head, self.read(head, '3I')
            out.append(names.get(v, v))
        return ['list', count, out, tail == last]

    def on(self, key, fn):
        """fn(*args) -> ret, (ret, [recorded]) or (ret, None) = not recorded."""
        setattr(self, 'on_' + key, fn)

    def clears(self, addr, size, name):
        """Fill an image buffer with a pattern now; at the end compare how much
        of it the function cleared and what it left behind."""
        import hashlib
        self.m.uc.mem_write(addr, b'\xA5' * size)

        def decode():
            d = bytes(self.m.uc.mem_read(addr, size))
            return [name, len(d) - len(d.lstrip(b'\0')), hashlib.sha1(d).hexdigest()]
        self.m.at_end.append(decode)

    def _model(self, name, conv, nargs, fn, at=None, rec=True, pop=None):
        if at is None:
            at = self._next
            self._next += 0x10

        def action(_m, raw):
            r = fn(*raw)
            ret, what = r if isinstance(r, tuple) else (r, [_m._norm(x) for x in raw])
            return (ret or 0), (what if rec else None)
        self.m.add_stub({'name': name, 'kind': 'code', 'addr': at, 'conv': conv,
                         'nargs': nargs, 'action': action, 'inline_ok': not rec,
                         'pop': pop if pop is not None else (0 if conv == 'cdecl' else 4 * nargs)})
        return at

    # -- memory helpers ---------------------------------------------------
    def read(self, a, fmt):
        return struct.unpack('<' + fmt, bytes(self.m.uc.mem_read(a, struct.calcsize('<' + fmt))))

    def write(self, a, fmt, *v):
        self.m.uc.mem_write(a, struct.pack('<' + fmt, *v))

    def rd_rect(self, a):
        return list(self.read(a, '4i')) if a else None

    def follow(self, a):
        """A function pointer, past our linker's incremental jump thunk."""
        op, rel = self.read(a, 'Bi')
        return (a + 5 + rel) & 0xFFFFFFFF if op == 0xE9 else a

    # -- DirectDraw -------------------------------------------------------
    def surf(self, obj):
        i = (obj - SURF_OBJ) // 16
        return i if 0 <= i < self.nsurf else hex(obj)

    def _plain(self, name):
        return lambda this, *a: (0, [self.surf(this)] + [hex(x) for x in a])

    def _lock(self, this, prect, pdesc, flags, _ev):
        i = self.surf(this)
        r = self.rd_rect(prect)
        rc = self.lock_rc.pop(0) if self.lock_rc else 0
        if not rc:
            x, y = (r[0], r[1]) if r else (0, 0)
            self.write(pdesc + 0x08, 'IIi', self.h, self.w, self.pitch)
            self.write(pdesc + 0x24, 'I', self.pixels(i) + y * self.pitch + x * (self.bpp // 8))
            self.write(pdesc + 0x54, 'IIII', self.bpp, *self.masks)
        return rc, [i, r, hex(flags)]

    def _unlock(self, this, p):
        return 0, [self.surf(this), self.m._norm(p)]

    def _fx(self, flags, p):
        out = []
        if p and flags & 0x400:
            out.append(('fill', hex(self.read(p + 0x50, 'I')[0])))
        if p and flags & 0x800:
            out.append(('fx', hex(self.read(p + 4, 'I')[0])))
        return out

    def _blt(self, this, pdst, src, psrc, flags, fx):
        return (self.blt_rc.pop(0) if self.blt_rc else 0), [
            self.surf(this), self.rd_rect(pdst), self.surf(src) if src else None,
            self.rd_rect(psrc), hex(flags), self._fx(flags, fx)]

    def _bltfast(self, this, x, y, src, psrc, trans):
        return (self.blt_rc.pop(0) if self.blt_rc else 0), [
            self.surf(this), _s32(x), _s32(y), self.surf(src), self.rd_rect(psrc), hex(trans)]

    def dx_blitter(self):
        """cVidBlitter as its constructor leaves it: every route DirectDraw's."""
        b = CHITIN + self.off('CChitin', 'cVideo', 'CVideo', 'cVidBlitter')
        for n in ('m_pfnBltFast', 'm_pfnSrcKeyBltFast', 'm_pfnBltNoFX', 'm_pfnSrcKeyBltNoFX',
                  'm_pfnBltFX', 'm_pfnSrcKeyBltFX'):
            self.write(b + self.off('CVidBlitter', n), 'I',
                       self.a('dxfast' if 'Fast' in n else 'dxblt'))
        return b

    def _setcolorkey(self, this, flags, p):
        self.color_key = self.read(p, '2I')
        return 0, [self.surf(this), hex(flags), self.color_key]

    def _getcolorkey(self, this, flags, p):
        self.put(p, struct.pack('<2I', *self.color_key))
        return 0, [self.surf(this), hex(flags)]

    # -- OpenGL -----------------------------------------------------------
    def _glfn(self, name, kinds):
        def fn(*raw):
            out, i = [], 0
            for c in kinds:
                if c == 'd':
                    out.append('%.6g' % struct.unpack('<d', struct.pack('<II', *raw[i:i + 2])))
                    i += 2
                    continue
                v = raw[i]
                i += 1
                out.append('%.6g' % struct.unpack('<f', struct.pack('<I', v)) if c == 'f'
                           else v if c == 'i' else 'NULL' if not v else 'ptr')
            if name in GL_TEXELS and raw[-1]:
                wi, hi, _f = GL_TEXELS[name]
                out[-1] = bytes(self.m.uc.mem_read(raw[-1], raw[wi] * raw[hi] * 4)).hex()
            elif name == 'glDeleteTextures':
                out[-1] = list(self.read(raw[1], '%dI' % raw[0]))
            elif name == 'glPolygonStipple':
                out[-1] = bytes(self.m.uc.mem_read(raw[0], 128)).hex()
            return 0, out
        return fn

    # -- C runtime --------------------------------------------------------
    def put(self, a, data):
        """A write the function under test asked for: it belongs in the log."""
        self.m.uc.mem_write(a, data)
        if len(data) > 0x20000:                 # texImageData; see clears()
            return
        for i in range(0, len(data) & ~3, 4):
            self.m._rec_write(a + i, 4, struct.unpack_from('<I', data, i)[0])
        for i in range(len(data) & ~3, len(data)):
            self.m._rec_write(a + i, 1, data[i])

    def _c_memset(self, d, v, n):
        self.put(d, bytes([v & 0xFF]) * n)
        return d

    def _c_memcpy(self, d, s, n):
        self.put(d, bytes(self.m.uc.mem_read(s, n)) if n else b'')
        return d

    _c_memmove = _c_memcpy

    def _c_malloc(self, n):
        return self.alloc(n)

    def _c_free(self, p):
        self._freed.append(p)
        return 0

    # -- USER32 (ours runs its own inline versions of the rest) -------
    def putr(self, p, fmt, *v):
        self.put(p, struct.pack('<' + fmt, *v))

    def _u_SetRect(self, p, *v):
        self.put(p, struct.pack('<4I', *v))
        return 1

    def _u_SetRectEmpty(self, p):
        self.putr(p, '4i', 0, 0, 0, 0)
        return 1

    def _u_CopyRect(self, d, s):
        self.putr(d, '4i', *self.rd_rect(s))
        return 1

    def _u_IsRectEmpty(self, p):
        r = self.rd_rect(p)
        return int(r[0] >= r[2] or r[1] >= r[3])

    def _u_PtInRect(self, p, x, y):
        r = self.rd_rect(p)
        return int(r[0] <= _s32(x) < r[2] and r[1] <= _s32(y) < r[3])

    def _u_EqualRect(self, a, b):
        return int(self.rd_rect(a) == self.rd_rect(b))

    def _u_OffsetRect(self, p, dx, dy):
        r, dx, dy = self.rd_rect(p), _s32(dx), _s32(dy)
        self.putr(p, '4i', r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy)
        return 1

    def _u_InflateRect(self, p, dx, dy):
        r, dx, dy = self.rd_rect(p), _s32(dx), _s32(dy)
        self.putr(p, '4i', r[0] - dx, r[1] - dy, r[2] + dx, r[3] + dy)
        return 1

    def _u_IntersectRect(self, d, a, b):
        a, b = self.rd_rect(a), self.rd_rect(b)
        r = (max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3]))
        ok = r[0] < r[2] and r[1] < r[3] and a[0] < a[2] and a[1] < a[3]
        self.putr(d, '4i', *(r if ok else (0, 0, 0, 0)))
        return int(ok)

    def _u_UnionRect(self, d, a, b):
        a, b = self.rd_rect(a), self.rd_rect(b)
        e = lambda r: r[0] >= r[2] or r[1] >= r[3]
        r = ([0] * 4 if e(a) and e(b) else b if e(a) else a if e(b) else
             [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])])
        self.putr(d, '4i', *r)
        return int(not e(r))
