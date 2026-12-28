"""0x55AD90 IcewindCProjectileTargetMap::GatherTargets (exe static;
sret thiscall: returns std::map<LONG, CPoint> by value), emulated against
our port (src/IcewindCProjectileTargetMap.cpp, ours VA 0x8685e0 in the
linked RelWithDebInfo image).  Wall twin: c55b1b0.py (same machinery,
polygon arm replaced by the two-range gather).

Shape (exe 0x55AD90..0x55AF3A): construct a local CTypedPtrList gather
list (CPtrList_Construct 0x40a110, restamp 0x847b78); owner =
this->m_pOwner, area read INLINE at [owner+0x12]; range query #1
CGameArea::GetAllInRange 0x46CD20(vertpos, pos, ANYONE 0x8c7748, range
word [this+0x32], terrain owner+0xD0, &list, 1, 0) fed by the owner
vcall pair GetPos [eax+0x1c] / GetVertListPos [eax+0x20]; range query
#2 GetAllInRangeBack 0x46D590(pos, ANYONE, range, terrain, &list, 1,
0, 0) fed by GetPos alone; then build the returned map with one entry
per gathered id (insert 0x55B5E0 over the list walk), NRVO-copy the
local map into the sret (0x55B970), tear the local down (0x55B830 +
operator delete 0x7fc984), release the UnknownLock (0x7f9a11/0x7f9aad)
and destruct the gather list (CObList_Destruct 0x7FB298).

Waivers, all listing-verified (exe 0x55AD90 / ours 0x8685e0 listings):
1.  VC6 std::map machinery is stubbed per the wall twin's g3 parity
    waiver (front matter of 55B1B0.md): list ctor 0x40A110, map ctor
    0x55BA60 (called twice), sret copy 0x55B970, teardown 0x55B830,
    operator delete 0x7FC984, UnknownLock_Enter/Leave
    0x7F9A11/0x7F9AAD, CObList_Destruct 0x7FB298.  Ours builds the
    same boundaries INLINE (map nil-head new + node news + ??3
    teardown walk): its real _Insert_node stays COMPARED, its
    _Find_lower_bound / ??2 / ??3 are ours-only inline_ok -- the
    compared call sequence is [GetPos, GetVertListPos, GetAllInRange,
    GetPos, GetAllInRangeBack, insert x N] on both sides, N from the
    list walk.
2.  Stack-local pointer arguments (&list, insert args, receivers) are
    masked 0 -- caller-frame addresses differ by construction.  The
    gathered-list CONTENT is delivered identically through the
    GetAllInRange / GetAllInRangeBack stubs' 'writes' into the &list
    argument (vptr/head/tail/count), so both sides walk the same
    planted LIST1/LIST2 nodes (next at +0, LONG* value at +8; the KEY
    is the raw stored pointer on BOTH sides: read inside the stubbed
    insert callee 0x55B5E0 at 0x55b608 `mov eax,[ebx]` with ebx =
    arg3 = node+8 (MFC CNode data), then stored into the new tree
    node by the 4-byte helper 0x517000 (*(newnode+0xC) = *(node+8) --
    the mapped CPoint stays uninit heap and CollectDueStrikes
    (src/IcewindCProjectileTargetMap.cpp:44-54) only touches keys);
    ours keys the same pointer via (LONG)(INT_PTR)GetNext(pos).  The
    exe's arg2 = *(_Myhead) deref is the VC6 insert hint node, NOT
    the key (earlier note claiming a 'junk key' from it was wrong).
    Both insert args stay masked, so the emu never compares keys).
3.  m_nRange reconciliation: exe reads word [this+0x32]
    (0x55add0/0x55ae18), ours word [this+0x2A] (live PDB probe,
    asserted).  Both zero-extend into the range arg, which stays
    UNMASKED (0x1234 planted) -- the equal raw range proves the pad.
4.  Area/terrain seam: the exe reads area INLINE at [owner+0x12] and
    passes terrain = owner+0xD0; ours calls its real
    CGameObject::GetArea (unstubbed, unlogged) and adds 0xEC.  The
    area VALUE (gir/gib receiver, masked) and terrain ADDRESSES
    (masked) are never compared; the owner block is 0x100 bytes so
    both terrain offsets fall inside a declared region.
5.  ANYONE-object-type constants differ per image (exe 0x8c7748,
    ours 0xEC5030) -- masked insert/query arg.
6.  Owner vcall pair: BOTH sides dispatch owner->GetPos [vt+0x1C]
    and owner->GetVertListPos [vt+0x20] through a planted STUB_PAGE
    fake vtable (replaces ours' real vptr too), slots self-pointing,
    stubs hook the slot addresses; results are the PT / VPOS blocks,
    passed as UNMASKED query args (same block addresses both sides).
7.  Ours-only inline_ok stubs: ??2 (news: map head node from the
    inlined default ctor + one node per insert; rets scripted) and
    ??3 (the teardown node walks).  flb is sret-thiscall (returns the
    12-byte _Tree_find_result by value; ours' caller at 0x868727
    derefs EAX = the returned sret pointer), so the stub writes the
    fake result into the sret argument and returns 'arg0' (VC6-sret
    precedent) -- the result's node is the ctor-built head MAPNIL,
    whose nil flag byte at +0xD ours' real inline ctor wrote
    (word 0x0101 at +0xC), so the not-found path always inserts.  The
    exe inserts one node per list entry unconditionally, so fixture
    ids are distinct.
8.  Image globals: the exe's UnknownLock decrements [0x8e28c4]
    (pre-planted 2 so the dec -> 1 takes the jne and skips the
    first-init global read at 0x8e28c8); ours has no lockit.  Writes
    to image addresses replay onto nothing -- EXPECTED VERDICT
    EQUAL(state), which counts as pass.
9.  The returned map object (the sret slot) is out of the compared
    state: machine declares it as a 4-byte 'val' arg at a STACK
    address, so its writes classify 'stack' (exempt) and the compared
    payload is the call sequence plus the returned pointer -- the
    same container-representation doctrine as c55b1b0/c5760b0
    (exe NRVO-copies a local map, ours builds directly in the sret).
    One-sided inline_ok stubs (waivers 1/7) drop out of the compared
    call sequences; GetAllInRange, GetAllInRangeBack, insert, GetPos
    and GetVertListPos stay compared.
10. Ours' MSVC iterator-debugging guard `cmp dword [sret+4],
    0x9249249 -> int3` (0x86873e) is fixture-neutralized by planting
    [sret+4] = 0; the exe has no such path.

Fixture note: ours-side offsets (m_pOwner, m_nRange, CGameObject::
m_pArea) are read live from the PDB via layout inside build(); the
exe-side literals (m_nRange 0x32, m_pArea 0x12, frame slot E-0x34 for
the maplocal _Myhead pre-plant that 0x55ae60 derefs) are frozen from
the listing.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (exe 0x55AD90 listing)
EXE_GIR = 0x46CD20
EXE_GIB = 0x46D590
EXE_INSERT = 0x55B5E0
EXE_LIST_VPTR = 0x847B78
EXE_OWNER_AREA = 0x12
EXE_RANGE_OFF = 0x32
EXE_MAPLOCAL_MYHEAD = -0x34   # E-0x34 = steady esp+0x1c, deref'd 0x55ae60
EXE_RCNT = 0x8E28C4
VTW = 0xA00                   # fake owner vtable: [+0x1C] GetPos, [+0x20]
RANGE_V = 0x1234

CASE = {
    'name': 'IcewindCProjectileTargetMap::GatherTargets',
    'short': 'GatherTargets collects range-query sprite ids into a map',
    'exe': 0x55AD90,
    'ours': ('map',
             '?GatherTargets@IcewindCProjectileTargetMap@@UAE?AV?$map@HV'
             'CPoint@@U?$less@H@std@@V?$allocator@U?$pair@$$CBHVCPoint@@@std'
             '@@@3@@std@@XZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileTargetMap',
    'this_size': 0x40,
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
        'ins_orig': EXE_INSERT,
        'ins_ours': ('map',
                     '?_Insert_node@?$_Tree_val@U?$_Tree_simple_types@U?$pair'
                     '@$$CBHVCPoint@@@std@@@std@@@std@@QAEPAU?$_Tree_node@U?$'
                     'pair@$$CBHVCPoint@@@std@@PAX@2@U?$_Tree_id@PAU?$_Tree_no'
                     'de@U?$pair@$$CBHVCPoint@@@std@@PAX@std@@@2@QAU32@@Z'),
        'flb_ours': ('map',
                     '??$_Find_lower_bound@H@?$_Tree@V?$_Tmap_traits@HVCPoint@'
                     '@U?$less@H@std@@V?$allocator@U?$pair@$$CBHVCPoint@@@std@'
                     '@@3@$0A@@std@@@std@@IBE?AU?$_Tree_find_result@PAU?$_Tree'
                     '_node@U?$pair@$$CBHVCPoint@@@std@@PAX@std@@@1@ABH@Z'),
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        # exe-only inline machinery (waivers 1/8)
        'lct_orig': 0x40A110,
        'ctor_orig': 0x55BA60,
        'copy_orig': 0x55B970,
        'tear_orig': 0x55B830,
        'ulk_orig': 0x7F9A11,
        'ulk2_orig': 0x7F9AAD,
        'dl_orig': 0x7FC984,
        'odl_orig': 0x7FB298,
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
    owner = blk_alloc(0x100)    # terrain exe +0xD0 / ours +0xEC inside
    pt = blk_alloc(8)
    vpos = blk_alloc(4)
    list1 = blk_alloc(0x10)
    list2 = blk_alloc(0x10)
    idp1 = blk_alloc(4)
    idp2 = blk_alloc(4)
    mapnil = blk_alloc(0x20)
    mapn1 = blk_alloc(0x20)
    mapn2 = blk_alloc(0x20)
    maphead = blk_alloc(8)
    # the returned map object: a stack address ABOVE entry esp, so its
    # writes classify 'stack' and stay out of the state compare (waiver 9)
    sret = ESP0 + 0x40
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret, 4, 'val')])
    m.uc.mem_write(sret, pack('<I', sret))
    # neutralize ours' iterator-debugging int3 guard (waiver 10)
    m.uc.mem_write(sret + 4, pack('<I', 0))

    # this blob: owner pointer + planted m_nRange (waiver 3)
    m.uc.mem_write(this + 4, pack('<I', owner))

    # gathered list: next at +0, LONG* value at +8 (waiver 2)
    m.uc.mem_write(list1 + 0, pack('<I', list2))
    m.uc.mem_write(list1 + 8, pack('<I', idp1))
    m.uc.mem_write(list2 + 0, pack('<I', 0))
    m.uc.mem_write(list2 + 8, pack('<I', idp2))
    m.uc.mem_write(idp1, pack('<I', inp['ids'][0] if inp['ids'] else 0))
    m.uc.mem_write(idp2, pack('<I', inp['ids'][1] if len(inp['ids']) > 1
                              else 0))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cs = layout.our_offsets(pdb, 'IcewindCProjectileTargetMap')
        range_off = cs['m_nRange'][0]
        own_off = cs['m_pOwner'][0]
        assert own_off == 4
        area_off = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
    else:
        range_off = EXE_RANGE_OFF
        own_off = 4
        area_off = EXE_OWNER_AREA

    m.uc.mem_write(this + range_off, pack('<H', RANGE_V))
    m.uc.mem_write(owner + own_off, pack('<I', owner))
    m.uc.mem_write(owner + area_off, pack('<I', 0x4000))

    # BOTH sides dispatch owner->GetPos [vt+0x1C] / GetVertListPos
    # [vt+0x20] through a planted fake vtable (exe 0x55adf4/0x55adfc,
    # ours 0x868686/0x868690 -- waiver 6).  The stubs hook the vtable
    # slots themselves, so each slot value = its own address.
    m.uc.mem_write(owner, pack('<I', STUB_PAGE + VTW))
    m.uc.mem_write(STUB_PAGE + VTW + 0x1C,
                   pack('<I', STUB_PAGE + VTW + 0x1C))
    m.uc.mem_write(STUB_PAGE + VTW + 0x20,
                   pack('<I', STUB_PAGE + VTW + 0x20))

    # exe-side fixtures (never compared; waiver 8)
    if side != 'ours':
        # maplocal _Myhead pre-plant: 0x55ae60 derefs it as the insert
        # hint arg2 (arg1-style caller-frame slot; never the key -- the
        # key is [arg3] = *(node+8) read inside the stubbed callee).
        # entry esp: ESP0 - 8 (one sret push + ret); steady esp =
        # entry - 0x50 (3 SEH pushes + sub 0x34 + 4 reg pushes), and
        # the slot is [esp+0x1c] at steady.
        m.uc.mem_write(ESP0 - 8 + EXE_MAPLOCAL_MYHEAD,
                       pack('<I', maphead))
        # sentinel refcount: 2 -> dec -> 1 -> jne skips the first-init
        # global read at 0x8e28c8
        m.uc.mem_write(EXE_RCNT, pack('<I', 2))

    # compared stub: GetAllInRange -- delivers the gathered list via
    # writes into the &list arg (raw slot 6 = stack arg 5)
    list_writes = [EXE_LIST_VPTR]
    if inp['ids']:
        list_writes += [list1, list2, len(inp['ids'])]
    else:
        list_writes += [0, 0, 0]
    # arg order (raw): this, vertpos, pos, ANYONE(masked, image addr),
    # range(FULL -- proves the m_nRange pad), terrain(masked, stack
    # pad), &list(masked, stack-local), flag 1, flag 0
    m.add_stub({'name': 'CGameArea::GetAllInRange', 'kind': 'code',
                'addr': addrs['gir_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [0, None, None, 0, None, 0, 0, None, None],
                'default': {'writes': [(5, list_writes)], 'ret': 0}})
    # compared stub: GetAllInRangeBack -- raw: this, pos, ANYONE,
    # range, terrain, &list (stack arg 4), 1, 0, 0
    m.add_stub({'name': 'CGameArea::GetAllInRangeBack', 'kind': 'code',
                'addr': addrs['gib_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 32,
                'arg_masks': [0, None, 0, None, 0, 0, None, None, None],
                'default': {'writes': [(4, list_writes)], 'ret': 0}})

    # compared stub: one map insert per gathered id (waivers 1/7)
    m.add_stub({'name': 'std::map insert', 'kind': 'code',
                'addr': addrs['ins_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
                'rets': [mapn1, mapn2, mapn1, mapn2]})

    if side == 'ours':
        # allocators: map head node, then one node per insert (waiver 7)
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['nw_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [mapnil, mapn1, mapn2, mapn1, mapn2]})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # fake find result -> nil node -> insert path (waiver 7);
        # sret-thiscall: return the sret pointer (caller derefs EAX);
        # 'ret': 'arg0' is a spec-level key (default.ret stays a literal)
        m.add_stub({'name': 'std::map _Find_lower_bound', 'kind': 'code',
                    'addr': addrs['flb_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True, 'ret': 'arg0',
                    'default': {'writes': [(0, [mapnil, mapnil, mapnil])]}})
    else:
        # exe-only inline machinery (waivers 1/8: one-sided, inline_ok)
        # list ctor: caller pushes 0xa (0x55adb0), callee `ret 4`
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': addrs['lct_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'std::map ctor', 'kind': 'code',
                    'addr': addrs['ctor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'std::map copy-to-sret', 'kind': 'code',
                    'addr': addrs['copy_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        # teardown: three pushes (0x55aeb4..0x55aec0), callee pops 12
        m.add_stub({'name': 'std::map teardown', 'kind': 'code',
                    'addr': addrs['tear_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'UnknownLock::Enter', 'kind': 'code',
                    'addr': addrs['ulk_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'UnknownLock::Leave', 'kind': 'code',
                    'addr': addrs['ulk2_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CObList_Destruct', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})

    # owner vcall pair on BOTH sides (waiver 6), results sinked into
    # the unmasked query args
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VTW + 0x1C, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': pt}})
    m.add_stub({'name': 'CGameObject::GetVertListPos', 'kind': 'code',
                'addr': STUB_PAGE + VTW + 0x20, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': vpos}})
    return m


W = dict(ids=[0x111, 0x222])

SETS = {
    # two gathered ids -> two map inserts
    'gather-two': dict(W),
    # empty list: no inserts, the ctor's head node is the whole map
    'gather-empty': dict(ids=[]),
}
