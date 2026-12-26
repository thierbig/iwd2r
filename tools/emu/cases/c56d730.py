"""0x56D730 CGameObject84F0DC::Render(pArea, pVidMode, nSurface) -- ambient
visual-effect draw (the CGameObject84F0DC variant, sibling of c5363f0's
CProjectile84E9C0::Render). exe 0x56D730 vs ours
?Render@CGameObject84F0DC@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z
(src/CGameObject84F0DC.cpp Render, line ~390).

Seam map (exe disasm 0x56D730..0x56D9A2, ret 0xc):
  Signature-order divergence (docstring note, deliberate): the exe asserts
        arg1 [esp+8] non-NULL (je UtilAssert 0x780C00 at 0x56d737, line
        0x18c=396) and reads its nSurface from ARG2 (FXPrep slot3 push of
        [esp+0xc]+0x64 at 0x56d8b8, FXBltFrom slot1 push of [esp+0x8]+0x70
        at 0x56d989) -- exe order (pVidMode, nSurface, pArea); ours declares
        (pArea, pVidMode, nSurface) with UTIL_ASSERT(pVidMode != NULL)
        compiled out by NDEBUG and pArea/pVidMode otherwise unused. Invisible
        either way: all three slots are fed the SAME nonzero nsurf value so
        every compared slot agrees; noted in evidence, no src change.
  tile = (clampY/32)*word[area+0x866] + clampX/32 (0x56d75a..0x56d7e8),
        byte [0x84edd6]/[0x84edd7]=32 (exe image values), clamped to
        [area+0x54C]-1 / [area+0x550]-1 = pInfinity nAreaX/nAreaY at
        CInfinity+0x80/+0x84 (pInfinity = area+0x4CC). Fixture: nAreaX=640,
        nAreaY=480, width word = 64 -> tile = (clampY//32)*64 + clampX//32,
        computed per set; exe inlines the math, ours calls PointToTile
        (masked args, ret = the same formula) and the tile is COMPARED via
        IsTileVisible slot1.
  CVisibilityMap::IsTileVisible(ecx=area+0x860, tile) 0x553C00; ret 0 ->
        bail 0x56d99b. Receiver masked (exe area+0x860 vs ours area+live
        m_visibility).
  m_bAnimation byte [this+0x2A0] gate; 0 -> bail (ours m_bAnimation).
  CVidCell::IsEndOfSequence 0x7AE010(ecx=&m_animation=this+0x8A both sides
        -- ours header static_asserts 0x8A, bDemanded=0): ret nonzero ->
        bail.
  CVidCell::GetCurrentCenterPoint 0x7AD520 / GetCurrentFrameSize 0x7AD800
        (stub shapes from c5363f0: out CPoint/Size are each side's own stack
        locals -- masked; stub writes (100,75)/(200,150) into them; the
        caller's downstream pushes of the written values are compared).
  SetRect IAT 0x8474CC -> rFx=(0,0,fs.cx,fs.cy) (write_args; ours inlines
        the CRect ctor).
  GetHeightOffset 0x470D80(ecx=m_pArea VALUE=area, &m_pos, m_listType):
        unmasked (c5363f0 precedent -- ours' live m_pos is +6); ret 0x30;
        ptPos.y = GHO + m_pos.y; nLeft = m_pos.x - ref.x; nTop = m_posZ -
        ref.y + ptPos.y.
  dwFlags = m_visualEffect.m_dwFlags | [0x851934] (0x80 FXPREP_COPYFROMBACK)
        -- UNCONDITIONAL OR, no test/je (0x56d89a..0x56d8c4, unlike
        c5363f0's if(m_dwFlags) arm) and NO member write-back (plain local):
        exe reads the flags FLAT at [this+0x298], ours reads NESTED
        m_visualEffect.m_dwFlags (planted per side: exe literal 0x298, ours
        layout.nested_offset). FXPrep slot2/FXLock slot2/FXUnlock slot0 see
        the post-OR value; FXRender slot4/FXRCP slot6/FXBltFrom slot7 see
        RAW; FXBltFrom ORs 1 (exe or eax,1 at 0x56d97a -- confirmed).
  FXPrep 0x5CE130(rFx, dwFlags, nSurface, &ptPos, &ptReference); FXLock
        0x5CE1F0 ret 0 -> bail; FXRender 0x5CE280(&m_animation, ref.x,
        ref.y, raw flags, 0); FXRenderClippingPolys 0x5CE350(ptPos.x,
        ptPos.y - m_posZ, m_posZ, &ptReference, &rClip, FALSE, raw flags);
        FXUnlock 0x5CE930(dwFlags, NULL, &CPoint(0,0)); FXBltFrom
        0x5CE0A0(nSurface, rFx, ptPos.x, ptPos.y, ref.x, ref.y, raw|1).
  UtilAssert 0x780C00 bail path undriven: all three arg slots hold the
        nonzero nsurf value (docstring).
"""

