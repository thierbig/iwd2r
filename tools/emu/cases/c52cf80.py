"""0x52CF80 CProjectileExploding::Render(CGameArea*, CVidMode*, int).

Projectile draw path: virtual flags fetch (+0x80 vtable slot, exe 0x52d0..,
ours 6df26e `call *0x80(%eax)` -- same slot), IsTileVisible cull over
((y/B1)*WORD[area+0x866] + x/B2) movsx'd (exe B1/B2 globals 0x84edd7/
0x84edd6 == ours immediates 0x20/0x20, verified identical static bytes),
CSearchBitmap::GetMobileCost(x/C0, y/C1, &terrain, &out) with C0/C1/cmp
statics identical both sides, three conditional flag ORs ([+0x1c6]->0x200,
[+0x1be]->0x10000, [+0x3d4 exe/+0x3f8 ours m_bExplodeCell2Active]->0x4;
exe branch-ORs vs ours cmove chains -- same semantics, compiler traffic),
CalculateFxRect(&rFx, &ptRef, NULL), then the intersect gate.

Chitin seam: both sides read [g_pChitin]+0x91c (exe ds:0x8cf6dc, ours
0xec9240 ?g_pChitin@@3PAVCChitin@@A; ours listing 6df3b7/6df45c) -- the
+0x91c displacement is verified in BOTH listings, planted with the same
deterministic blob (zeroed -> offset mode; inp 'is3d' plants 1 to steer
the 3d arm) per side through uc.mem_write (c52d430 seam precedent).

Stubbing: every callee is stubbed BOTH sides at exe literal VA /
('map', mangled) real bodies (ours reaches them through ILT thunks:
6df2b2 -> IsTileVisible 0x84a400, 6df2fa -> GetMobileCost 0x7cfd30).
Stack-pointer and exe->ours shifted-field args are masked (0); value
args stay unmasked and carry the teeth: tile math, division results,
flag OR sums, GetTintColor ret -> SetTintColor arg, planted GetMobileCost
out-rect and CalculateFxRect rFx/ptRef rets_writes, base Render's
passthrough (0x11 area / 0x22 mode / 0x33 int).  IntersectRect is
exe-only (USER32 via IAT 0x8474d0, confirmed import entry), inline_ok:
ours inlines the intersection stores (compat win_types.h computes into
a local first, alias-safe for the exe's dst==src2 rView overlap).
rView is planted NONEMPTY on both sides at verified identical offsets
-- exe [area+0x514/518/51C/520] rViewPort l/t/r/b and [area+0x55C/560]
nCurrentX/Y == ours CGameArea.h 0x4CC m_cInfinity + CInfinity.h
rViewPort 0x48/4C/50/54, nCurrentX 0x90, nCurrentY 0x94 -- huge
(+-0x20000000) so the intersection is nonempty for any bounded
rBounds: stub ret 1 == ours inline TRUE, both sides proceed into the
render tail (tint select, MIRROR ORs, FXPrep/FXLock/SetTintColor/
FXRender x2/FXRenderClippingPolys/FXUnlock/FXBltFrom -- every callee
already stubbed, value args unmasked = tail teeth).  The cull WORD
[area+0x866] stays 0.
"""

import struct

