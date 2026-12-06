"""0x5CB260 CInfTileSet::RenderToPrimary -- differential emu case.

exe: thiscall, ret 0x1C; (pSurface, nTile, nStencilTile, &tileCode,
nDualTileCode BYTE, a6 int, dwFlags).  Builds rClip CRect(0,0,64,64)
(0x5CB26B/0x5CB26F) and dwNewFlags = ((dwFlags & 2) << 2) |
(dwFlags & 0x80000) | (dwFlags & 0x2000000) (0x5CB279-0x5CB2AB; the exe
masks the low byte first, but bit 1 lives in the low byte so ours'
plain `dwFlags & 2` is equivalent).  Switch on the nDualTileCode BYTE:

  0 (0x5CB2B9): SetRes(m_pResTiles[nTile]) 0x7B1770, SetTint
                0x7ACD60, SetAdd 0x7ACD50, dwNewFlags |= 0x20000
  1 (0x5CB32C): SetRes(m_pResTiles[nTile]), SetAdd, |= 0x10000
  2 (0x5CB368): SetRes(m_pResTiles[nTile]->m_pDualTileRes), SetTint,
                SetAdd, |= 0x20000
  4 (0x5CB3BB): SetRes(dual), SetAdd, |= 0x10000
  else (0x5CB415): UtilAssert(571, "Infinity.cpp", "FALSE", 0) 0x780C00

The dispatch differs in shape only: the exe compares the byte against
globals 0x851930/31/32 (=1/2/4, with 0 falling straight into case 0)
while ours jump-tables 0..4; identical semantics for every byte value.

Then nStencilTile == -1 -> CVidTile::Render(pSurface, 0, 0, rClip,
flags) 0x7B1780; else Render(pSurface, 0, 0, m_pResTiles[nStencilTile],
rClip, flags) 0x7B1B30.  Both paths reach the
CVisibilityMap::BltFogOWar(pSurface, &tileCode) tail 0x551FF0 and
return 1.

The exe continues after the assert with a VC6 dead fallback tail:
SetRes(m_pResTiles[nTile]) / SetAdd / the dual-tile Render 0x7B1F70
with the tile's dual resource and BYTE(a6), then BltFogOWar
(0x5CB42B-0x5CB474).  Note 0x5CB431 `mov 0x34(%esp),%ebp` reads nTile
because esp is still shifted by the four assert args; a6 is re-read at
0x5CB459 after the callee-popped calls -- our port (CInfinity.cpp
:310-312) matches.  Ours' UtilAssert is __declspec(noreturn)
(src/CUtil.h), so cl eliminates the tail (int3/jump-table bytes at
0x662CBE+): the stub is 'noreturn' on both sides, the run ends at the
call and the compared surface is the assert termination.  (Established
treatment -- c595eb0 and 60 further cases stub UtilAssert the same
way.)

Layout: CInfTileSet has no vptr and identical offsets on both sides
(m_rgbAddColor +0x0, m_rgbTintColor +0x4, m_cVidTile +0x8, m_pResTiles
+0xB4 with three slots to 0xC0 -- literal offsets, no field map).
CResInfTile's m_pDualTileRes: exe +0x6C (frozen listing literal), ours
resolved LIVE from the build PDB (the landing literal +0x80 drifted
when the main CRes-base layout move shrank the base -- ours now sits
at +0x6C too; see the regression note in build()).  a6 stays
<= 0xFF in every set: it is a BYTE parameter, ours pushes the movzx'd
byte while the exe pushes the raw dword, and the stub compares the
full slot.
"""

