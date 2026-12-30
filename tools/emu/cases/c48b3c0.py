"""0x48B3C0 CGameDoor::FillClosedPoly -- differential emu case.

exe: thiscall, ret 0x10; this=CGameDoor; (pArea @+0x04 ret-slot at +0x00,
pVidMode, nSurface, dwColor on the stack).  Reads the viewport from
this->m_pArea (exe CInfinity embeds at area+0x4CC: nCurrentX 0x55C,
nCurrentY 0x560, rViewPort 0x514/0x518/0x51C/0x520; ours embeds at
+0x490: 0x520/0x524/0x4D8/0x4DC/0x4E0/0x4E4 -- identical inf-relative
values).  Walks field_6DA (CArray<CRect*>), intersects each rect with
the viewport, and on a non-empty intersection runs the FX pipeline
FXPrep -> FXLock -> CVidInf::FXRender -> FXUnlock -> FXBltFrom with the
CVidPoly built from field_6EE/m_nClosedPolygon.

Read side by side again for Task 260 (exe 0x48B3C0..0x48B5F5 vs
src/CGameDoor.cpp:1085 and ours' listing): no code difference -- same
slot reuse (exe rViewPort S+0x40, ptPos S+0x18, ptReference S+0x20,
rFx S+0x30, rClip S+0x60, cPoly S+0x70, rIntersect S+0x50; ours
ebp-0x58 / -0x34 / -0x3C / -0x14 / -0x24 / -0x70 / -0x14), same
skip conditions (FXPrep, FXLock, FXUnlock false -> next element), a
signed loop bound.

What the old sets could not see: every CRect/CPoint ARGUMENT of the
FX calls was the pointer token 'STACK*' -- the rect CONTENTS (the
offset rFx, the unoffset rClip handed to the renderer, the clip
rectangle passed to FXPrep/FXLock/FXBltFrom) were never compared, and
the exe's IntersectRect answers were scripted from a hard-coded
viewport while its OffsetRect stub wrote nothing.  Now:

  IntersectRect/OffsetRect (exe IAT)  Python actions with the real
      user32 semantics, computed from the rects the exe actually
      passes (empty -> {0,0,0,0} + FALSE; OffsetRect adds and writes);
      ours' compat shims run real.  Both inline_ok one-sided.
  viewport   per set: cx/cy = nCurrentX/Y, rvp = the stored
      rViewPort (left, top, right, bottom); both sides get identical
      values at their own CInfinity offsets.
  FXPrep/FXLock/FXRender/FXUnlock/FXBltFrom  record the receiver, the
      rect and point CONTENTS of their pointer arguments ('rect:' /
      'pt:', signed) and the value arguments full-width.
  UtilAssert  the assert arm runs too (noreturn stubs on both sides):
      the line number, the file name and the text pointer are masked
      (per-image literals / source lines), the EXPRESSION text is
      compared ('cstr:').

Sets (15): A empty list; B NULL first element then a good one; C rect
off-screen; D/E/F FXPrep/FXLock/FXUnlock false; G one good rect
(40,50,200,150) -> rFx (0,0,160,100), rClip unchanged, ptPos (40,50);
H two good rects (second loop round: 100,20,300,100 -> rFx
(0,0,120,70), ptPos (100,30)); I clipped at the top/left
(-50,-50,100,60) -> rClip (20,30,100,60), rFx (0,0,80,30); J a viewport
at a negative origin (cx -100, cy -200, rViewPort 0,0,800,600) ->
OffsetRect args 0x64/0xc8, rClip (-100,-200,0,0); K the rect == the
viewport; L two rects only touching an edge (empty by <=: no pipeline
call at all); M NULL, off-screen, good, NULL, good with FXLock
answering 1 then 0 (fxlock_rets = per-call answers -> the fifth
element stops after FXLock); N/O the assert arm (NULL pVidMode; NULL
pInfinity: the exe through pArea = -0x4CC, ours through its
GetInfinity stub).

Fixture facts: the rect array block is sized 0x20 + 16 per element --
the old fixed 0x40 let the fifth rect of a set run into the nsurf and
dwColor blocks (both sides read dwColor 0x28 = that rect's left, still
EQUAL); the slot one PAST m_nSize points at a valid rect (capacity >
size) so that a loop bound off by one is seen.

One-sided flips of ours, each caught: add->sub on the rFx left 0x584622
(10 DIFF) and top 0x584627 (10); ptPos as FXPrep's reference point
0x584638 (10); rClip instead of rFx into FXPrep 0x584647 (10), into
FXRender 0x584673 (8), into FXBltFrom 0x5846a6 (7); je->jne on the
all-zero skip 0x58460e (3) and on FXPrep's result 0x584652 (10); the
neg of the viewport origin removed 0x584619 (10); jl->jle loop bound
0x5846c2 (12: the past-the-end rect is rendered).
"""