CASE = {
    'name': 'CProjectileExploding::Render',
    'short': 'ProjExploding::Render',
    'exe': 0x52CF80,
    'ours': 'CProjectileExploding::Render',
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
    # world.py search()/settle() read table['size'] (immediates/leaders) and
    # table['object'] (this placement) unconditionally -- 1200 = rows.tsv byte
    # count for 0x52CF80, object mirrors this_class.
    'size': 1200,
    'object': 'CProjectileExploding',
    'this_size': 0x420,
    'members': ('m_pos', 'm_posZ', 'm_pArea', 'm_terrainTable',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1DA',
                'm_nState', 'm_bExplodeCell1Active', 'm_explodeCell1',
                'm_bExplodeCell2Active', 'm_explodeCell2'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'brender_orig': 0x52B190,
              'brender_ours': ('map', '?Render@CProjectileBAM@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
              'calcfx_orig': 0x52B6B0,
              'calcfx_ours': ('map', '?CalculateFxRect@CProjectileBAM@@QAEXAAVCRect@@AAVCPoint@@PAVCVidCell@@@Z'),
              'itv_orig': 0x553C00,
              'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
              'gmc_orig': 0x547D30,
              'gmc_ours': ('map', '?GetMobileCost@CSearchBitmap@@QAEEABVCPoint@@PBEEH@Z'),
              'gho_orig': 0x470D80,
              'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
              'gtc_orig': 0x470F10,
              'gtc_ours': ('map', '?GetTintColor@CGameArea@@QAEIABVCPoint@@E@Z'),
              'fxprep_orig': 0x5CE130,
              'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
              'fxlock_orig': 0x5CE1F0,
              'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
              'fxrender_orig': 0x5CE280,
              'fxrender_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
              'settint_orig': 0x7ACD60,
              'settint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
              'fxrcp_orig': 0x5CE350,
              'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
              'fxunlock_orig': 0x5CE930,
              'fxunlock_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
              'fxblt_orig': 0x5CE0A0,
              'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              # world.py --one/--seeds resolve extra['base_*'] unconditionally
              # (search() demands chitin_ours+base_ours to keep a hand-written
              # case); exe g_pChitin 0x8CF6D8 is NOT read by 0x52CF80 -- the
              # read seam above is g_pBaldurChitin 0x8CF6DC +0x91c -- so the
              # base_* pair just mirrors the generated-case convention.
              'base_orig': 0x8CF6D8,
              'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'isect_orig': 0x8474D0},   # exe IAT: USER32!IntersectRect
    'returns': 'void',
}

FLAG_BASE = 0x400
V_FLAGS = 0x100                     # fake-vtable slot target (STUB_PAGE + V_FLAGS)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x420)
    area = blk_alloc(0x900)             # cull WORD [area+0x866] stays 0;
                                        # rView planted just below
    mode = blk_alloc(0x40)
    terr = blk_alloc(0x40)
    out = blk_alloc(16)                 # GetMobileCost out rect (CPoint 2d + pad)
    chit = blk_alloc(0xA00)             # zeroed -> [chitin+0x91c] == 0 both sides
    i3 = blk_alloc(4)
    vt = blk_alloc(0x100)               # fake vtable, slot +0x80 -> flags fetch
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x420,
                [('area', area, 0x900, 'ref'), ('mode', mode, 0x40, 'ref'),
                 ('int3', i3, 4, 'val')])
    m.set_arg('int3', 0, struct.pack('<i', inp['int3']))

    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posz']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_terrainTable'], struct.pack('<I', terr))
    m.set_this(off['field_1BE'], struct.pack('<I', inp['f1be']))
    m.set_this(off['field_1C2'], struct.pack('<I', inp['f1c2']))
    m.set_this(off['field_1C6'], struct.pack('<I', inp['f1c6']))
    m.set_this(off['field_1DA'], struct.pack('<H', inp['f1da'] & 0xFFFF))
    m.set_this(off['m_nState'], struct.pack('<I', inp['state']))
    m.set_this(off['m_bExplodeCell1Active'], struct.pack('<I', inp['c1act']))
    m.set_this(off['m_explodeCell1'], struct.pack('<ii', inp['cell1x'], inp['cell1y']))
    m.set_this(off['m_bExplodeCell2Active'], struct.pack('<I', inp['c2act']))
    m.set_this(off['m_explodeCell2'], struct.pack('<ii', inp['cell2x'], inp['cell2y']))
    m.set_this(0, struct.pack('<I', vt))            # vptr -> fake vtable
    m.uc.mem_write(vt + 0x80, struct.pack('<I', STUB_PAGE + V_FLAGS))
    # chitin global slot -> deterministic zeroed blob (both listings +0x91c)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    # [chitin]+0x91c == m_bIs3dAccelerated (both listings read it in the
    # exploding z-conditions); plant 1 to steer the 3d-accelerated arm.
    # 4 bytes of 0/1 so byte- and dword-width reads both see the same value.
    if inp['is3d']:
        m.uc.mem_write(chit + 0x91c, struct.pack('<i', 1))
    # planted rView, both sides at the same raw area offsets (headers
    # verified, see docstring): rViewPort l/t/r/b then nCurrentX/Y.  Huge
    # rect -> intersection with any bounded rBounds is nonempty, so both
    # sides pass the gate and the whole render tail runs.
    m.uc.mem_write(area + 0x514,
                   struct.pack('<iiii', 0, 0, 0x40000000, 0x40000000))
    m.uc.mem_write(area + 0x55C,
                   struct.pack('<ii', -0x20000000, -0x20000000))

    # virtual flags fetch at vtable slot +0x80 (same slot both sides)
    # NOTE: action-less stubs take EAX from spec['default']['ret'] (the
    # action-chain else, machine.py) -- a bare 'ret' key is dead.
    m.add_stub({'name': 'VT+0x80 GetRenderFlags', 'kind': 'code',
                'addr': STUB_PAGE + V_FLAGS, 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'default': {'ret': FLAG_BASE}})
    m.add_stub({'name': 'CProjectileBAM::Render', 'kind': 'code',
                'addr': addrs['brender_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12})
    m.add_stub({'name': 'CProjectileBAM::CalculateFxRect', 'kind': 'code',
                'addr': addrs['calcfx_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, 0, 0, None],
                'rets_writes': [[(0, [8, 12, 200, 150]), (1, [100, 75])]]})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': inp.get('vis', 1)}})
    m.add_stub({'name': 'CSearchBitmap::GetMobileCost', 'kind': 'code',
                'addr': addrs['gmc_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 16,
                'arg_masks': [0, 0, 0, None, None],
                'default': {'ret': 0x7F},
                'rets_writes': [[(0, [0x11, 0x22, 0x33, 0x44])]]})
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'default': {'ret': 0x30}})
    m.add_stub({'name': 'CGameArea::GetTintColor', 'kind': 'code',
                'addr': addrs['gtc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'default': {'ret': 0x00C08040}})  # lint: ok color value, not an address
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, 0, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrender_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['settint_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CInfinity::FXRenderClippingPolys', 'kind': 'code',
                'addr': addrs['fxrcp_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, None, None, 0, 0, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunlock_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, None, None, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxblt_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, 0, None, None, None, None, None],
                'default': {'ret': 1}})
    if side == 'orig':
        # ours inlines the intersection stores; the planted rView (build())
        # is nonempty on both sides, so ours' inline computes TRUE ==
        # stub ret 1 and both sides proceed into the render tail.
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['isect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0],
                    'default': {'ret': 1}, 'inline_ok': True})
    return m


_Z = dict(int3=0x33, state=0, c1act=0, c2act=0, f1be=0, f1c2=0, f1c6=0,
          f1da=0, px=0, py=0, posz=0, b1a=0, cell1x=0, cell1y=0,
          cell2x=0, cell2y=0, is3d=0, vis=1)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. offset mode, all flag ORs live (1c6/1be/c2act set, 8<f1da<12):
    #    tile math, both idivs and GetHeightOffset run pre-gate; the cull
    #    passes (IsTileVisible stub rets 1 on both sides; ours' inline
    #    rView intersect is planted nonempty to mirror the exe's stubbed
    #    IntersectRect) and the FULL tail runs -- GetTintColor
    #    + SetTintColor, both MIRROR ORs, updown rewrite arm (nHeight
    #    +posz then negated -> FXRender cell1 y = refy_new - (-posz)),
    #    cell2 + cell1 renders, clipping polys, unlock, blit.
    's01-full-offset': _s(state=1, c1act=1, c2act=1, f1be=1, f1c2=1,
                          f1c6=1, f1da=10, px=1000, py=2000, posz=50,
                          b1a=7, cell1x=3, cell1y=4, cell2x=5, cell2y=6),
    # 2. ground/cull path: no flag ORs (all gates 0, f1da=2), small coords,
    #    static tint color path (GetTintColor gated off), no GetHeightOffset.
    #    Gate passes; tail runs with no tint and no mirror ORs.
    's02-ground-static': _s(state=1, c1act=1, f1da=2, px=320, py=240,
                            b1a=3, cell1x=1, cell1y=2),
    # 3. early exit: m_nState == 0 bails right after the base Render call.
    's03-state-zero': _s(px=7, py=9),
    # 4. the CULL taken: same flags as s01 but the visibility stub says
    #    0 -- stream stops at IsTileVisible (test al,al / je exit), no
    #    GetMobileCost, no tail.  Flip-proof pair with the vis=1 sets:
    #    same call shape up to the cull, different record count after it.
    #    Negative coords keep the movsx tile-math teeth in the recorded arg.
    's04-cull-vis0': _s(state=1, c1act=1, f1da=11, px=-33, py=-129, posz=-8,
                        b1a=0xFF, f1be=1, f1c2=1, vis=0),
    # 5. f1be tint chain through the tail: 0x10000 flag OR, GetTintColor
    #    ret -> SetTintColor arg (teeth), no 0x200 (f1c6 clear), no mirrors,
    #    no cell2 render, y-minus/nHeight=0 -> FXRender y = ptRef.y.
    's05-tail-1be-tint': _s(state=1, c1act=1, f1be=1, f1da=2, px=320,
                            py=240, b1a=3, cell1x=1, cell1y=2),
    # 6. f1c6-only tint: 0x200 OR + GetTintColor fire, SetTintColor does
    #    NOT (f1be clear).  f1c6=1 with is3d=0 and c2act=0 drives the
    #    y-STAYS arm from the 3d seam alone (exe f1c6&&is3d==0, ours
    #    !(!f1c6||is3d)); f1da=2 leaves both mirrors off, nHeight=posz=0.
    's06-tail-c6-gettint': _s(state=1, c1act=1, f1c6=1, f1da=2, px=320,
                              py=240, b1a=3, cell1x=1, cell1y=2),
    # 7. 3d-accelerated seam steer: f1c6 set + is3d=1 + c2act clear flips
    #    BOTH sides to the y-minus arm (exe (f1c6&&is3d0)||c2act false,
    #    ours (!f1c6||is3d)&&!c2act true) -- proves the [chitin]+0x91c
    #    read actually steers.  Updown first arm (no ptRef rewrite),
    #    GetHeightOffset live, GetTintColor live, both MIRROR ORs.
    's07-is3d-yminus': _s(state=1, c1act=1, f1c6=1, is3d=1, f1da=10,
                          px=1000, py=2000, posz=50, f1c2=1, b1a=7,
                          cell1x=3, cell1y=4),
    # 8. second exit gate: m_bExplodeCell1Active == 0 bails after the
    #    state gate, before any rView/tile work.
    's08-c1act-zero': _s(state=1, c1act=0, px=100, py=100, f1da=10, b1a=5),
    # 9. DIR_N boundary: f1da==8 is NOT > DIR_N (left = px - refx, no
    #    MIRROR_FX) but IS in the W..E updown band (MIRROR_FX_UPDOWN,
    #    nHeight negated).  Static tint path with the tail running.
    's09-dir-n-yonly': _s(state=1, c1act=1, f1da=8, px=500, py=600,
                          b1a=2, cell1x=1, cell1y=1),
    # 10. DIR_E boundary: f1da==12 IS > DIR_N (mirrored left, MIRROR_FX)
    #     but NOT < DIR_E (else top arm, no MIRROR_FX_UPDOWN).  Static tint.
    's10-dir-e-xonly': _s(state=1, c1act=1, f1da=12, px=500, py=600,
                          b1a=2, cell1x=1, cell1y=1),
}