CASE = {
    'name': 'CInfTileSet::RenderToPrimary',
    'short': 'InfTileSet::R2P',
    'exe': 0x5CB260,
    'ours': ('map',
             '?RenderToPrimary@CInfTileSet@@QAEHPAVIDirectDrawSurface@@'
             'HHABUTILE_CODE@@EHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'setr_orig': 0x7B1770,
        'setr_ours': ('map', '?SetRes@CVidTile@@QAEXPAVCResTile@@@Z'),
        'tint_orig': 0x7ACD60,
        'tint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'sadd_orig': 0x7ACD50,
        'sadd_ours': ('map', '?SetAddColor@CVidImage@@QAEXI@Z'),
        'rend5_orig': 0x7B1780,
        'rend5_ours': ('map',
                       '?Render@CVidTile@@QAEHPAVIDirectDrawSurface@@'
                       'HHABVCRect@@I@Z'),
        'rend6_orig': 0x7B1B30,
        'rend6_ours': ('map',
                       '?Render@CVidTile@@QAEHPAVIDirectDrawSurface@@'
                       'HHPAVCResTile@@ABVCRect@@I@Z'),
        'rend7_orig': 0x7B1F70,
        'rend7_ours': ('map',
                       '?Render@CVidTile@@QAEHPAVIDirectDrawSurface@@'
                       'HHABVCRect@@PAVCResTile@@EI@Z'),
        'blt_orig': 0x551FF0,
        'blt_ours': ('map',
                     '?BltFogOWar@CVisibilityMap@@SAXPAVIDirectDrawSurface'
                     '@@ABUTILE_CODE@@@Z'),
        'uasrt_orig': 0x780C00,
        'uasrt_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    psurf = blk_alloc(4)
    tcod = blk_alloc(4)
    nt = blk_alloc(4)
    ns = blk_alloc(4)
    nd = blk_alloc(4)
    na = blk_alloc(4)
    nf = blk_alloc(4)
    tiles = blk_alloc(0x10)
    t = [blk_alloc(0x90) for _ in range(3)]
    dual = blk_alloc(0x90)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == exe stack order (start() pushes element 0
                # to [ESP+4]): pSurface, nTile, nStencilTile, &tileCode,
                # nDualTileCode, a6, dwFlags
                [('psurf', psurf, 4, 'ref'),
                 ('nTile', nt, 4, 'val'),
                 ('nStencilTile', ns, 4, 'val'),
                 ('tcod', tcod, 4, 'ref'),
                 ('nDualTileCode', nd, 4, 'val'),
                 ('a6', na, 4, 'val'),
                 ('dwFlags', nf, 4, 'val')])
    m.set_arg('tcod', 0, p('<I', 0x11223344))
    m.set_arg('nTile', 0, p('<i', inp['tile']))
    m.set_arg('nStencilTile', 0, p('<i', inp['stencil']))
    m.set_arg('nDualTileCode', 0, p('<I', inp['dual']))
    m.set_arg('a6', 0, p('<i', inp['a6']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))

    # this fixture: identical literal offsets on both sides (no vptr).
    # addColor/tint are read by the stub-compared pushes and pin which
    # member each arm passes; m_cVidTile (+8) is never dereferenced.
    m.set_this(0x00, p('<I', 0x00FF00FF))
    m.set_this(0x04, p('<I', 0x12345678))
    m.set_this(0xB4, p('<I', tiles))
    for i in range(3):
        m.uc.mem_write(tiles + 4 * i, p('<I', t[i]))
    # CResInfTile::m_pDualTileRes: exe +0x6C (frozen listing literal);
    # ours resolves LIVE from the build PDB -- the landing literal 0x80
    # drifted when the main CRes-base layout move shrank the base (the
    # c509730 rot pattern), so the seed landed at +0x80 while ours'
    # compiled dual arms read +0x6C and found NULL, passing 0 to SetRes
    # in exactly the four dual-tile sets.
    if side == 'orig':
        dual_at = 0x6C
    else:
        import layout
        dual_at = layout.our_offsets(
            Path(pe.path).with_suffix('.pdb'),
            'CResInfTile')['m_pDualTileRes'][0]
    for b in t:
        m.uc.mem_write(b + dual_at, p('<I', dual))

    # SetRes/SetTint/SetAddColor: thiscall void, this masked, the color
    # value compared full-width.
    m.add_stub({'name': 'CVidTile::SetRes', 'kind': 'code',
                'addr': addrs['setr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['tint_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidImage::SetAddColor', 'kind': 'code',
                'addr': addrs['sadd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    for nm, key, nargs in (('CVidTile::Render/5', 'rend5', 5),
                           ('CVidTile::Render/6', 'rend6', 6),
                           ('CVidTile::Render/7', 'rend7', 7)):
        m.add_stub({'name': nm, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'thiscall',
                    'nargs': nargs, 'pop': 4 * nargs,
                    'arg_masks': [0] + [None] * nargs,
                    'default': {'ret': 1}})
    m.add_stub({'name': 'CVisibilityMap::BltFogOWar', 'kind': 'code',
                'addr': addrs['blt_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    # noreturn: the real 0x780C00 sprintfs and halts the process; the
    # exe's post-assert fallback tail (0x5CB42B-0x5CB474) is VC6 dead
    # code and ours' __declspec(noreturn) call emits int3 there, so the
    # run ends at the call on both sides.  Line + literal pointers are
    # masked (ours asserts CInfinity.cpp:309 vs exe Infinity.cpp:571,
    # image-local literal drift); the trailing 0 text arg compares.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['uasrt_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # case 0: SetRes + SetTint + SetAdd, |0x20000 (flags arg 0x20000);
    # plain 5-arg Render when no stencil
    'A-code0-nostencil': dict(tile=0, stencil=-1, dual=0, a6=7, flags=0),
    # flags 2 -> 2<<2 = 8: 6-arg stencil Render, flags 0x20008
    'B-code0-stencil': dict(tile=1, stencil=2, dual=0, a6=7, flags=2),
    # 0x80000 passthrough bit: flags 0x80000|0x20000 = 0xA0000
    'C-code0-flip': dict(tile=1, stencil=1, dual=0, a6=7, flags=0x80000),
    # case 1: SetRes + SetAdd only (no tint), |0x10000
    'D-code1-nostencil': dict(tile=2, stencil=-1, dual=1, a6=7, flags=0),
    'E-code1-stencil': dict(tile=2, stencil=0, dual=1, a6=7, flags=2),
    # case 2: SetRes(DUAL res) + tint + add; the stencil Render passes
    # tiles[nStencil] -- exe reads the dual ptr at +0x6C, ours at +0x80
    'F-code2-stencil': dict(tile=1, stencil=1, dual=2, a6=7, flags=0),
    'G-code2-nostencil': dict(tile=0, stencil=-1, dual=2, a6=7, flags=0),
    # case 4: SetRes(dual) + add only, |0x10000
    'H-code4-stencil': dict(tile=2, stencil=2, dual=4, a6=7, flags=0),
    'I-code4-nostencil': dict(tile=0, stencil=-1, dual=4, a6=7,
                              flags=0x2000000),
    # all three flag transform bits at once: 8|0x80000|0x2000000|0x20000
    # = 0x20A0008
    'J-flags-all': dict(tile=0, stencil=2, dual=0, a6=7, flags=0x2080002),
    # default arm: UtilAssert terminates both sides (see above)
    'K-default-code3': dict(tile=0, stencil=-1, dual=3, a6=2, flags=0),
    'L-default-code255': dict(tile=1, stencil=-1, dual=0xFF, a6=2, flags=2),
}
