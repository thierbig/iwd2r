"""Case 0x576310: CProjectileArea8507C8::GetTargets (exe) vs the port.

exe 0x576310 / ours ?GetTargets@CProjectileArea8507C8@@UAE?AV?$list@HV?$allocator@H@std@@@std@@XZ
(0x6cbbb0).  Sret-thiscall: returns std::list<int> by value.  The
8507C8 twin runs the area gather itself (unlike the base
CProjectileArea::GetTargets 0x56FED0, which hops through the virtual
map member): GetAllInRange 0x46CD20 + GetAllInRangeBack 0x46D590 with
lineOfSight = 0, then a per-found-id pass over the projectile's own
hit map ([this+0x4c4] exe; ours exe-aligned at 0x4c4 since the
task-107 CProjectileArea fix -- exe reads the CMapPtrToPtr head at
member+4, ours the std::map head at member+0): forget-map walk
(skipped on the self-linked plant), per id a CMapPtrToPtr lookup +
operator[] modulus gate (id % m_nHitModulus == 0 emits), emitting one
list node per hit into the returned std::list<int>.

Waivers:
1.  VC6/MFC container machinery is one-sided inline_ok on the exe
    (CPtrList ctor 0x40A110 for the found list, CMapPtrToPtr
    GetNextAssoc 0x570C50, operator[] 0x570690, list node ctor
    0x55BB90, the value copy 0x517000, GetNext 0x5F9AA0 x3,
    CNode::CNode 0x5867D0, RemoveAt/FreeNode 0x55BB40, operator
    delete 0x7FC984, CPtrList dtor 0x7FB298); ours builds the same
    boundaries inline (VC10 STL) -- write-sequence divergence is the
    EXPECTED EQUAL(state) shape, the compared payload is the
    gir/gib call pair, the sret pointer in EAX and the final state.
2.  The exe forget-map walk (0x5763b5) is skipped by planting the
    map head self-linked ([maphead] == maphead -> je 0x576414), so
    0x570CC0/0x570780 never execute; the per-id lookup stub
    (0x570C50) always reports not-found (writes 0 into the next-pos
    out-param), which skips the erase arm at 0x57647a on both ids.
3.  Found ids ride the gathered CTypedPtrList through stub writes
    into the &list stack arg (gir stack slot 5 / gib stack slot 4):
    {vptr 0x847B78, list1, list2, 2} -- node shape {next@0, value@8}
    is walked identically by the exe loop and ours (which also frees
    both nodes via ??3 at teardown).
4.  The hit-map modulus gate: exe operator[] 0x570690 returns a
    fixed pointer P with [P] = Q and [Q+0x10] = 0 (the planted
    count), so 0 % m_nHitModulus == 0 emits for every id and the
    increment pass stores 1; ours reads the just-inserted map node's
    +0x14 count field (0 -> emit) -- same gate shape, different
    container reps.
5.  Ours' poison guards are fixture-neutralized: the _Mysize field
    behind m_targetHits (checked != 0xaaaaaaa -- ours-compiled
    displacement, not pinned here) is zero via the zeroed this blob,
    and the iterator-debugging sret
    guard `cmp dword [sret+4], 0x15555555 -> int3` is neutralized by
    planting [sret+4] = 0 (ours then uses that slot as _Mysize and
    increments it per emitted id).
6.  Ours-only inline_ok stubs: ??2 (the inlined list ctor's sentinel
    node, then per id three map nodes + one list node; rets
    scripted), ??3 (the found-list node walk), _Find_lower_bound
    (sret-thiscall: writes the fake _Tree_find_result {fakenode,
    fakenode, fakenode} into the sret arg and returns 'arg0'; the
    result node's nil flag byte at +0xD planted 1 so every lookup
    misses and inserts), and _Insert_node (returns the fresh node so
    ours' caller can store/read its +0x14 count).
7.  The returned list object (the sret slot at ESP0+0x40) is out of
    the compared state: it is a STACK address, so its writes classify
    'stack' (exempt) -- exe writes {byte0, node S2, 0} via the
    teardown nn call, ours writes {sentinel S0, _Mysize} inline;
    compared payload = call pair + EAX (sret on both sides).
8.  Exe SEH (fs:[0] push/pop) and ours' /GS cookie + SEH are TIB/
    stack traffic, exempt from the compare.

Fixture note: ours-side offsets (m_nRadius 0x2ae, m_posVertList
0x16, m_bCheckForNonSprites 0x300, m_pArea 0xea, m_targetHits
0x4c4, m_nHitModulus 0x4dc) are read live from the PDB via layout
and asserted against the listing-confirmed values; the exe-side
literals (0x2ae word range, 0x16 vertpos, 0xea area, 0x300
checkNS, 0x4c8 map head, 0x4dc modulus) are frozen from the exe
0x576310 listing.

Twin note: 0x56FED0 (base CProjectileArea::GetTargets) is the same
shape with lineOfSight = 1 and a virtual hop to its map member --
this case pins the los = 0 direct-call variant.

Second read (task 259), whole listing 0x576310-0x5765e5 against the
source (src/CProjectile.cpp, CProjectileArea8507C8::GetTargets): same,
no src change.  The two gather calls compare what is passed by
reference now (arg_dwords lanes: &m_pos {x,y}, m_targetType and the
first four bytes of the embedded BYTE m_terrainTable[16]; the pointer
tokens themselves stay masked).  Still NOT compared -- a fixture gap,
not a reading doubt:
- the forget walk 0x5763b5-0x576412 (exe CMapPtrToPtr assoc walk
  through 0x570cc0 / 0x570780, ours' std::map walk): the self-linked
  head plant skips it on both sides, so the erase arm 0x5763df and
  ours' erase never run;
- the hit-map found arm (0x576478 jne) and the modulus skip arm
  (0x5764c7 jne): every lookup answers not-found and the count is 0,
  so 0 % 1 emits for every id;
- the returned list's content and order (the sret is a stack address,
  waiver 7): the push_front order is read, not compared.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x576310 listing)
EXE_GIR = 0x46CD20
EXE_GIB = 0x46D590
EXE_LCT = 0x40A110
EXE_FE = 0x570C50
EXE_OP = 0x570690
EXE_NN = 0x55BB90
EXE_SP = 0x517000
EXE_GLN = 0x5F9AA0
EXE_CC = 0x5867D0
EXE_DAN = 0x55BB40
EXE_DL = 0x7FC984
EXE_ODL = 0x7FB298
EXE_LIST_VPTR = 0x847B78
EXE_RANGE_OFF = 0x2AE       # word
EXE_VERTPOS_OFF = 0x16
EXE_POS_OFF = 0x6           # CPoint m_pos (lea [esi+6] at 0x576366)
EXE_TERR_OFF = 0xD0         # BYTE m_terrainTable[16] (lea [esi+0xd0] at 0x576369)
EXE_TYPE_OFF = 0x2BE        # m_targetType (lea [esi+0x2be] at 0x576370)
EXE_AREA_OFF = 0xEA
EXE_CHECKNS_OFF = 0x300
EXE_MAPHEAD_OFF = 0x4C8
EXE_MODULUS_OFF = 0x4DC
RANGE_V = 0x1234
VERTPOS_V = 0x777
AREA_V = 0x4000
CHECKNS_V = 1
POS_X = 0x13572468
POS_Y = 0x24681357
TYPE_V = 0x3C3C5A5A
TERR_V = 0x0B0C0D0E

CASE = {
    'name': 'CProjectileArea8507C8::GetTargets',
    'short': 'twin GetTargets gathers area ids into the returned list',
    'exe': 0x576310,
    'ours': ('map',
             '?GetTargets@CProjectileArea8507C8@@UAE?AV?$list@HV?$allocator'
             '@H@std@@@std@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea8507C8',
    'this_size': 0x500,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gir_orig': EXE_GIR,
        'gir_ours': ('map',
                     '?GetAllInRange@CGameArea@@QAEXPAU__POSITION@@ABVCPoint@@'
                     'ABVCAIObjectType@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@'
                     'HH@Z'),
        'gib_orig': EXE_GIB,
        'gib_ours': ('map',
                     '?GetAllInRangeBack@CGameArea@@QAEXABVCPoint@@ABVCAIObject'
                     'Type@@FPBEAAV?$CTypedPtrList@VCPtrList@@PAH@@HHH@Z'),
        'flb_ours': ('map',
                     '??$_Find_lower_bound@H@?$_Tree@V?$_Tmap_traits@HHU?$less'
                     '@H@std@@V?$allocator@U?$pair@$$CBHH@std@@@2@$0A@@std@@@s'
                     'td@@IBE?AU?$_Tree_find_result@PAU?$_Tree_node@U?$pair@$$'
                     'CBHH@std@@PAX@std@@@1@ABH@Z'),
        'ins_ours': ('map',
                     '?_Insert_node@?$_Tree_val@U?$_Tree_simple_types@U?$pair'
                     '@$$CBHH@std@@@std@@@std@@QAEPAU?$_Tree_node@U?$pair@$$CB'
                     'HH@std@@PAX@2@U?$_Tree_id@PAU?$_Tree_node@U?$pair@$$CBHH'
                     '@std@@PAX@std@@@2@QAU32@@Z'),
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        # exe-only inline machinery (waivers 1/2/4)
        'lct_orig': EXE_LCT,
        'fe_orig': EXE_FE,
        'op_orig': EXE_OP,
        'nn_orig': EXE_NN,
        'sp_orig': EXE_SP,
        'gln_orig': EXE_GLN,
        'cc_orig': EXE_CC,
        'dan_orig': EXE_DAN,
        'dl_orig': EXE_DL,
        'odl_orig': EXE_ODL,
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    maphead = blk_alloc(8)
    pos = blk_alloc(4)
    pobj = blk_alloc(0x20)
    cntp = blk_alloc(4)
    gln_ret = blk_alloc(4)
    s1 = blk_alloc(0x10)
    n1 = blk_alloc(0x10)
    n2 = blk_alloc(0x10)
    s2 = blk_alloc(0x10)
    list1 = blk_alloc(0x10)
    list2 = blk_alloc(0x10)
    idp1 = blk_alloc(4)
    idp2 = blk_alloc(4)
    s0 = blk_alloc(0x10)        # ours' list<int> sentinel (ctor ??2)
    mna1 = blk_alloc(0x18)
    mnb1 = blk_alloc(0x18)
    mnc1 = blk_alloc(0x18)
    m1 = blk_alloc(0x10)
    mna2 = blk_alloc(0x18)
    mnb2 = blk_alloc(0x18)
    mnc2 = blk_alloc(0x18)
    m2 = blk_alloc(0x10)
    fakenode = blk_alloc(0x18)
    # the returned list object: a stack address ABOVE entry esp, so its
    # writes classify 'stack' and stay out of the state compare (waiver 7)
    sret = ESP0 + 0x40
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret, 4, 'val')])
    m.uc.mem_write(sret, pack('<I', sret))
    # neutralize ours' iterator-debugging int3 guard (waiver 5)
    m.uc.mem_write(sret + 4, pack('<I', 0))

    # this blob: projectile fields (exe literals frozen, ours live-PDB
    # asserted against the listing)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'CProjectileArea8507C8')
        range_off = cs['m_nRadius'][0]
        assert range_off == 0x2ae
        vertpos_off = cs['m_posVertList'][0]
        assert vertpos_off == 0x16
        checkns_off = cs['m_bCheckForNonSprites'][0]
        assert checkns_off == 0x300
        area_off = cs['m_pArea'][0]     # inherited: full-class offset
        assert area_off == 0xea
        maphead_off = cs['m_targetHits'][0]
        assert maphead_off == 0x4c4    # exe head-read 0x4c8 = member+4
        modulus_off = cs['m_nHitModulus'][0]
        assert modulus_off == 0x4dc    # exe-equal since the task-107 fix
        pos_off = cs['m_pos'][0]                   # CPoint
        type_off = cs['m_targetType'][0]           # CAIObjectType
        terr_off = cs['m_terrainTable'][0]         # BYTE m_terrainTable[16]
        assert type_off == EXE_TYPE_OFF and terr_off == EXE_TERR_OFF
    else:
        range_off = EXE_RANGE_OFF
        vertpos_off = EXE_VERTPOS_OFF
        checkns_off = EXE_CHECKNS_OFF
        area_off = EXE_AREA_OFF
        maphead_off = EXE_MAPHEAD_OFF
        modulus_off = EXE_MODULUS_OFF
        pos_off = EXE_POS_OFF
        type_off = EXE_TYPE_OFF
        terr_off = EXE_TERR_OFF

    m.uc.mem_write(this + pos_off, pack('<ii', POS_X, POS_Y))
    m.uc.mem_write(this + type_off, pack('<I', TYPE_V))
    m.uc.mem_write(this + terr_off, pack('<I', TERR_V))
    m.uc.mem_write(this + range_off, pack('<H', RANGE_V))
    m.uc.mem_write(this + vertpos_off, pack('<I', VERTPOS_V))
    m.uc.mem_write(this + checkns_off, pack('<I', CHECKNS_V))
    m.uc.mem_write(this + area_off, pack('<I', AREA_V))
    m.uc.mem_write(this + modulus_off, pack('<I', 1))
    m.uc.mem_write(this + maphead_off, pack('<I', maphead))

    # map head self-linked plant: skips the exe forget-map walk (waiver 2)
    m.uc.mem_write(maphead + 0, pack('<I', maphead))
    m.uc.mem_write(maphead + 4, pack('<I', maphead))
    # exe operator[] result: [cntp] = pobj, count at pobj+0x10 (waiver 4)
    m.uc.mem_write(cntp, pack('<I', pobj))
    # exe GetNext results self-planted so the caller's deref reads them back
    m.uc.mem_write(gln_ret, pack('<I', gln_ret))
    # exe node ctor results self-linked {+0,+4} (emit rewrites +4 then
    # derefs it)
    for node in (s1, n1, n2, s2):
        m.uc.mem_write(node + 0, pack('<I', node))
        m.uc.mem_write(node + 4, pack('<I', node))
    # ours' flb fake result node: nil flag at +0xD -> every lookup misses
    m.uc.mem_write(fakenode + 0xC, pack('<H', 0x0101))
    m.uc.mem_write(fakenode + 0x10, pack('<I', 0))
    m.uc.mem_write(fakenode + 0x14, pack('<I', 0))

    # gathered list: next at +0, LONG* value at +8 (waiver 3)
    m.uc.mem_write(list1 + 0, pack('<I', list2))
    m.uc.mem_write(list1 + 8, pack('<I', idp1))
    m.uc.mem_write(list2 + 0, pack('<I', 0))
    m.uc.mem_write(list2 + 8, pack('<I', idp2))
    m.uc.mem_write(idp1, pack('<I', inp['ids'][0] if inp['ids'] else 0))
    m.uc.mem_write(idp2, pack('<I', inp['ids'][1] if len(inp['ids']) > 1
                              else 0))

    # compared stub: GetAllInRange -- delivers the gathered list via
    # writes into the &found arg (raw slot 6 = stack arg 5).  raw:
    # area(this), vertpos, &pos, &type, range, terrain, &found,
    # lineOfSight, checkNS
    list_writes = [EXE_LIST_VPTR]
    if inp['ids']:
        list_writes += [list1, list2, len(inp['ids'])]
    else:
        list_writes += [0, 0, 0]
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gir_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, None, 0, 0, None, 0, 0, None, None],
                # by-reference / table lanes: &pos {x,y}, &type, table[0..3]
                'arg_dwords': {2: [0, 4], 3: [0], 5: [0]},
                'default': {'writes': [(5, list_writes)], 'ret': 0}})
    # compared stub: GetAllInRangeBack -- raw: area(this), &pos, &type,
    # range, terrain, &found (stack arg 4), 0, 0, checkNS
    m.add_stub({'name': 'CGameArea::GetAllInRangeBack', 'kind': 'code',
                'addr': addrs['gib_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [None, 0, 0, None, 0, 0, None, None, None],
                'arg_dwords': {1: [0, 4], 2: [0], 4: [0]},
                'default': {'writes': [(4, list_writes)], 'ret': 0}})

    if side == 'ours':
        # allocators + STL seam (waiver 6)
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['nw_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [s0, mna1, mnb1, m1, mnc1,
                             mna2, mnb2, m2, mnc2]})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # fake find result -> nil node -> insert path (waiver 6);
        # sret-thiscall: return the sret pointer
        m.add_stub({'name': 'std::map _Find_lower_bound', 'kind': 'code',
                    'addr': addrs['flb_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True, 'ret': 'arg0',
                    'default': {'writes': [(0, [fakenode, fakenode,
                                                fakenode])]}})
        m.add_stub({'name': 'std::map _Insert_node', 'kind': 'code',
                    'addr': addrs['ins_ours'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
                    'inline_ok': True,
                    'rets': [mna1, mnb1, mnc1, mna2, mnb2, mnc2]})
    else:
        # exe-only inline machinery (waivers 1/2/4: one-sided, inline_ok)
        # CTypedPtrList ctor: caller pushes 0xa, callee `ret 4`
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': addrs['lct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        # per-id lookup: not-found (next pos = 0) -> skip erase arm
        m.add_stub({'name': 'CMapPtrToPtr_GetNextAssoc', 'kind': 'code',
                    'addr': addrs['fe_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'default': {'writes': [(0, [0])], 'ret': 0}})
        # operator[]: fixed P with planted [P] = pobj (waiver 4)
        m.add_stub({'name': 'CMapPtrToPtr_operatorSubscript', 'kind': 'code',
                    'addr': addrs['op_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'default': {'ret': cntp}})
        # list node ctor: one plant per emit + the sret rebuild
        m.add_stub({'name': 'CList_Node_Construct', 'kind': 'code',
                    'addr': addrs['nn_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'rets': [s1, n1, n2, s2]})
        # node value copy (cdecl, caller pops 8)
        m.add_stub({'name': 'memcpy-ish value copy', 'kind': 'code',
                    'addr': addrs['sp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        # GetNext: returns the planted self-pointer R
        m.add_stub({'name': 'CList_GetNext', 'kind': 'code',
                    'addr': addrs['gln_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'default': {'ret': gln_ret}})
        m.add_stub({'name': 'CNode_Construct', 'kind': 'code',
                    'addr': addrs['cc_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CList_RemoveAt', 'kind': 'code',
                    'addr': addrs['dan_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CPtrList_Destruct', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})

    # unused blob pobj/pos kept for the exe operator[] deref shape;
    # pos is the stack-local &pos target, never dereferenced
    assert pobj and pos
    return m


W = dict(ids=[0x111, 0x222])

SETS = {
    # two gathered ids -> two emits (list nodes M1/M2 into the sret list)
    'gather-two': dict(W),
    # empty gather: no emit pass, only the ctor sentinel + sret rebuild
    'gather-empty': dict(ids=[]),
    # one gathered id -> one emit
    'gather-one': dict(ids=[0x111]),
}
