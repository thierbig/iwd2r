"""Shared fixture for the CVideo3d.cpp cases that issue OpenGL commands.

Every gl* entry point is a static function pointer: a data cell on both
sides, exe 0x907514.. and ours the CVideo3d::gl* members.  The exe cells are
named from its own loader (0x7B8000-0x7BA200), which stores
GetProcAddress("glX") into them.  Each case stubs exactly the cells the
function needs; the others stay NULL, so a call through any other pointer
faults instead of passing unseen.  The stubs record the raw dwords pushed
(a float is its bit pattern, a double two dwords), so the compared stream
holds every command, its order and every argument.

CVidMode::CheckResults3d (0x7BEA80) is recorded too, with `this`: the video
mode reached through g_pChitin->pActiveEngine->pVidMode, or NULL without an
engine (the exe inlines that walk with a NULL test, ours runs
CChitin::GetCurrentVideoMode).
"""
import struct

SUB_PIXEL_SHIFT_EXE = 0x848398      # 0.2f in the exe's .rdata

# name -> (exe pointer cell, argument letters: I/H dword, M float, N double)
GL = {
    'glBegin': (0x907524, 'I'),
    'glBlendFunc': (0x907530, 'II'),
    'glClear': (0x90753C, 'I'),
    'glClearColor': (0x907544, 'MMMM'),
    'glClearDepth': (0x907548, 'N'),
    'glColor4f': (0x9075A8, 'MMMM'),
    'glCullFace': (0x9075F8, 'I'),
    'glDisable': (0x907610, 'I'),
    'glEnable': (0x907634, 'I'),
    'glEnd': (0x90763C, ''),
    'glFrontFace': (0x907690, 'I'),
    'glLineWidth': (0x907780, 'M'),
    'glLoadIdentity': (0x907788, ''),
    'glMatrixMode': (0x9077CC, 'I'),
    'glOrtho': (0x907808, 'NNNNNN'),
    'glPixelStorei': (0x907820, 'IH'),
    'glPointSize': (0x907830, 'M'),
    'glPushMatrix': (0x90785C, ''),
    'glScissor': (0x907900, 'HHHH'),
    'glShadeModel': (0x907908, 'I'),
    'glVertex3f': (0x907A14, 'MMM'),
    'glViewport': (0x907A50, 'HHHH'),
}

COMMON = {
    'gch_orig': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'chk_orig': 0x7BEA80,
    'chk_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
}

SCREEN = {
    'scrw_orig': 0x8BA31C, 'scrw_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
    'scrh_orig': 0x8BA31E, 'scrh_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
}

LINE_GL = ('glColor4f', 'glDisable', 'glLineWidth', 'glBegin', 'glVertex3f',
           'glEnd')
OCTANT_GL = ('glDisable', 'glColor4f', 'glPointSize', 'glBegin', 'glVertex3f',
             'glEnd')
PTINRECT = {'ptinrect_orig': 0x8474F8,
            'ptinrect_ours': ('import', 'user32.dll!PtInRect')}


def gl_extra(*names):
    """CASE['extra'] entries for the pointer cells `names`."""
    out = dict(COMMON)
    for n in names:
        cell, sig = GL[n]
        args = 'X%s@ZA' % sig if sig else 'XXZA'
        out[n + '_orig'] = cell
        out[n + '_ours'] = ('map', '?%s@CVideo3d@@2P6G%s' % (n, args))
    return out


def dw(*vals):
    return b''.join(struct.pack('<I', v & 0xFFFFFFFF) for v in vals)


def fbits(v):
    return struct.unpack('<I', struct.pack('<f', v))[0]


