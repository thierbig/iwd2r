"""0x7C64F0 CVidTile::RenderTexture(nTextureId, rDest, x, y, dwFlags)
(thiscall, ret 0x14) -- draws one 64px world tile as a textured GL
quad: guards (nTextureId >= 9 or == 2 else return), converts x/y to
floats (x2/y2 = +64.0f), glEnable(GL_TEXTURE_2D), stores
g_pChitin->cVideo.field_13E = nTextureId, glBindTexture(GL_TEXTURE_2D,
nid), glTexParameterf MAG/MIN = GL_NEAREST (0x46180000 float bits),
glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE 0x46040000
bits), blend arm on dwFlags & 3 (glEnable(GL_BLEND) + glBlendFunc(GL_SRC_ALPHA,
GL_ONE_MINUS_SRC_ALPHA)), glColor4f(1,1,1,1), adds SUB_PIXEL_SHIFT
0.2f ([0x848398] = 0x3e4ccccd, ours CVideo3d::SUB_PIXEL_SHIFT) to all
four coords, glBegin(GL_TRIANGLE_STRIP) + glTexCoord2f/glVertex3f
quad (x1,y1  x1,y2  x2,y1  x2,y2, z 0.0f), glEnd, blend arm
glDisable(GL_BLEND), with a CheckResults3d(0) seam after every group
(ten sites: 0x7c6566/0x7c659d/0x7c65d2/0x7c6606/0x7c663a/0x7c666e/
0x7c669d/0x7c66d7/0x7c67ab/0x7c67d6).  Ours src/CVidImage.cpp:1586.

FIXED against the exe before this case (fix commit cites the
addresses): ours lacked the glTexEnvf + CheckResults3d after the
MIN-filter seam (exe call 0x7c661a via [0x90799c], CR 0x7c663a), had
an extra glPixelStorei(GL_UNPACK_ALIGNMENT, 1) + CR pair before the
tail (exe CR9 0x7c67ab sits right after glEnd; no glPixelStorei call
anywhere in 0x7C64F0-0x7C67DF), and lacked the CR after
glDisable(GL_BLEND) (exe 0x7c67d6).  Exe vertex wiring matches ours
exactly (V1 x1,y1  V2 x1,y2  V3 x2,y1  V4 x2,y2, both coords +0.2).

Void return both sides (ours QAEX) -> CASE['returns'] 'void': the exe
exits with eax = last callee ret (guard-fail path exits with the
uninitialized arg3 float bits), which the ret lane must ignore.
rDest (arg 2) is never read by either image -- it travels as a
planted 16-byte 'ref' block so the ABI matches.  The body never
touches this.

Receiver-mode seam (same as c7c61d0): exe INLINES
CChitin::GetCurrentVideoMode ([g_pChitin] -> +0x3c4 -> [x+4], xor on
NULL; chitin+0x3c4 unplanted -> NULL arm, ecx 0) and calls
CheckResults3d DIRECT 0x7BEA80; ours calls the real getter (stubbed
ours-only inline_ok, ret 0).  __security_check_cookie stubbed
ours-only.  The exe's register pushes riding the seam calls (push ebp
0x7c6637, push ebx/push edi 0x7c66d3-d4) are stack saves popped at
0x7c67b2/0x7c6794-95, not args -- the stub lane sees only the CR
arg 0.

GL lane (same as c7c5f60/c7c61d0): both images lower GL through
.data function pointers (exe slots 0x907634 glEnable / 0x907610
glDisable / 0x907528 glBindTexture / 0x9079cc glTexParameterf /
0x90799c glTexEnvf / 0x907530 glBlendFunc / 0x9075a8 glColor4f /
0x907524 glBegin / 0x907940 glTexCoord2f / 0x907a14 glVertex3f /
0x90763c glEnd; ours the CVideo3d::gl* statics from the build map);
per-side hook addresses are planted on STUB_PAGE and both sides call
the SAME named stdcall stubs, arg-for-arg including float bits.
Distinct x/y per set make every vertex float unique, so any wiring
drift flips bits.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidTile::RenderTexture',
    'short': 'VidTile::RenderTexture',
    'exe': 0x7C64F0,
    'ours': ('map', '?RenderTexture@CVidTile@@QAEXHABVCRect@@HHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidTile',
    'this_size': 0xA8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
    },
}

# stub hook offsets on STUB_PAGE, planted into each side's GL fn pointer
_HK = {
    'glEnable': 0x130,
    'glDisable': 0x140,
    'glBindTexture': 0x150,
    'glTexParameterf': 0x160,
    'glTexEnvf': 0x170,
    'glBlendFunc': 0x180,
    'glColor4f': 0x190,
    'glBegin': 0x1A0,
    'glTexCoord2f': 0x1B0,
    'glVertex3f': 0x1C0,
    'glEnd': 0x1D0,
}

_GL_ORIG = {
    'glEnable': 0x907634,       # call [0x907634]  @0x7C6547, 0x7C664D
    'glDisable': 0x907610,      # call [0x907610]  @0x7C67BA
    'glBindTexture': 0x907528,  # call [0x907528]  @0x7C657C
    'glTexParameterf': 0x9079cc,  # call [0x9079cc]  @0x7C65B1, 0x7C65E6
    'glTexEnvf': 0x90799c,      # call [0x90799c]  @0x7C661A
    'glBlendFunc': 0x907530,    # call [0x907530]  @0x7C667D
    'glColor4f': 0x9075a8,      # call [0x9075a8]  @0x7C66B6
    'glBegin': 0x907524,        # call [0x907524]  @0x7C66DE
    'glTexCoord2f': 0x907940,   # call [0x907940]  @0x7C66E8..0x7C6778
    'glVertex3f': 0x907a14,     # call [0x907a14]  @0x7C6716..0x7C6782
    'glEnd': 0x90763c,          # call [0x90763c]  @0x7C6788
}

_GL_OURS_MAP = {
    'glEnable': '?glEnable@CVideo3d@@2P6GXI@ZA',
    'glDisable': '?glDisable@CVideo3d@@2P6GXI@ZA',
    'glBindTexture': '?glBindTexture@CVideo3d@@2P6GXII@ZA',
    'glTexParameterf': '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA',
    'glTexEnvf': '?glTexEnvf@CVideo3d@@2P6GXIIM@ZA',
    'glBlendFunc': '?glBlendFunc@CVideo3d@@2P6GXII@ZA',
    'glColor4f': '?glColor4f@CVideo3d@@2P6GXMMMM@ZA',
    'glBegin': '?glBegin@CVideo3d@@2P6GXI@ZA',
    'glTexCoord2f': '?glTexCoord2f@CVideo3d@@2P6GXMM@ZA',
    'glVertex3f': '?glVertex3f@CVideo3d@@2P6GXMMM@ZA',
    'glEnd': '?glEnd@CVideo3d@@2P6GXXZA',
}

_GL_CONV = {  # (nargs, pop) -- GL is __stdcall (P6G), callee pops
    'glEnable': (1, 4),
    'glDisable': (1, 4),
    'glBindTexture': (2, 8),
    'glTexParameterf': (3, 12),
    'glTexEnvf': (3, 12),
    'glBlendFunc': (2, 8),
    'glColor4f': (4, 16),
    'glBegin': (1, 4),
    'glTexCoord2f': (2, 8),
    'glVertex3f': (3, 12),
    'glEnd': (0, 0),
}

# GL .data pointer map symbols (ours), added to extras after definition
CASE['extra'].update(
    {('gl_%s_ours' % k): ('map', v) for k, v in _GL_OURS_MAP.items()})

# exe pins (disasm 0x7C64F0-0x7C67DF)
EXE_CH_F13E = 0x928    # mov [ecx+0x928],esi      cVideo.field_13E @0x7C6576
EXE_SUBPIXEL = 0x848398  # fadd [0x848398]        0.2f = SUB_PIXEL_SHIFT
EXE_TAIL = 0x7C67EC    # pop esi; add esp,0x10; ret 0x14 (guard/skip exit)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    p = struct.pack

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)  # fake CChitin (cVideo embedded fields)
    rectb = blk_alloc(0x10)     # rDest CRect (unread by both sides)
    nidb = blk_alloc(4)
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    flgb = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('nTextureId', nidb, 4, 'val'),
        ('rDest', rectb, 0x10, 'ref'),
        ('x', xb, 4, 'val'),
        ('y', yb, 4, 'val'),
        ('dwFlags', flgb, 4, 'val'),
    ])
    m.set_arg('nTextureId', 0, p('<i', inp['nid']))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))

    if side == 'orig':
        ch13e = EXE_CH_F13E
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch13e = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13E'))
        assert ch13e == EXE_CH_F13E, hex(ch13e)

    # g_pChitin -> chitin block; cVideo.field_13E zero preseed (the body
    # stores nTextureId there).  chitin+0x3c4 stays 0: the exe inline
    # getter takes the xor arm and ours' stubbed getter rets 0.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + ch13e, p('<I', 0))

    def gl_slot(name):
        ptr = _GL_ORIG[name] if side == 'orig' else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, p('<I', STUB_PAGE + _HK[name]))

    # GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # both sides, including the float bit patterns.
    for name in _GL_ORIG:
        nargs, pop = _GL_CONV[name]
        m.add_stub({
            'name': 'CVideo3d::%s' % name,
            'kind': 'func',
            'addr': STUB_PAGE + _HK[name],
            'conv': 'stdcall',
            'nargs': nargs,
            'pop': pop,
            'arg_masks': [None] * (nargs + 1),
            'default': {'ret': 0},
        })
        gl_slot(name)

    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.  exe:
    # direct 0x7BEA80 (ten call sites); ours: map body.  Receiver 0 both
    # sides (unplanted +0x3c4 / stubbed getter).  Per-set ret = flip proof.
    m.add_stub({
        'name': 'CVidMode::CheckResults3d',
        'kind': 'code',
        'addr': 0x7BEA80 if side == 'orig' else addrs['check_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'default': {'ret': inp['check_ret']},
    })
    # ours-only: CChitin::GetCurrentVideoMode (exe inlines it) and /GS
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['scc_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'rets': [0], 'keep_eax': True, 'inline_ok': True})
    return m


def _s(**kw):
    base = dict(nid=9, x=100, y=200, flags=0, check_ret=0)
    base.update(kw)
    return base


SETS = {
    's1-guard-fail': _s(nid=5, x=1, y=2, flags=3),
    's2-norm-blend-off': _s(),
    's3-blend-xy-zero': _s(nid=2, flags=3, x=0, y=0),
    's4-flip': _s(nid=11, flags=1, x=0x41, y=0x7F, check_ret=1),
    's5-flag-bit1': _s(flags=2, x=300, y=400),
}