import struct
from pathlib import Path

# exe member offsets (esi-relative, from the disasm + the header's exe
# offset comments: m_visualEffect /* 0290 */ + m_dwFlags@8 = 0x298,
# m_bAnimation /* 02A0 */, m_animation +0x8A static_asserted)
EXE_OFF = {'m_pos': 6, 'm_posZ': 0xE, 'm_listType': 0x1A, 'm_pArea': 0x12,
           'm_animation': 0x8A, 'm_bAnimation': 0x2A0, 'm_dwFlags': 0x298}
VIS_WIDTH = 64                     # planted at area+0x866 (exe-side)


CASE = {
    'name': 'CGameObject84F0DC::Render',
    'short': 'GO84F0DC::Render',
    'exe': 0x56D730,
    'ours': 'CGameObject84F0DC::Render',
    'convention': 'thiscall',
    'this_class': 'CGameObject84F0DC',
    'this_size': 0x380,
    'field_mapped': False,          # no member write-backs to track
    'members': (),
    'extra': {
        'ptt_ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
        'itv_orig': 0x553C00,
        'itv_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'eos_orig': 0x7AE010,
        'eos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'gho_orig': 0x470D80,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@E@Z'),
        'gcc_orig': 0x7AD520,
        'gcc_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'fs_orig': 0x7AD800,
        'fs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrender_orig': 0x5CE280,
        'fxrender_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunlock_orig': 0x5CE930,
        'fxunlock_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt_orig': 0x5CE0A0,
        'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'setrect_orig': 0x8474CC,   # exe IAT: USER32!SetRect
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x380)
    area = blk_alloc(0x900)             # zero-filled
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x380,
                [('argA', a1, 4, 'val'), ('argB', a2, 4, 'val'),
                 ('argC', a3, 4, 'val')])
    # all three slots hold the same nonzero value: exe order is
    # (pVidMode, nSurface, pArea) vs ours (pArea, pVidMode, nSurface)
    # (docstring) -- same int in every slot neutralizes the divergence
    for nm, idx in (('argA', 0), ('argB', 1), ('argC', 2)):
        m.set_arg(nm, idx, struct.pack('<i', inp['nsurf']))
    # exe tile math over the planted clamps/width; ours' PointToTile stub
    # returns the same formula so the COMPARED IsTileVisible tile agrees
    tile = ((min(max(inp['py'], 0), inp['nay'] - 1) // 32) * VIS_WIDTH
            + min(max(inp['px'], 0), inp['nax'] - 1) // 32)

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {k: v[0] for k, v in
               layout.our_offsets(pdb, 'CGameObject84F0DC').items()}
        dwf = layout.nested_offset(pdb, 'CGameObject84F0DC',
                                   ('m_visualEffect', 'm_dwFlags'))
        m.set_this(dwf, struct.pack('<I', inp['dwflags']))
        nax = layout.nested_offset(pdb, 'CGameArea',
                                   ('m_cInfinity', 'nAreaX'))
        nay = layout.nested_offset(pdb, 'CGameArea',
                                   ('m_cInfinity', 'nAreaY'))
        m.uc.mem_write(area + nax, struct.pack('<i', inp['nax']))
        m.uc.mem_write(area + nay, struct.pack('<i', inp['nay']))
    else:
        off = EXE_OFF
        m.set_this(EXE_OFF['m_dwFlags'], struct.pack('<I', inp['dwflags']))
        m.uc.mem_write(area + 0x54C, struct.pack('<i', inp['nax']))
        m.uc.mem_write(area + 0x550, struct.pack('<i', inp['nay']))
        m.uc.mem_write(area + 0x866, struct.pack('<H', VIS_WIDTH))
    m.set_this(off['m_pos'], struct.pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<i', inp['posz']))
    m.set_this(off['m_listType'], struct.pack('<B', inp['listtype']))
    m.set_this(off['m_pArea'], struct.pack('<I', area))
    m.set_this(off['m_bAnimation'], struct.pack('<B', inp['banim']))

    if side == 'ours':
        # exe inlines the tile math; ours calls PointToTile -- masked args,
        # ret feeds IsTileVisible's COMPARED tile arg
        m.add_stub({'name': 'CVisibilityMap::PointToTile', 'kind': 'code',
                    'addr': addrs['ptt_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4,
                    'arg_masks': [0, None], 'default': {'ret': tile},
                    'inline_ok': True})
    m.add_stub({'name': 'CVisibilityMap::IsTileVisible', 'kind': 'code',
                'addr': addrs['itv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': inp['itv']}})
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'default': {'ret': 0x30}})
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': addrs['eos_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': inp['eos']},
                'inline_ok': True})
    # out CPoint/Size are each side's own stack locals (masked slots) -- the
    # writes still land and the caller's pushes of the written values are
    # compared downstream
    m.add_stub({'name': 'CVidCell::GetCurrentCenterPoint', 'kind': 'code',
                'addr': addrs['gcc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, [100, 75])]},
                'inline_ok': True})
    m.add_stub({'name': 'CVidCell::GetCurrentFrameSize', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 1, 'writes': [(0, [200, 150])]},
                'inline_ok': True})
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
                'arg_masks': [0, 0, None, None, None, None],
                'default': {'ret': 1}})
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
        # exe IAT call; ours inlines the CRect ctor
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'], 'conv': 'cdecl',
                    'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
    return m


