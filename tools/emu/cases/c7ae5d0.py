"""0x7AE5D0 CVidCell::Render -- differential emu case.

thiscall, 6 stack args (USHORT* pDest, int nWidth, int nY, int nX,
DWORD dwFlags, int nTrans), int, ret 0x18.  Evidence
docs/evidence/7AE5D0.md / ours src/CVidCell.cpp.

Shape: the TRANSLUCENT|BRIGHTEST conflict assert (dwFlags 2|8 ->
UtilAssert 0x76e, noreturn both sides, terminated-compare) fires
before anything else.  With m_pFrame (this+0xD0) planted non-null the
corrupted-BAM arm is skipped.  dwFlags 0 selects the plain arm: the
translucency statics (DAT_008bac8c shadows, DAT_009064f4 brightness
gate) are all short-circuited by flag bits 2/4/0x200 == 0, so the
body reads the bpp short at g_pChitin+0x7ea (the embedded cVideo
struct's first field) and blits by depth.  bpp 0x20 ->
Blt8To32(pDest + ((nWidth>>2)*(arg4 - [frame+6]) - [frame+4] + arg3)
* 4, nWidth, dwFlags, 0xff) (exe 0x7aea21-0x7aea49); the resource is
released and m_pFrame cleared (the this+0xD0 write is the clear
witness in final_state).  Ours names arg3 nRefPointX / frame+4
nCenterX and arg4 nRefPointY / frame+6 nCenterY (FRAMEENTRY,
src/ChDataTypes.h) -- the same blob bytes feed the same terms on both
sides.  2026-12-29 set fix: the blob used to carry cy/cx at +8/+0xA
where nothing reads them (both sides read +4/+6, which stayed 0), so
the centre terms were dead inputs and a swapped-field read was
invisible; the fixture now plants cx at +4 and cy at +6.

Carve-outs (documented, undriven):
- bpp 0x10/0x18 arms: ours Blt8To16/Blt8To24 take CPoint&/CRect& by
  reference (map signatures ?Blt8To16@CVidCell@@QAEHPAGHABVCPoint@@
  ABVCRect@@I1@Z) instead of the exe's flattened computed dest -- the
  call site was restructured, so the 3-arg exe shape has no ours-side
  lane to compare.
- translucent (0x2), shadow (0x4 with TRANSLUCENT_SHADOWS_ON) and
  brightest (0x8) arms reach the sub_7D0950/sub_7D1190 family where
  ours passes an extra SurfaceExtent bound argument (ruling P4-10,
  docs/evidence/7D0950.md) -- a known intentional divergence, not a
  regression; the statics also have no ours map symbol to plant.
- the 0x200 arm is gated by DAT_009064f4, likewise unplanted.
- the corrupted-BAM arm (m_pFrame == 0 && GetFrame() == 0) asserts
  through the ret-by-value CString family (GetResRefStr/Concat/
  Destruct); stubbing the VC6 sret CString plumbing is out of scope
  for this case and the assert line itself is exercised by the 0x76e
  UtilAssert set.

Stub plan: Blt8To32 recorded thiscall 4 (the computed-dest lane proves
the centre-offset arithmetic matches both sides); CResCell::Release
recorded 0-arg (the call lane proves the release); UtilAssert cdecl
noreturn, all args masked (__LINE__/strings are per-image artifacts,
c7af060 pattern).  bpp is planted per side at g_pChitin+0x7ea; ours
resolves that slot as nested (cVideo, m_nBpp) and asserts equality
with the exe literal.

Sets cover: plain 32bpp blit, a second geometry (different dest
arithmetic), an unknown bpp (no blit, still releases and clears, ret
0), and the TRANSLUCENT|BRIGHTEST assert.  Expected EQUAL(state):
outside stack, only the m_pFrame clear is written.
"""

import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8
EXE_OFF_BPP = 0x7EA
EXE_OFF_FRAME = 0xD0
EXE_BLT8TO32 = 0x7CFBC0
EXE_RELEASE = 0x77F820
EXE_ASSERT = 0x780C00

