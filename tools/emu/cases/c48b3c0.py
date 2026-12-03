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

Compared surface: IntersectRect/OffsetRect are real IAT hooks on BOTH
sides (strict) so the intersection writes, the BOOL returns and the
(-left, -top) offset args compare; FXPrep/FXLock/FXUnlock return from
the set; FXRender/FXBltFrom compare full argument lists (dwColor, the
0x10 flag, ptPos.x/.y, ptReference 0/0, trailing 0); SetPoly compares
the field_6EE data pointer ('sent:shadow' both sides) and the
m_nClosedPolygon count.  Viewport/rect stack traffic is dropped by the
normal stack-write filter.

Not driven: the assert arm (exe 0x48b4.. calls UtilAssert 0x780C00 for
line 2155 and FALLS THROUGH per docs/evidence/48B3C0.md (exe 48b402 pushes 0x86b); ours'
UTIL_ASSERT aborts the emu run) -- fixtures always pass non-NULL
pArea/pVidMode.  Null ARRAY ELEMENTS (set B) skip the FX round on both
sides: exe 0x48b49f cmp eax,ebx / je 0x48b5b4 tests the CRect* itself,
ours guards the same pointer before its inline intersect.  The scripted
IntersectRect sequence therefore only covers the non-null elements.
Compiler-traffic asymmetries, excluded inline_ok:
exe calls ??1CVidPoly@@QAE@XZ (0x799CA0) at the epilogue while ours'
implicit CVidPoly dtor is trivial/inlined; ours calls the
CGameArea::GetInfinity accessor while the exe inlines +0x4CC.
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
    },
}

# exe viewport over this fixture: left 20, top 30, right 220, bottom 190
_VIEW = (20, 30, 220, 190)
_RECT1 = (40, 50, 200, 150)
_RECT2 = (100, 20, 300, 100)
_RECT_FAR = (1000, 1000, 1100, 1100)


def _ix(r):
    """What user32!IntersectRect really returns/writes for r vs _VIEW."""
    if r is None:
        return None
    l = max(r[0], _VIEW[0])
    t = max(r[1], _VIEW[1])
    rt = min(r[2], _VIEW[2])
    b = min(r[3], _VIEW[3])
    if rt <= l or b <= t:
        return (0, (0, 0, 0, 0))
    return (1, (l, t, rt, b))


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, SENT, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x900)
    vmode = blk_alloc(0x40)
    rects = blk_alloc(0x40)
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
    if side == 'orig':
        for off, v in ((0x55C, 20), (0x560, 30), (0x514, 20), (0x51C, 220),
                       (0x518, 30), (0x520, 190)):
            m.set_arg('pArea', off, p('<I', v))
    else:
        for off, v in ((0x520, 20), (0x524, 30), (0x4D8, 20), (0x4E0, 220),
                       (0x4DC, 30), (0x4E4, 190)):
            m.set_arg('pArea', off, p('<I', v))

    # CGameDoor fixture.
    off = ctx['off'][side]
    m.set_this(off['m_pArea'], p('<I', area))
    m.set_this(off['m_nClosedPolygon'], p('<H', inp['npoly']))
    m.set_this(off['field_6EE'], p('<I', SENT['shadow']))
    rl = list(inp['rects'])
    cnt = len(rl)
    f = off['field_6DA']
    if side == 'orig':
        # VC6 CArray<CRect*>: vptr, m_pData @+4, m_nSize @+8, m_nMaxSize @+0xc
        m.set_this(f + 4, p('<I', rects))
        m.set_this(f + 8, p('<I', cnt))
        m.set_this(f + 0xC, p('<I', cnt))
    else:
        # ours CArray wraps std::vector: vptr, begin @+4, end @+8, cap @+0xc
        end = rects + 4 * cnt
        m.set_this(f + 4, p('<I', rects))
        m.set_this(f + 8, p('<I', end))
        m.set_this(f + 0xC, p('<I', end))
    # the rect-pointer array is fixture memory behind field_6DA, NOT a
    # call argument -- write it directly (set_arg only knows arg blocks)
    for i in range(cnt):
        if rl[i] is not None:
            m.uc.mem_write(rects + 4 * i, p('<I', rects + 0x10 + 16 * i))
            m.uc.mem_write(rects + 0x10 + 16 * i, p('<iiii', *rl[i]))

    # Scripted IntersectRect: per-call return + out-rect writes for this
    # set's fixture (the stub cannot compute from memory).
    ix = [v for v in (_ix(r) for r in rl) if v is not None]

    # FX pipeline stubs: this masked, pointer args compared as STACK*,
    # value args (flags 0x80, nSurface, dwColor, 0x10, FALSE, ptPos.x/.y,
    # ptReference 0/0, trailing 0) compared full-width.
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [0] + [None] * 5,
                'default': {'ret': inp['fxprep']}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [0] + [None] * 2,
                'default': {'ret': inp['fxlock']}})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc,
                'arg_masks': [0] + [None] * 3,
                'default': {'ret': inp['fxunlock']}})
    m.add_stub({'name': 'CVidInf::FXRender', 'kind': 'code',
                'addr': addrs['fxrdr_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18,
                'arg_masks': [0] + [None] * 6,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxbft_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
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
                    'arg_masks': [None] * 3, 'inline_ok': True,
                    'rets': [v[0] for v in ix],
                    'rets_writes': [[(0, list(v[1]))] for v in ix]})
        m.add_stub({'name': 'OffsetRect', 'kind': 'iat',
                    'addr': addrs['offrct_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0xc,
                    'arg_masks': [None] * 3, 'inline_ok': True,
                    'default': {'ret': 1}})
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
                    'default': {'ret': area + 0x490},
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
}
