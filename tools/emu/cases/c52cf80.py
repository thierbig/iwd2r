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
deterministic blob (zeroed -> offset mode) per side through uc.mem_write
(c52d430 seam precedent).

Stubbing: every callee is stubbed BOTH sides at exe literal VA /
('map', mangled) real bodies (ours reaches them through ILT thunks:
6df2b2 -> IsTileVisible 0x84a400, 6df2fa -> GetMobileCost 0x7cfd30).
Stack-pointer and exe->ours shifted-field args are masked (0); value
args stay unmasked and carry the teeth: tile math, division results,
flag OR sums, GetTintColor ret -> SetTintColor arg, planted GetMobileCost
out-rect and CalculateFxRect rFx/ptRef rets_writes, base Render's
passthrough (0x11 area / 0x22 mode / 0x33 int).  IntersectRect is
exe-only (USER32 via IAT 0x8474d0, confirmed import entry), inline_ok:
ours inlines the intersection stores; the area sub-rect members are left
zero so the intersection is empty on both sides and both exit at the same
gate (exe `test eax; je` / ours inline empty bail) -- no CVidMode/area
member offsets are pinned on the ours side; area and mode blocks stay
zero-filled on both sides so every read of them is equal by construction.
"""

import struct

CASE = {
    'name': 'CProjectileExploding::Render',
    'short': 'ProjExploding::Render',
    'exe': 0x52CF80,
    'ours': 'CProjectileExploding::Render',
    'convention': 'thiscall',
    'this_class': 'CProjectileExploding',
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
    area = blk_alloc(0x900)             # zero-filled: cull WORD, sub-rects read 0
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

    # virtual flags fetch at vtable slot +0x80 (same slot both sides)
    m.add_stub({'name': 'VT+0x80 GetRenderFlags', 'kind': 'code',
                'addr': STUB_PAGE + V_FLAGS, 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'ret': FLAG_BASE})
    m.add_stub({'name': 'CProjectileBAM::Render', 'kind': 'code',
                'addr': addrs['brender_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12})
    m.add_stub({'name': 'CProjectileBAM::CalculateFxRect', 'kind': 'code',
                'addr': addrs['calcfx_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, 0, 0, None],
                'rets_writes': [(0, [8, 12, 200, 150]), (1, [100, 75])]})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None], 'ret': 1})
    m.add_stub({'name': 'CSearchBitmap::GetMobileCost', 'kind': 'code',
                'addr': addrs['gmc_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 16,
                'arg_masks': [0, 0, 0, None, None], 'ret': 0x7F,
                'rets_writes': [(0, [0x11, 0x22, 0x33, 0x44])]})
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'ret': 0x30})
    m.add_stub({'name': 'CGameArea::GetTintColor', 'kind': 'code',
                'addr': addrs['gtc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'ret': 0x00C08040})  # lint: ok color value, not an address
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, 0, 0], 'ret': 1})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'arg_masks': [0, 0, None], 'ret': 1})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrender_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, None, None], 'ret': 1})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['settint_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CInfinity::FXRenderClippingPolys', 'kind': 'code',
                'addr': addrs['fxrcp_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, None, None, 0, 0, None, None],
                'ret': 1})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunlock_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, None, None, 0], 'ret': 1})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxblt_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 28,
                'arg_masks': [0, None, 0, None, None, None, None, None],
                'ret': 1})
    if side == 'orig':
        # ours inlines the intersection stores; empty on both sides, both
        # bail at the same gate (docstring).  ret 0 = empty.
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['isect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0],
                    'ret': 0, 'inline_ok': True})
    return m


_Z = dict(int3=0x33, state=0, c1act=0, c2act=0, f1be=0, f1c2=0, f1c6=0,
          f1da=0, px=0, py=0, posz=0, b1a=0, cell1x=0, cell1y=0,
          cell2x=0, cell2y=0)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. offset mode, all flag ORs live (1c6/1be/c2act set, 8<f1da<12),
    #    mid-area coordinates: tile math, both idivs, GetHeightOffset and
    #    GetTintColor all fire before the empty-intersect bail.
    's01-full-offset': _s(state=1, c1act=1, c2act=1, f1be=1, f1c2=1,
                          f1c6=1, f1da=10, px=1000, py=2000, posz=50,
                          b1a=7, cell1x=3, cell1y=4, cell2x=5, cell2y=6),
    # 2. ground/cull path: no flag ORs (all gates 0, f1da=2), small coords,
    #    static tint color path (GetTintColor gated off), no GetHeightOffset.
    's02-ground-static': _s(state=1, c1act=1, f1da=2, px=320, py=240,
                            b1a=3, cell1x=1, cell1y=2),
    # 3. early exit: m_nState == 0 bails right after the base Render call.
    's03-state-zero': _s(px=7, py=9),
    # 4. negative coordinates through both divisions and the movsx tile math
    's04-neg-coords': _s(state=1, f1da=11, px=-33, py=-129, posz=-8,
                         b1a=0xFF, f1be=1, f1c2=1),
}
