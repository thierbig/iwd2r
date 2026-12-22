# Emulated differential case for iwd2.exe 0x46AF40.
#
# CGameArea::GetGroundPile(const CPoint& ptPos) -> LONG
#
# Divides ptPos by the CPathSearch grid sizes and walks the two vert-list
# members (m_lVertSortBack at this+0x9AE, m_lVertSortBackAdd at this+0xA02)
# from the tail via GetPrev; per id GetShare()s the object and keeps the
# first TYPE_CONTAINER whose m_containerType is 4 and whose GetPos() grid
# cell equals ptPos's.  Returns CGameObjectArray::INVALID_INDEX when no
# pile matches.
#
# Stubs: CGameObjectArray::GetShare (writes the shared object into the
# out-param, slot 2; ret rides the rc-vs-SUCCESS-static compare),
# ReleaseShare, and two vtable-dispatched virtuals -- GetObjectType
# (vtbl+0x04, `cmp al, 0x11` at 0x46AFC1) and GetPos (vtbl+0x1C, returning
# a planted CPoint& whose grid cell is set per set).  The exe's vtable
# slots are planted with dead-code nop pockets after the function's final
# `ret 4` (0x46B14E -> padding 0x46B151..0x46B15F, never executed); ours'
# point at the real map symbols, hooked at entry.
#
# GetTailPosition/GetPrev are inlined on BOTH sides (exe `mov esi,[edi+
# 0x9b6]` at 0x46AF75; ours via the compat mfc_list.h header inline), so
# the VC6 list shape needs no stubs: list object {vptr, head, tail+8},
# nodes {pNext +0, pPrev +4, data +8}.  The exe tail offsets fold-assert
# against ours' live PDB offsets.  m_pGame lives at this+0x234 on both
# sides (fold-asserted); the CGameObjectArray is embedded in CInfGame at
# +0x372C.  The container's m_containerType is planted at obj+0x5CA (exe
# `cmp word ptr [ecx+0x5ca], 4` at 0x46AFC9; ours from the PDB,
# fold-asserted -- reading CGameContainer offsets only, no fixes there).
#
# Grid semantics: the exe divides by the initialized .data bytes at
# 0x84D6A0/0x84D6A1 (= 16/12 = CPathSearch::GRID_SQUARE_SIZEX/SIZEY,
# src/CPathSearch.cpp:15-18); ours divides by the same constants, so
# ptPos (32,24) and the matched pile point (32,24) land in cell (2,2) on
# both sides and the miss point (48,24) lands in (3,2).
#
# Expected verdict: EQUAL on all eight sets.  The short-circuit sets
# ('miss-type', 'not-container') must show NO GetPos call; 'share-fail'
# must show NO ReleaseShare call (rc != SUCCESS skips the whole body).

