# Emulated differential case for iwd2.exe 0x46CD20.
#
# CGameArea::GetAllInRange(POSITION posVertList, const CPoint& center,
#     const CAIObjectType& type, SHORT range, const BYTE* terrainTable,
#     CTypedPtrList<CPtrList, LONG*>& targets, BOOL lineOfSight,
#     BOOL checkForNonSprites)
#
# Walks the vert list from posVertList in both directions; for each node id
# GetShare()s the object, skips non-sprites, and Check()s it.  The fixture
# plants a NON-sprite shared object whose GetVertListPos() (vtbl+0x20)
# returns NULL, so Check short-circuits TRUE before GetPos / GetAIType /
# OfType / CheckLOS / GetAnimation / AddTail can run -- those deeper callees
# are NOT exercised by these sets (not compared).
#
# Stubs: CGameObjectArray::GetShare (writes the shared object into the
# out-param, slot 2), ReleaseShare, and two vtable-dispatched virtuals --
# GetObjectType (vtbl+0x04, returns a non-sprite type so the sprite/
# base-stats branch is skipped) and GetVertListPos (vtbl+0x20).  The exe's
# vtable slots are planted with dead-code landing pads inside this function
#'s never-taken NULL-terrainTable assert arm (waiver shape of c431140);
# ours' point at the real map symbols, hooked at entry.
#
# Vert nodes are VC6 CTypedPtrList nodes {pNext +0, pPrev +4, data +8},
# planted directly (both sides read the links without a list object).
# m_pGame lives at this+0x234 on both sides (fold-asserted); the
# CGameObjectArray is embedded in CInfGame at +0x372C (exe literal; ours
# live from the PDB, fold-asserted).

CASE = {
    'name': 'CGameArea::GetAllInRange',
    'short': 'vert-list walk: non-sprite share, GetVertListPos==NULL shortcut',
    'exe': 0x46CD20,
    'ours': ('map', '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@ABVCPoint@@'
                    'ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': (),
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        # exe vtable landings: dead pockets in the NULL-terrain assert arm
        'got_orig': 0x46CD2E,
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gvl_orig': 0x46CD3A,
        'gvl_ours': ('map', '?GetVertListPos@CGameObject@@UAEPAU__POSITION@@XZ'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['empty', 'prev', 'next', 'share-fail'],
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    EXE_PGAME_OFF = 0x234    # CGameArea m_pGame
    EXE_ARRAY_OFF = 0x372C   # CInfGame m_cObjectArray (embedded)

    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pgame_off = layout.our_offsets(pdb, 'CGameArea')['m_pGame'][0]
        assert pgame_off == EXE_PGAME_OFF, hex(pgame_off)
        array_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        assert array_off == EXE_ARRAY_OFF, hex(array_off)
    else:
        pgame_off, array_off = EXE_PGAME_OFF, EXE_ARRAY_OFF

    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x4000)
    obj = blk_alloc(0x40)
    vt = blk_alloc(0x40)
    terrain = blk_alloc(0x10)
    targets = blk_alloc(0x10)
    center = blk_alloc(8)
    ait = blk_alloc(8)
    nA = blk_alloc(0x10)
    nB = blk_alloc(0x10)
    nC = blk_alloc(0x10)
    pos_cell = blk_alloc(4)
    range_cell = blk_alloc(4)
    terrain_cell = blk_alloc(4)
    targets_cell = blk_alloc(4)
    los_cell = blk_alloc(4)
    cfns_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('posVertList', pos_cell, 4, 'val'),
                 ('center', center, 8, 'ref'),
                 ('type', ait, 8, 'ref'),
                 ('range', range_cell, 4, 'val'),
                 ('terrainTable', terrain_cell, 4, 'val'),
                 ('targets', targets_cell, 4, 'val'),
                 ('lineOfSight', los_cell, 4, 'val'),
                 ('checkForNonSprites', cfns_cell, 4, 'val')])

    m.uc.mem_write(terrain, b'\x01' * 0x10)
    m.uc.mem_write(center, struct.pack('<ii', 90, 60))
    m.uc.mem_write(ait, struct.pack('<II', 1, 1))
    m.uc.mem_write(range_cell, struct.pack('<I', 64))
    m.uc.mem_write(terrain_cell, struct.pack('<I', terrain))
    m.uc.mem_write(targets_cell, struct.pack('<I', targets))
    m.uc.mem_write(los_cell, struct.pack('<I', 0))
    m.uc.mem_write(cfns_cell, struct.pack('<I', 0))

    # Vert nodes per set: VC6 CNode {pNext +0, pPrev +4, data +8}.  The
    # 'empty' shape plants a lone node; the chain shapes plant A -> B -> C
    # (A.next = B, B.prev = A, B.next = C, C.prev = B) and pass either the
    # tail (walk exercises the prev direction) or the head (next direction).
    if inp['shape'] == 'empty':
        m.uc.mem_write(nA, struct.pack('<III', 0, 0, 0x55))
        pos = nA
    else:
        m.uc.mem_write(nA, struct.pack('<III', nB, 0, 0x11))
        m.uc.mem_write(nB, struct.pack('<III', nC, nA, 0x22))
        m.uc.mem_write(nC, struct.pack('<III', 0, nB, 0x33))
        pos = nC if inp['shape'] == 'prev' else nA
    m.uc.mem_write(pos_cell, struct.pack('<I', pos))

    # Shared object: vptr -> vtable blob with the two stub slots filled.
    m.uc.mem_write(obj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x04, struct.pack('<I', addrs['got_' + side]))
    m.uc.mem_write(vt + 0x20, struct.pack('<I', addrs['gvl_' + side]))

    # m_pGame -> CInfGame blob with the embedded CGameObjectArray.
    m.set_this(pgame_off, struct.pack('<I', game))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, None, None],
          'default': {'writes': [(2, [obj])], 'ret': inp['share_rc']}}
    m.add_stub(gs)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    # Virtual stubs reached through the planted vtable.
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['got_ret']},
                'arg_masks': [None]})
    m.add_stub({'name': 'CGameObject::GetVertListPos', 'kind': 'code',
                'addr': addrs['gvl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['gvl_ret']},
                'arg_masks': [None]})

    return m


SETS = {
    # posVertList is a lone node (no prev, no next): the walk returns at
    # once, GetShare never runs.
    'empty': dict(got_ret=0x1C, gvl_ret=0, share_rc=0, shape='empty'),

    # Prev direction: pos = the chain tail, so the prev walk shares one id
    # (B.data 0x22) and the next side is empty.
    'prev': dict(got_ret=0x1C, gvl_ret=0, share_rc=0, shape='prev'),

    # Next direction: pos = the chain head, so the next walk shares two ids
    # (A.data 0x11, then B.data 0x22); the prev side is empty.
    'next': dict(got_ret=0x1C, gvl_ret=0, share_rc=0, shape='next'),

    # GetShare returns a non-SUCCESS rc on every call: the walk skips each
    # id without touching the object stubs.
    'share-fail': dict(got_ret=0x1C, gvl_ret=0, share_rc=5, shape='prev'),
}