class Rig:
    """One side of one case: the machine, its planted objects and its stubs."""

    def __init__(self, side, pe, addrs, ctx, conv, this_size, args):
        """args: [(name, bytes, 'ref')] or [(name, int, 'val')]."""
        import machine
        machine.BLK_PTR[0] = machine.BLK_LO     # same addresses on both sides
        self.side, self.addrs, self.ctx = side, addrs, ctx
        self.orig = side == 'orig'
        self.this = machine.blk_alloc(this_size or 4)
        blocks, data = [], []
        for name, val, mode in args:
            raw = val if mode == 'ref' else dw(val)
            addr = machine.blk_alloc(len(raw))
            blocks.append((name, addr, len(raw), mode))
            data.append((addr, raw))
        self.m = machine.Machine(side, pe, addrs[side], conv, self.this,
                                 this_size or 4, blocks)
        for addr, raw in data:
            self.m.uc.mem_write(addr, raw)
        self._alloc = machine.blk_alloc
        self.gch = self.vm = 0

    def a(self, key):
        return self.addrs[key + '_' + self.side]

    def off(self, exe, cls, *path):
        """exe offset, or ours read live from the build PDB."""
        if self.orig:
            return exe
        import layout
        return layout.nested_offset(self.ctx['pdb'], cls, path)

    def block(self, size, raw=b''):
        addr = self._alloc(size)
        self.m.uc.mem_write(addr, raw.ljust(size, b'\0'))
        return addr

    def poke(self, addr, *vals):
        self.m.uc.mem_write(addr, dw(*vals))

    def read(self, addr, n):
        return struct.unpack('<%dI' % n, self.m.uc.mem_read(addr, 4 * n))

    def chitin(self, engine=True, is3d=1):
        """g_pChitin -> pActiveEngine -> pVidMode, or no engine."""
        self.gch, warp = self.block(0xA00), self.block(0x40)
        self.vm = self.block(0x200)
        self.poke(self.a('gch'), self.gch)
        if engine:
            self.poke(self.gch + self.off(0x3C4, 'CChitin', 'pActiveEngine'), warp)
        self.poke(warp + self.off(4, 'CWarp', 'pVidMode'), self.vm)
        self.poke(self.gch + self.off(0x91C, 'CChitin', 'cVideo', 'm_bIs3dAccelerated'), is3d)
        self.stub('CVidMode::CheckResults3d', self.a('chk'), 'thiscall', 1)

    def screen(self, w, h):
        self.m.uc.mem_write(self.a('scrw'), struct.pack('<H', w))
        self.m.uc.mem_write(self.a('scrh'), struct.pack('<H', h))

    def stub(self, name, addr, conv, nargs, ret=0, **kw):
        """A recorded callee.  conv: thiscall/stdcall pop their arguments."""
        spec = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
                'nargs': nargs, 'pop': 0 if conv == 'cdecl' else 4 * nargs,
                'ret': ret}
        spec.update(kw)
        if 'action' not in kw:
            # machine 'plain' reads its return value from ret/rets
            spec.setdefault('default', {'ret': ret})
        self.m.add_stub(spec)

    def gl(self, *names):
        for n in names:
            self.stub(n, self.a(n), 'stdcall',
                      sum(2 if c == 'N' else 1 for c in GL[n][1]), kind='iat')

    def vtable(self, obj, slots):
        """Point obj's vtable at a table of STUB_PAGE pockets.
        slots: {byte offset: (name, nargs, ret or stub keywords)}."""
        table = self.block(max(slots) + 4)
        self.poke(obj, table)
        for at, (name, nargs, kw) in slots.items():
            if not isinstance(kw, dict):
                kw = {'ret': kw}
            self.stub(name, table + at, 'thiscall', nargs, kind='iat', **kw)
        return table

    def user32(self, name, slot, nargs, **kw):
        """A Win32 call: the exe's stdcall import slot, our cdecl shim."""
        if self.orig:
            self.stub(name, slot, 'stdcall', nargs, kind='iat', **kw)
        else:
            self.stub(name, self.addrs[name + '_ours'], 'cdecl', nargs, **kw)

    def setrect_exe(self):
        """The exe calls USER32 SetRect; our CRect constructor is inline."""
        def action(m, raw):
            self.poke(raw[0], *raw[1:])
            return 1, None
        if self.orig:
            self.stub('SetRect', 0x8474CC, 'stdcall', 5, kind='iat', action=action)

    def line_stub(self, addr):
        """DrawLine3d recorded with the clip rectangle's content."""
        def action(m, raw):
            this, x1, y1, x2, y2, clip, color = raw
            return 1, [m._norm(this), [x1, y1, x2, y2], list(self.read(clip, 4)),
                       '%08x' % color]
        self.stub('CVidMode::DrawLine3d', addr, 'thiscall', 6, action=action)

    def octant_world(self):
        """What the octants' real bodies need: their GL cells, user32's
        PtInRect, and 0.5 in the exe's SUB_PIXEL_SHIFT cell, the value ours
        deliberately uses there (NOTE in CVidMode::DrawEllipseHOctant3d)."""
        def ptinrect(m, raw):
            rect = self.read(raw[0], 4)
            left, top, right, bottom, x, y = (
                v - (1 << 32) if v >> 31 else v for v in rect + tuple(raw[1:]))
            return int(left <= x < right and top <= y < bottom), [list(rect)] + raw[1:]
        self.gl(*OCTANT_GL)
        self.stub('PtInRect', self.a('ptinrect'), 'stdcall', 3, kind='iat',
                  action=ptinrect)
        if self.orig:
            self.poke(SUB_PIXEL_SHIFT_EXE, fbits(0.5))