_Z = dict(nsurf=0x77, px=100, py=75, posz=10, listtype=1,
          nax=640, nay=480, banim=1, itv=1, eos=0, fxlock=1, dwflags=2)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. full draw: visible, m_bAnimation=1, eos=0, FXLock ok, dwFlags=2 ->
    #    post-OR 0x82 (tile = (75//32)*64 + 100//32 = 131)
    's01-full-draw': _s(),
    # 2. IsTileVisible ret 0: cull right after the visibility check (flip
    #    proof via --verbose: one itv call only, no FX tail)
    's02-not-visible': _s(itv=0),
    # 3. m_bAnimation=0: bails after IsTileVisible, before IsEndOfSequence
    's03-no-banim': _s(banim=0),
    # 4. IsEndOfSequence TRUE: bails after the m_bAnimation gate, before
    #    GetCurrentCenterPoint
    's04-eos': _s(eos=1),
    # 5. FXLock ret 0: stops after FXPrep, before the FXRender tail
    's05-fxlock-fail': _s(fxlock=0),
    # 6. clamp arms: px=-5 clamps to 0, py=600 clamps to 479 ->
    #    tile = (479//32)*64 + 0 = 896; ptPos.y = 0x30 + 600 = 648
    's06-clamp': _s(px=-5, py=600),
    # 7. listType 7 (GHO arg2 compared), negative posZ (nTop = -500 - 75 +
    #    123 = -452)
    's07-listtype-posz': _s(listtype=7, posz=-500),
    # 8. extremes: all three arg slots 0x7FFFFFFF, clamped tile = 915,
    #    posz INT_MIN, listType 0xFF, dwFlags 0xFFFFFFFF (post-OR unchanged,
    #    FXBltFrom flags 0xFFFFFFFF)
    's08-extremes': _s(nsurf=0x7FFFFFFF, px=0x7FFFFFFF, py=0x7FFFFFFF,
                       posz=-0x80000000, listtype=0xFF, dwflags=0xFFFFFFFF),
}