CASE = {
    'name': 'CGameArea::GetGroundPile',
    'short': 'ground-pile walk: container type/grid gate over two vert lists',
    'exe': 0x46AF40,
    'ours': ('map', '?GetGroundPile@CGameArea@@QAEHABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': (),
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # exe vtable landings: nop padding after the final ret 4
        'got_orig': 0x46B155,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gp_orig': 0x46B151,
        'gp_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'u32',
    'sets': ['none', 'hit-back', 'hit-add', 'miss-then-add', 'miss-grid',
             'miss-type', 'not-container', 'share-fail'],
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    EXE_PGAME_OFF = 0x234     # CGameArea m_pGame
    EXE_ARRAY_OFF = 0x372C    # CInfGame m_cObjectArray (embedded)
    EXE_TAIL1_OFF = 0x9B6     # m_lVertSortBack.m_pNodeTail (list at 0x9AE)
    EXE_TAIL2_OFF = 0xA0A     # m_lVertSortBackAdd.m_pNodeTail (list at 0xA02)
    EXE_CONTTYPE_OFF = 0x5CA  # CGameContainer m_containerType (WORD)

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        pgame_off = ga['m_pGame'][0]
        assert pgame_off == EXE_PGAME_OFF, hex(pgame_off)
        list1 = ga['m_lVertSortBack'][0]
        assert list1 + 8 == EXE_TAIL1_OFF, hex(list1)
        list2 = ga['m_lVertSortBackAdd'][0]
        assert list2 + 8 == EXE_TAIL2_OFF, hex(list2)
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert array_off == EXE_ARRAY_OFF, hex(array_off)
        ct_off = layout.our_offsets(pdb, 'CGameContainer')['m_containerType'][0]
        assert ct_off == EXE_CONTTYPE_OFF, hex(ct_off)
        tail1_off, tail2_off = list1 + 8, list2 + 8
    else:
        pgame_off = EXE_PGAME_OFF
        tail1_off, tail2_off = EXE_TAIL1_OFF, EXE_TAIL2_OFF
        ct_off = EXE_CONTTYPE_OFF

    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x4000)
    obj = blk_alloc(0x600)
    vt = blk_alloc(0x40)
    n1 = blk_alloc(0x10)
    n2 = blk_alloc(0x10)
    pt_cell = blk_alloc(8)
    pt_match = blk_alloc(8)   # (32,24) -> grid (2,2)
    pt_miss = blk_alloc(8)    # (48,24) -> grid (3,2)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('ptPos', pt_cell, 8, 'ref')])

    m.uc.mem_write(pt_cell, struct.pack('<ii', 32, 24))
    m.uc.mem_write(pt_match, struct.pack('<ii', 32, 24))
    m.uc.mem_write(pt_miss, struct.pack('<ii', 48, 24))

    # Vert nodes: single-node lists (pPrev NULL ends the walk after one
    # GetPrev).  inp['d1'] None = list1 tail NULL.
    if inp['d1'] is not None:
        m.uc.mem_write(n1, struct.pack('<III', 0, 0, inp['d1']))
        tail1 = n1
    else:
        tail1 = 0
    if inp.get('d2') is not None:
        m.uc.mem_write(n2, struct.pack('<III', 0, 0, inp['d2']))
        tail2 = n2
    else:
        tail2 = 0
    m.set_this(tail1_off, struct.pack('<I', tail1))
    m.set_this(tail2_off, struct.pack('<I', tail2))

    # Shared object: vptr -> vtable blob with the two stub slots filled;
    # container type planted per side.
    m.uc.mem_write(obj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x04, struct.pack('<I', addrs['got_' + side]))
    m.uc.mem_write(vt + 0x1C, struct.pack('<I', addrs['gp_' + side]))
    m.uc.mem_write(obj + ct_off, struct.pack('<H', inp['ct']))

    # m_pGame -> CInfGame blob with the embedded CGameObjectArray.
    m.set_this(pgame_off, struct.pack('<I', game))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, None, None],
          'default': {'writes': [(2, [obj])], 'ret': inp['rc']}}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    # Virtual stubs reached through the planted vtable.
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['got']},
                'arg_masks': [None]})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': addrs['gp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': pt_match if inp['pt_hit'] else pt_miss},
                'arg_masks': [None]})

    return m


SETS = {
    # Both tails NULL: no GetShare, no ReleaseShare, returns INVALID_INDEX.
    'none': dict(d1=None, d2=None, ct=4, got=0x11, pt_hit=True, rc=0),

    # List1 single node 0x1111: container type 4, GetPos grid cell (2,2)
    # matches ptPos -> hit on the FIRST list; ReleaseShare then break.
    'hit-back': dict(d1=0x1111, d2=None, ct=4, got=0x11, pt_hit=True, rc=0),

    # List1 empty, list2 single node 0x2222 matching: the second loop runs
    # alone and returns its id.
    'hit-add': dict(d1=None, d2=0x2222, ct=4, got=0x11, pt_hit=True, rc=0),

    # List1 node mismatches the grid (ReleaseShare once), the walk drains,
    # then list2 node 0x2222 matches: two ReleaseShare calls, id 0x2222.
    'miss-then-add': dict(d1=0x1111, d2=0x2222, ct=4, got=0x11,
                          pt_hit=False, rc=0),

    # Grid mismatch on the only node, list2 empty: walks both lists,
    # returns INVALID_INDEX.
    'miss-grid': dict(d1=0x1111, d2=None, ct=4, got=0x11, pt_hit=False, rc=0),

    # Container type 5 (not the ground-pile type): GetPos must NOT run
    # (&& short-circuit); ReleaseShare once, returns INVALID_INDEX.
    'miss-type': dict(d1=0x1111, d2=None, ct=5, got=0x11, pt_hit=True, rc=0),

    # Shared object is a sprite (0x31), not TYPE_CONTAINER (0x11): neither
    # the type word nor GetPos may run; ReleaseShare once, INVALID_INDEX.
    'not-container': dict(d1=0x1111, d2=None, ct=4, got=0x31, pt_hit=True,
                          rc=0),

    # GetShare returns a non-SUCCESS rc: the whole body per node is
    # skipped -- no GetObjectType, no GetPos, and NO ReleaseShare.
    'share-fail': dict(d1=0x1111, d2=None, ct=4, got=0x11, pt_hit=True,
                       rc=5),
}