CASE = {
    'name': 'CVidCell::Render',
    'short': 'c7ae5d0',
    'exe': 0x7AE5D0,
    'ours': ('map', '?Render@CVidCell@@UAEHPAGHHHIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'blt8to32_orig': EXE_BLT8TO32,
        'blt8to32_ours': ('map', '?Blt8To32@CVidCell@@QAEHPAIHIHABUSurfaceRange@1@@Z'),
        'release_orig': EXE_RELEASE,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'assert_orig': EXE_ASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# exe literals; ours resolved live and asserted equal
EXE_OFF_M_PFRAME = 0xD0

_BASE = dict(dest=0x1000, w=320, y=7, x=5, flags=0, ntrans=1,
             bpp=0x20, cy=3, cx=5, blt_ret=1)

SETS = {
    'base':       dict(_BASE),
    'dest-arith': dict(_BASE, w=640, x=13, y=29, cy=11, cx=9),
    'bpp-other':  dict(_BASE, bpp=0x8),
    'assert':     dict(_BASE, flags=0xA),
    # flip the Blt8To32 stub ret (drives Render's return through uVar4):
    # the ret lane must flip 1 -> 0 on both sides (--verbose)
    'blt-zero':   dict(_BASE, blt_ret=0),
}

_OFFS = {}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'm_pframe': layout.our_offsets(pdb, 'CVidCell')['m_pFrame'][0],
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
        }
        assert off['m_pframe'] == EXE_OFF_M_PFRAME, off['m_pframe']
        assert off['bpp'] == EXE_OFF_BPP, off['bpp']
    else:
        off = dict(m_pframe=EXE_OFF_M_PFRAME, bpp=EXE_OFF_BPP)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    off = _offs(side, pe)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    frame = blk_alloc(0x20)
    dest = blk_alloc(0x100)          # planted dest base, same both sides
    adest = blk_alloc(4)
    aw = blk_alloc(4)
    ay = blk_alloc(4)
    ax = blk_alloc(4)
    afl = blk_alloc(4)
    atr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pDest', adest, 4, 'val'),
                 ('nWidth', aw, 4, 'val'),
                 ('nY', ay, 4, 'val'),
                 ('nX', ax, 4, 'val'),
                 ('dwFlags', afl, 4, 'val'),
                 ('nTrans', atr, 4, 'val')])
    m.set_arg('pDest', 0, pack('<I', dest))
    m.set_arg('nWidth', 0, pack('<I', inp['w']))
    m.set_arg('nY', 0, pack('<I', inp['y']))
    m.set_arg('nX', 0, pack('<I', inp['x']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('nTrans', 0, pack('<I', inp['ntrans']))
    m.uc.mem_write(this + off['m_pframe'], pack('<I', frame))
    # CVidCell frame blob: +0/+2 cell w/h shorts; +4/+6 are the centre
    # shorts both sides subtract (exe: +6 from the pitch-scaled arg4
    # term, +4 from the arg3 term; ours: nCenterX@+4, nCenterY@+6).
    # +8 = FRAMEENTRY nOffset dword, left 0.
    m.uc.mem_write(frame, pack('<4H2h', 24, 16,
                               inp['cx'], inp['cy'], 0, 0))
    # g_pChitin -> chitin blob, bpp short at chitin+0x7ea (cVideo.m_nBpp)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['bpp'], pack('<h', inp['bpp']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # Blt8To32(pDest + arith, nWidth, dwFlags, 0xff): the computed-dest
    # lane is the proof the centre-offset arithmetic matches
    # (ours pops a fifth argument, the surface's bounds)
    stub('CVidCell::Blt8To32', addrs['blt8to32_' + side], 'thiscall',
         4, 16 if side == 'orig' else 20, default={'ret': inp['blt_ret']})
    # CResCell::Release() -- the call lane proves the resource released
    stub('CResCell::Release', addrs['release_' + side], 'thiscall',
         0, 0, default={'ret': 1})
    # __LINE__/__FILE__/#cond/text are per-image artifacts; both real
    # implementations never return -> terminated-compare EQUAL
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl',
         4, 0, arg_masks=[0, 0, 0, 0], noreturn=True)
    return m
