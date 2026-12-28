"""0x52B190 CProjectileBAM::Render(CGameArea*, CVidMode*, int).

The BAM projectile draw path, stub-for-stub the exe call list (fresh
disasm of the whole body): UtilAssert 0x780C00 (only the pVidMode!=NULL
guard at 0x52B1B3 -- ours' RelWithDebInfo compiles UTIL_ASSERT out, no
assert call exists in ours' built body, so every set passes a real mode
blob and the assert lane stays undriven on BOTH sides), virtual flags
fetch `call [eax+0x80]` (fake vtable slot, same slot both sides, ret
FLAG_BASE compared), CVisibilityMap::IsTileVisible 0x553C00 cull,
CSearchBitmap::GetMobileCost 0x547D30 impassable cull, the field_1DE
hide gate, CProjectileBAM::SetSequenceDirection 0x52C8C0 (field_1D8>1),
CProjectileBAM::CalculateFxRect 0x52B6B0 (out-rect, contents unobserved),
CGameArea::GetHeightOffset 0x470D80 (field_1C2), USER32!IntersectRect
gate at IAT 0x8474D0 (`test eax; je 0x52B699` -- the bail target skips
the whole FX tail incl. FXBltFrom), CGameArea::GetTintColor 0x470F10
(field_1BE||field_1C6), CVidImage::SetTintColor 0x7ACD60 on m_animation,
CInfinity::FXPrep 0x5CE130 / FXLock 0x5CE1F0 (ret drives the next bail)
/ FXRender 0x5CE280 (shadow m_shadow, palette-lane m_animation, else
m_animation -- up to three live calls) / FXRenderClippingPolys 0x5CE350
/ FXUnlock 0x5CE930 / FXBltFrom 0x5CE0A0, and the CResBitmap palette
lane: Demand 0x77EC60 -> GetColorCount 0x77ECC0 -> GetColorTable
0x77ECE0 -> CVidCell::SetPalette(RGBQUAD*,int,USHORT) 0x7AE2B0 ->
FXRender -> CResBitmap::Release 0x77F190.

Inline asymmetries (from ours' built body 0x6E0020, every ILT thunk
resolved through the build map): ours CALLS CVisibilityMap::PointToTile
(0x4180AC -> 0x84ACF0) where the exe inlines the tile math, so
PointToTile is an ours-only inline_ok stub (tile feeds IsTileVisible's
masked arg, nothing compares it); ours INLINES the IntersectRect
intersection (no call anywhere in ours' body) while the exe goes through
the IAT, so IntersectRect is the exe-only inline_ok stub, per-set ret
from inp (c576d40 scripted-ret precedent); the intersection value itself
is unobserved (every downstream consumer of the rect is masked).  The
proceed decision on the ours
side is ours' real inline over the planted rects: rView is built from
CInfinity::nCurrentX/nCurrentY/rViewPort (src 239-242), so proceed sets
plant ours' rViewPort through layout.nested_offset(pdb, 'CGameArea',
('m_cInfinity', 'rViewPort')) -- 0x4CC confirmed identical to the exe's
`add ecx, 0x4cc` -- giving rView (0,0,400,300); the exe side never
computes the gate (stub ret), its area stays zero-filled, and nothing
downstream reads rView contents (FXRCP's &rBounds / FXBltFrom's &rFx
args are masked) so the intersection VALUE needs no sync.

The palette-lane receiver stays unplanted: the exe reads the flattened
CResBitmap* at this+0x286 (0x52B584) and ours reaches it as
field_1E2.GetRes() -- the CResHelper<CResBitmap,1> subobject sits at
CVidBitmap [0xA0,0xB0) so pRes is CVidBitmap+0xA4, i.e. this+0x286 on
both sides -- but neither side dereferences it (Demand/GetColorCount/
GetColorTable/SetPalette/Release are compared stubs with masked
receivers), so zero both sides rides the masked lanes.

Per-set inp drives the control-flow stub rets (IsTileVisible visible /
GetMobileCost pass / IntersectRect overlap / FXLock ok) so each early
lane and the full FX tail are exercised; --verbose shows the call-count
change per lane (the flip proof).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileBAM::Render',
    'short': 'ProjBAM::Render',
    'exe': 0x52B190,
    'ours': 'CProjectileBAM::Render',
    'convention': 'thiscall',
    'this_class': 'CProjectileBAM',
    'this_size': 0x2C8,
    'members': ('m_pos', 'm_posZ', 'm_pArea', 'm_terrainTable',
                'field_1BE', 'field_1C2', 'field_1C6', 'field_1D4',
                'field_1D8', 'field_1DA', 'field_1DE', 'field_29C',
                'm_animation', 'm_shadow'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'ptt_ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'gmc_orig': 0x547D30,
        'gmc_ours': ('map', '?GetMobileCost@CSearchBitmap@@QAEEABVCPoint@@PBEEH@Z'),
        'ssd_orig': 0x52C8C0,
        'ssd_ours': ('map', '?SetSequenceDirection@CProjectileBAM@@QAEXPAVCVidCell@@@Z'),
        'calcfx_orig': 0x52B6B0,
        'calcfx_ours': ('map', '?CalculateFxRect@CProjectileBAM@@QAEXAAVCRect@@AAVCPoint@@PAVCVidCell@@@Z'),
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gtc_orig': 0x470F10,
        'gtc_ours': ('map', '?GetTintColor@CGameArea@@QAEIABVCPoint@@E@Z'),
        'settint_orig': 0x7ACD60,
        'settint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrender_orig': 0x5CE280,
        'fxrender_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'demand_orig': 0x77EC60,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'gcc_orig': 0x77ECC0,
        'gcc_ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
        'gct_orig': 0x77ECE0,
        'gct_ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
        'setpal_orig': 0x7AE2B0,
        'setpal_ours': ('map', '?SetPalette@CVidCell@@QAEXPAURGBQUAD@@HG@Z'),
        'release_orig': 0x77F190,
        'release_ours': ('map', '?Release@CResBitmap@@QAEHXZ'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunlock_orig': 0x5CE930,
        'fxunlock_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt_orig': 0x5CE0A0,
        'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'isect_orig': 0x8474D0},   # exe IAT: USER32!IntersectRect
    'returns': 'void',
}

FLAG_BASE = 0x400
V_FLAGS = 0x100                     # fake-vtable slot target (STUB_PAGE + V_FLAGS)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x2C8)
    area = blk_alloc(0x900)             # zero-filled: culls, sub-rects, pInfinity
    mode = blk_alloc(0x40)
    terr = blk_alloc(0x40)
    out = blk_alloc(16)                 # GetMobileCost out rect (CPoint 2d + pad)
    i3 = blk_alloc(4)
    vt = blk_alloc(0x100)               # fake vtable, slot +0x80 -> flags fetch
    anim = blk_alloc(0x40)              # m_animation receiver blob
    shadow = blk_alloc(0x40)            # m_shadow receiver blob
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2C8,
                [('area', area, 0x900, 'ref'), ('mode', mode, 0x40, 'ref'),
                 ('int3', i3, 4, 'val')])
    m.set_arg('int3', 0, struct.pack('<i', inp['int3']))

    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posz']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_terrainTable'], struct.pack('<I', terr))
    m.set_this(off['m_animation'], struct.pack('<I', anim))
    m.set_this(off['m_shadow'], struct.pack('<I', shadow))
    m.set_this(off['field_1BE'], struct.pack('<I', inp['f1be']))
    m.set_this(off['field_1C2'], struct.pack('<I', inp['f1c2']))
    m.set_this(off['field_1C6'], struct.pack('<I', inp['f1c6']))
    m.set_this(off['field_1D4'], struct.pack('<I', inp['f1d4']))
    m.set_this(off['field_1D8'], struct.pack('<H', inp['f1d8']))
    m.set_this(off['field_1DA'], struct.pack('<H', inp['f1da'] & 0xFFFF))
    m.set_this(off['field_1DE'], struct.pack('<I', inp['f1de']))
    m.set_this(off['field_29C'], struct.pack('<B', inp['f29c']))
    m.set_this(0, struct.pack('<I', vt))            # vptr -> fake vtable
    m.uc.mem_write(vt + 0x80, struct.pack('<I', STUB_PAGE + V_FLAGS))
    if inp['overlap'] and side == 'ours':
        # ours' inline gate computes over this rect; the exe side decides by
        # stub ret, so only the ours side plants the view (docstring)
        import layout
        vp = layout.nested_offset(Path(pe.path).with_suffix('.pdb'),
                                  'CGameArea', ('m_cInfinity', 'rViewPort'))
        m.uc.mem_write(area + vp, struct.pack('<iiii', 0, 0, 400, 300))

    # virtual flags fetch at vtable slot +0x80 (same slot both sides).
    # NOTE: action-less stubs must carry their return as default={'ret': v}
    # -- _apply_stub's action chain has no 'plain' branch and its final
    # else overwrites the top-level init from spec['default'] (machine.py),
    # so a top-level 'ret' silently serves 0 (c404150 lesson).
    m.add_stub({'name': 'VT+0x80 GetField_E6', 'kind': 'code',
                'addr': STUB_PAGE + V_FLAGS, 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'default': {'ret': FLAG_BASE}})
    if side == 'ours':
        # exe inlines the tile math (ours calls it: thunk 0x4180AC ->
        # 0x84ACF0); the tile value feeds IsTileVisible's masked arg only
        m.add_stub({'name': 'CVisibilityMap::PointToTile', 'kind': 'code',
                    'addr': addrs['ptt_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4,
                    'arg_masks': [0, None], 'default': {'ret': 6},
                    'inline_ok': True})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': inp['itv']}})
    m.add_stub({'name': 'CSearchBitmap::GetMobileCost', 'kind': 'code',
                'addr': addrs['gmc_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 16,
                'arg_masks': [0, 0, 0, None, None],
                'default': {'ret': inp['gmc']}})
    m.add_stub({'name': 'CProjectileBAM::SetSequenceDirection', 'kind': 'code',
                'addr': addrs['ssd_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4, 'arg_masks': [0, None]})
    m.add_stub({'name': 'CProjectileBAM::CalculateFxRect', 'kind': 'code',
                'addr': addrs['calcfx_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12,
                'arg_masks': [0, 0, 0, None],
                'rets_writes': [[(0, [8, 12, 200, 150]),
                                 (1, [100, 75])]]})
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'default': {'ret': 0x30}})
    m.add_stub({'name': 'CGameArea::GetTintColor', 'kind': 'code',
                'addr': addrs['gtc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'arg_masks': [0, 0, None],
                'default': {'ret': 0x00C08040}})  # lint: ok color value, not an address
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['settint_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, 0, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': inp['fxlock']}})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrender_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 20,
                'arg_masks': [0, 0, None, None, None, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0x12340000}})
    m.add_stub({'name': 'CResBitmap::GetColorCount', 'kind': 'code',
                'addr': addrs['gcc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 16}})
    # slot0 above the ret addr is SetPalette's pre-pushed nCount on the exe
    # (push eax at 0x52B5AC before call 0x77ECE0) and stale scheduling
    # residue on ours -- callee 0x77ECE0 reads only [ecx+0x58] and rets 0,
    # so the slot is dead both sides: masked
    m.add_stub({'name': 'CResBitmap::GetColorTable', 'kind': 'code',
                'addr': addrs['gct_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'default': {'ret': 0x12350000}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpal_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 12, 'arg_masks': [0, None, None, None]})
    m.add_stub({'name': 'CResBitmap::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0], 'default': {'ret': 1}})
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
        # ours inlines the intersection stores (no call in ours' body);
        # per-set ret: proceed sets overlap the planted ours-side rView and
        # get ret 1 + the intersection written to lpDst, bail sets get ret 0
        # and no write (docstring)
        st = {'name': 'IntersectRect', 'kind': 'iat',
              'addr': addrs['isect_orig'], 'conv': 'cdecl',
              'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0],
              'default': {'ret': inp['isect']}, 'inline_ok': True}
        if inp['isect']:
            # per-call shape: wr[call_i] = [(stack_arg_slot, dwords)]; the
            # exe reads the intersected rect inline downstream (FX-tail
            # coords), ours reads the CFR-filled rFx -- plant the same
            # values so both sides' inline reads see the same rect
            st['rets_writes'] = [[(0, [8, 12, 200, 150])]]
        m.add_stub(st)
    return m


_Z = dict(int3=0x33, px=200, py=200, posz=10, f1be=0, f1c2=0, f1c6=0,
          f1d4=0, f1d8=0, f1da=2, f1de=1, f29c=0,
          itv=1, gmc=0x7F, fxlock=1, isect=1, overlap=0)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. full draw: hide flag 1, field_1D8=2 (SetSequenceDirection), all
    #    three flag ORs (1c6 tint, 1be tint+0x10000, 1d4 shadow+4), C2
    #    (GetHeightOffset), 29C=0 (else-lane FXRender y-nHeight), overlapped
    #    rView so ours' inline gate proceeds: the whole FX tail live.
    's01-full-draw': _s(f1be=1, f1c2=1, f1c6=1, f1d4=1, f1d8=2, overlap=1),
    # 2. IsTileVisible ret 0: cull right after the flags fetch (flip proof
    #    for the cull lane via --verbose: two calls only)
    's02-not-visible': _s(itv=0),
    # 3. GetMobileCost ret -1 (COST_IMPASSABLE): exit right after the
    #    mobile-cost cull
    's03-impassable': _s(gmc=0xFFFFFFFF),
    # 4. field_1DE hide gate 0: stops after GetMobileCost, before the flag
    #    ORs and SetSequenceDirection
    's04-hide-flag': _s(f1de=0),
    # 5. empty intersection on both sides (exe stub ret 0; ours inline over
    #    the zero-filled area rView): SetSequenceDirection + CalculateFxRect
    #    fire, nothing after the gate does
    's05-bail-isect': _s(f1d8=2, isect=0),
    # 6. updown mirror arm (DIR_W=4 < f1da < DIR_E=12), tint lane (1be),
    #    GetHeightOffset (1c2), no shadow (1d4=0), nHeight=0 (1c6=0,1d4=0 ->
    #    ptPos.y=m_pos.y-m_posZ), fxlock fails: stops after FXPrep
    's06-updown-fxlock-fail': _s(f1be=1, f1c2=1, f1d8=2, f1da=10, posz=15,
                                 fxlock=0, overlap=1),
    # 7. palette lane (29C=1): Demand/GetColorCount/GetColorTable/
    #    SetPalette/FXRender/Release all live, no tint (1be=0,1c6=0), plain
    #    mirror direction, full tail
    's07-palette-lane': _s(f1d8=2, f29c=1, overlap=1),
    # 8. maximum coverage: left mirror (f1da > DIR_N=8 -> MIRROR_FX), tint,
    #    height offset, shadow FXRender, palette lane, full FX tail
    's08-mirror-left-palette': _s(f1be=1, f1c2=1, f1d4=1, f1d8=2, f1da=13,
                                  f29c=1, posz=20, overlap=1),
    # signed-read probes: the exe reads field_1DA/field_1D8 as SIGNED 16-bit
    # (mov ax,[+0x1da] then cmp/jle / cmp/jge: 0x52b3ae/0x52b3b5,
    # 0x52b3cd/0x52b3d8, 0x52b3e2/0x52b3e5, 0x52b4b6/0x52b4b9,
    # 0x52b4c9/0x52b4cc, 0x52b4d6/0x52b4d9; field_1D8 0x52b2d1/0x52b2d9; the
    # same signed pattern in CalculateFxRect 0x52b823-0x52b83e and the second
    # Render 0x52d195/0x52d1a7, 0x52d2b0-0x52d2d7). 0xFFFB planted bytes are
    # identical both sides (case masks & 0xFFFF): exe sees -5, ours saw 65531
    # before the SHORT fix -> MIRROR_FX/dwFlags DIFF; reachable field_1DA
    # values are 0..15 (m_nDirection is SHORT) so the divergence was latent,
    # these sets pin the read semantics.
    's09-neg-dir-signed-read': _s(f1da=0xFFFB, overlap=1),
    's10-neg-f1d8-signed-read': _s(f1d8=0xFFFF, overlap=1),
}