CASE = {
    'name': 'CGameDoor::FillClosedPoly',
    'short': 'FillClosedPoly',
    'exe': 0x48B3C0,
    'ours': ('map', '?FillClosedPoly@CGameDoor@@UAEXPAVCGameArea@@PAVCVidMode@@HI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameDoor',
    'this_size': 0x800,
    'members': ('m_pArea', 'field_6DA', 'field_6EE', 'm_nClosedPolygon'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxunl_orig': 0x5CE930,
        'fxunl_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxbft_orig': 0x5CE0A0,
        'fxbft_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'fxrdr_orig': 0x79D680,
        'fxrdr_ours': ('map', '?FXRender@CVidInf@@QAEHPAVCVidPoly@@ABVCRect@@IIABVCPoint@@H@Z'),
        'cvctor_orig': 0x7C0DB0,
        'cvctor_ours': ('map', '??0CVidPoly@@QAE@XZ'),
        'cvsetp_orig': 0x7C18B0,
        'cvsetp_ours': ('map', '?SetPoly@CVidPoly@@QAEXPAGG@Z'),
        # exe-only epilogue dtor call (ours' implicit dtor inlines away)
        'dtor_orig': 0x799CA0,
        # ours-only accessor (exe inlines +0x4CC)
        'ginf_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
        # exe IAT slots; ours uses the compat inline shims
        # (compat/win_types.h:374 OffsetRect, :392 IntersectRect -- same
        # semantics as the real APIs: empty -> {0,0,0,0}+FALSE)
        'ixrct_orig': 0x8474D0,
        'offrct_orig': 0x8474C8,
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# exe viewport over this fixture: left 20, top 30, right 220, bottom 190
_VIEW = (20, 30, 220, 190)
_RECT1 = (40, 50, 200, 150)
_RECT2 = (100, 20, 300, 100)
_RECT_FAR = (1000, 1000, 1100, 1100)


import struct


def _si(v):
    return v - 0x100000000 if v & 0x80000000 else v


def _rect_at(m, ptr):
    return struct.unpack('<iiii', m.uc.mem_read(ptr, 16))


def _rect_tok(m, ptr):
    return 'rect:(%d,%d,%d,%d)' % _rect_at(m, ptr)


def _pt_tok(m, ptr):
    return 'pt:(%d,%d)' % struct.unpack('<ii', m.uc.mem_read(ptr, 8))


def _ix_api(m, raw):
    """user32!IntersectRect(lprcDst, lprcSrc1, lprcSrc2) for real."""
    a, b = _rect_at(m, raw[1]), _rect_at(m, raw[2])
    l, t = max(a[0], b[0]), max(a[1], b[1])
    r, bt = min(a[2], b[2]), min(a[3], b[3])
    if r <= l or bt <= t:
        m.uc.mem_write(raw[0], struct.pack('<iiii', 0, 0, 0, 0))
        return 0, None
    m.uc.mem_write(raw[0], struct.pack('<iiii', l, t, r, bt))
    return 1, None


def _off_api(m, raw):
    """user32!OffsetRect(lprc, dx, dy) for real."""
    d = _rect_at(m, raw[0])
    dx, dy = _si(raw[1]), _si(raw[2])
    d2 = (d[0] + dx, d[1] + dy, d[2] + dx, d[3] + dy)
    m.uc.mem_write(raw[0], struct.pack('<iiii', *d2))
    return 0 if (d2[2] <= d2[0] or d2[3] <= d2[1]) else 1, None


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, SENT, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x900)
    vmode = blk_alloc(0x40)
    # pointer slots (0x20 = room for 8) + one CRect per element (a NULL
    # element keeps its slot): a 5-element set had its last rect run
    # into the nsurf/dcolor blocks when this was a fixed 0x40.
    rects = blk_alloc(0x20 + 16 * max(len(inp['rects']), 1))
    sent = blk_alloc(16)          # the rect one slot PAST m_nSize
    nsurf = blk_alloc(4)
    dcolor = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pArea', area, 0x900, 'ref'),
                 ('vmode', vmode, 0x40, 'ref'),
                 ('nsurf', nsurf, 4, 'val'),
                 ('dcolor', dcolor, 4, 'val')])
    m.set_arg('nsurf', 0, p('<I', 1))
    m.set_arg('dcolor', 0, p('<I', 0xFF00FF00))

    # CGameArea fixture - identical VALUES, per-side offsets (exe embeds
    # CInfinity at +0x4CC, ours at +0x490).
    cx, cy = inp.get('cx', 20), inp.get('cy', 30)
    rvp = inp.get('rvp', (20, 30, 220, 190))     # stored rViewPort
    vals = (cx, cy, rvp[0], rvp[2], rvp[1], rvp[3])
    if side == 'orig':
        offs = (0x55C, 0x560, 0x514, 0x51C, 0x518, 0x520)
    else:
        offs = (0x520, 0x524, 0x4D8, 0x4E0, 0x4DC, 0x4E4)
    for off, v in zip(offs, vals):
        m.set_arg('pArea', off, p('<i', v))

    # The assert-arm sets hand in a NULL pVidMode, or make pInfinity
    # NULL: ours through its accessor stub (below), the exe through
    # pArea = -0x4CC (its inlined pArea+0x4CC).  Only the PUSHED value
    # changes (after every set_arg -- they write through it);
    # block_init keeps the snapshot of the real block.
    def _arg(n, a):
        if n == 'vmode' and inp.get('null_vmode'):
            return 0
        if n == 'pArea' and inp.get('null_infinity'):
            return 0xFFFFFB34
        return a
    m.arg_blocks = [(n, _arg(n, a), sz, k)
                    for n, a, sz, k in m.arg_blocks]

    # CGameDoor fixture.
    off = ctx['off'][side]
    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_nClosedPolygon'], p('<H', inp['npoly']))
    m.set_this(off['field_6EE'], p('<I', SENT['shadow']))
    rl = list(inp['rects'])
    cnt = len(rl)
    f = off['field_6DA']
    # Both sides share the exe's MFC CArray<CRect*> shape now that ours'
    # CArray was laid out to match (compat/mfc_array.h): {vptr, m_pData @+4,
    # m_nSize @+8, m_nMaxSize @+0xc, m_nGrowBy}. m_nSize is a COUNT on both.
    m.set_this(f + 4, p('<I', rects))
    m.set_this(f + 8, p('<I', cnt))
    m.set_this(f + 0xC, p('<I', cnt))
    # the rect-pointer array is fixture memory behind field_6DA, NOT a
    # call argument -- write it directly (set_arg only knows arg blocks)
    for i in range(cnt):
        if rl[i] is not None:
            m.uc.mem_write(rects + 4 * i, p('<I', rects + 0x20 + 16 * i))
            m.uc.mem_write(rects + 0x20 + 16 * i, p('<iiii', *rl[i]))
    # capacity > size: the slot one PAST m_nSize points at a valid
    # on-screen rect.  A loop bound off by one (i <= n) would render it.
    m.uc.mem_write(sent, p('<iiii', *_RECT2))
    m.uc.mem_write(rects + 4 * cnt, p('<I', sent))

    # FX pipeline stubs: the receiver, the CONTENTS of the rect / point
    # arguments ('rect:' / 'pt:', signed) and the value arguments
    # (flags 0x80, nSurface, dwColor, 0x10, FALSE, 0) full-width.
    def fxprep(m, raw):
        return inp['fxprep'], ['inf', _rect_tok(m, raw[1]),
                               '%#x' % raw[2], '%#x' % raw[3],
                               _pt_tok(m, raw[4]), _pt_tok(m, raw[5])]

    lk = list(inp.get('fxlock_rets', []))        # per-call FXLock answers

    def fxlock(m, raw):
        i = len([c for c in m.calls if c[0] == 'CInfinity::FXLock']) \
            if lk else 0
        ret = lk[i] if i < len(lk) else inp['fxlock']
        return ret, ['inf', _rect_tok(m, raw[1]), '%#x' % raw[2]]

    def fxrender(m, raw):
        return 1, ['inf', m._norm(raw[1]), _rect_tok(m, raw[2]),
                   '%#x' % raw[3], '%#x' % raw[4], _pt_tok(m, raw[5]),
                   '%#x' % raw[6]]

    def fxunlock(m, raw):
        return inp['fxunlock'], ['inf', '%#x' % raw[1],
                                 m._norm(raw[2]), _pt_tok(m, raw[3])]

    def fxblt(m, raw):
        return 0, (['inf', '%#x' % raw[1], _rect_tok(m, raw[2])]
                   + ['%d' % _si(v) for v in raw[3:7]] + ['%x' % raw[7]])

    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'action': fxprep})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'action': fxlock})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc,
                'action': fxunlock})
    m.add_stub({'name': 'CVidInf::FXRender', 'kind': 'code',
                'addr': addrs['fxrdr_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18,
                'action': fxrender})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxbft_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'action': fxblt})
    # the assert arm: CUtil::UtilAssert(line, file, expr, text) never
    # returns.  Line number, file name and the NULL text are per-image
    # (source lines differ: exe 2155, ours 1091); the expression text
    # is the claim.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, 0],
                'arg_cstr': [False, False, True, False]})
    m.add_stub({'name': 'CVidPoly::CVidPoly', 'kind': 'code',
                'addr': addrs['cvctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'ret': 'ecx'})
    m.add_stub({'name': 'CVidPoly::SetPoly', 'kind': 'code',
                'addr': addrs['cvsetp_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0] + [None] * 2,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe calls the rect APIs through the IAT; ours inlines the
        # compat shims -- feed the exe the exact API semantics and
        # exclude the call (ours' inline cmov arithmetic must then
        # produce the same pipeline through the compared FX args)
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['ixrct_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0xc,
                    'inline_ok': True, 'action': _ix_api})
        m.add_stub({'name': 'OffsetRect', 'kind': 'iat',
                    'addr': addrs['offrct_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0xc,
                    'inline_ok': True, 'action': _off_api})
        # exe calls the CVidPoly dtor out of line; ours' implicit dtor
        # is trivial -- exclude the call, its stack writes drop anyway
        m.add_stub({'name': 'CVidPoly::~CVidPoly', 'kind': 'code',
                    'addr': addrs['dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True})
    else:
        # ours goes through the accessor; exe inlines area+0x4CC
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['ginf_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0 if inp.get('null_infinity')
                                else area + 0x490},
                    'inline_ok': True})
    return m


SETS = {
    'A-empty': dict(rects=[], npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'B-null-first': dict(rects=[None, _RECT1], npoly=3,
                         fxprep=1, fxlock=1, fxunlock=1),
    'C-offscreen': dict(rects=[_RECT_FAR], npoly=3,
                        fxprep=1, fxlock=1, fxunlock=1),
    'D-fxprep-false': dict(rects=[_RECT1], npoly=3,
                           fxprep=0, fxlock=1, fxunlock=1),
    'E-fxlock-false': dict(rects=[_RECT1], npoly=3,
                           fxprep=1, fxlock=0, fxunlock=1),
    'F-fxunlock-false': dict(rects=[_RECT1], npoly=3,
                             fxprep=1, fxlock=1, fxunlock=0),
    'G-happy': dict(rects=[_RECT1], npoly=3,
                    fxprep=1, fxlock=1, fxunlock=1),
    'H-two-good': dict(rects=[_RECT1, _RECT2], npoly=3,
                       fxprep=1, fxlock=1, fxunlock=1),
    # rFx content lanes: clipped on the top/left, negative coordinates
    # (a viewport at a negative origin), the rect == viewport, rects only
    # touching an edge (empty by <=), and NULL elements between two good
    # ones whose second FXLock fails (fxlock_rets = per-call answers).
    'I-clip-top-left': dict(rects=[(-50, -50, 100, 60)], npoly=3,
                            fxprep=1, fxlock=1, fxunlock=1),
    'J-negative-origin': dict(rects=[(-150, -300, 0, 0)], npoly=3,
                              cx=-100, cy=-200, rvp=(0, 0, 800, 600),
                              fxprep=1, fxlock=1, fxunlock=1),
    'K-exact-viewport': dict(rects=[(20, 30, 220, 190)], npoly=3,
                             fxprep=1, fxlock=1, fxunlock=1),
    'L-touching-edge': dict(rects=[(220, 30, 300, 100), (40, 190, 200, 250)],
                            npoly=3, fxprep=1, fxlock=1, fxunlock=1),
    'M-null-mixed': dict(rects=[None, _RECT_FAR, _RECT2, None, _RECT1],
                         npoly=5, fxprep=1, fxlock=1, fxunlock=1,
                         fxlock_rets=[1, 0]),
    # the assert arm (UTIL_ASSERT(pInfinity != NULL && pVidMode != NULL))
    'N-assert-null-vmode': dict(rects=[_RECT1], npoly=3, null_vmode=True,
                                fxprep=1, fxlock=1, fxunlock=1),
    'O-assert-null-infinity': dict(rects=[_RECT1], npoly=3,
                                   null_infinity=True,
                                   fxprep=1, fxlock=1, fxunlock=1),
}
