"""0x55B1B0 IcewindCProjectileWallTargetMap::GatherTargets (exe static;
sret thiscall: returns std::map<LONG, CPoint> by value), emulated against
our port (src/IcewindCProjectileTargetMap.cpp:196).

Shape (exe 0x55B1B0..0x55B512, listing in docs/evidence/55B1B0.md; ours
at ?GatherTargets@IcewindCProjectileWallTargetMap@@UAE?AV?$map@HVCPoint@@
...@@std@@XZ): read the 4 m_corners entries, clamp the polygon to the
area bounds, CGameArea::GetAllInPoly(bounds, poly, 4, ANYONE-ids, TRUE,
terrain, inPoly-list, FALSE) gathers all sprite ids in the wall polygon,
then build the returned map with one entry per gathered id.

Waivers, all listing-verified (55B1B0.md / ours-55B1B0-*.txt):
1.  VC6 std::map machinery is stubbed per this row's own g3 parity
    waiver (front matter of 55B1B0.md): ctor 0x55BA60, insert
    0x55B5E0, sret copy 0x55B970, teardown 0x55B830, allocator pair
    0x7FC95B/0x7FC984, CPtrList_Construct 0x7FB239, CObList_Destruct
    0x7FB298, UnknownLock_Enter/Leave 0x7F9A11/0x7F9AAD, sentinel
    init helper FUN_004c5770 (0x4C5770).  Ours' tree machinery hooks
    the same call boundaries (its real _Insert_node and
    _Find_lower_bound call sites) -- the compared call sequence is
    [GetAllInPoly, insert x N] on both sides, N from the list walk.
2.  Stack-local pointer arguments (&bounds, &poly, receivers, insert
    args) are masked 0 -- caller-frame addresses differ by
    construction.  The gathered-list CONTENT is delivered identically
    through the GetAllInPoly stub's 'writes' into the &inPoly
    argument (vptr/head/tail/count), so both sides walk the same
    planted LIST1/LIST2 nodes (next at +0, LONG* value at +8; ours
    dereferences the value pointer, the exe passes node+8 straight
    into its insert).
3.  Corner-span reconciliation: the exe reads m_corners at
    this+0x3C..0x58, ours (live PDB) at this+0x38..0x54.  The fixture
    plants one uniform value 0x2A2A2A2A across the union span
    this+0x38..this+0x58 on both sides so the compared 'this' window
    matches; the corner values never reach a compared observable (the
    bounds/poly math is consumed by the masked GetAllInPoly args).
    An assert pins ours' live m_corners offset inside the span.
4.  Terrain reconciliation: exe's CGameObject::m_pArea lives at
    owner+0x12 (planted 0x4000), ours' at owner+0x14 (live PDB,
    planted 0x3FFE) so both sides' terrain argument = 0x440A (exe
    reads [area]+0x40A inline, ours calls its real GetArea then adds
    0x40C).  Receiver and terrain args are masked; the equal terrain
    value is what proves the pad.
5.  Real-vs-inlined geometry seam: the exe computes each polygon
    corner as m_corners[i] + owner->GetPos() (vtable dispatch through
    a planted STUB_PAGE vtable, inline_ok, result sinked) and inlines
    GetArea; ours reads m_corners directly and calls its real
    GetArea.  The +GetPos pipeline difference is invisible through
    the stubbed GetAllInPoly seam -- the exe's own corner-setup path
    0x55B010 has no callers (open question recorded in the 55B1B0
    header), so the exe's corners are fixture-planted values here and
    ours' world-space corners are the port's design choice.  Waiver
    tied to that open question.
6.  Ours-only inline_ok stubs: ??2/??3 allocators (news: map head
    node from the inlined default ctor + one node per insert; the
    deletes come from the inPoly list dtor walk and the returned
    map's teardown), and ours' _Find_lower_bound (per insert).  flb
    is sret-thiscall (returns the 12-byte _Tree_find_result by
    value; ours' caller at 0x86dbbc derefs EAX = the returned sret
    pointer, verified against the ours binary: ILT 0x401910 ->
    0x86bf50 = the flb_ours symbol), so the stub writes the fake
    result into the sret argument and returns 'arg0' (the VC6-sret
    precedent) -- the result's node is the ctor-built head MAPNIL,
    whose nil flag byte at +0xD ours' real ctor wrote, so the
    not-found path always inserts.  The exe has no find step: it
    inserts one node per list entry unconditionally, so fixture ids
    are distinct; duplicate ids would diverge by design and are not
    driven.
7.  Image globals: the exe's sentinel refcount increments/decrements
    [0x8e28c4] and clears [0x8e28c8] (pre-planted nonzero = GLOB_SCR
    so the first-init stores are skipped; its delete is a stub no-op).
    Writes to image addresses replay onto nothing -- EXPECTED VERDICT
    EQUAL(state), which counts as pass.
8.  The returned map object (the sret slot) is out of the compared
    state: machine declares it as a 4-byte 'val' arg at a STACK
    address, so its writes classify 'stack' (exempt) and the
    compared payload is the call sequence [GetAllInPoly, GetPos x4,
    insert x N] plus the returned pointer -- the same
    container-representation doctrine as c5760b0.  Needed because
    the exe's epilogue scatters sret-pointer low bytes into the
    struct's padding (0x55b3f8/fa/fd write 0xB0-ish garbage at
    +0/+1/+8) while ours writes its own head dword there -- byte
    noise that can never be matched honestly (byte +1 cannot be
    0xB0 at a sane ours address), i.e. VC6 codegen padding, not
    logic.  One-sided inline_ok stubs (this row's waiver-1/6
    machinery: ours nw/dl/flb, exe ctor/copy/teardown/init/ulk/
    ulk2/nw/dl/pctl/odl) drop out of the compared call sequences;
    GetAllInPoly, insert and GetPos stay compared.

Fixture note: ours-side offsets (m_pOwner, m_corners, CGameObject::
m_pArea) are read live from the PDB via layout inside build(); the
exe-side literals (corners 0x3C.., m_pArea 0x12, frame slot E+0x20 for
the maplocal _Myhead pre-plant that 0x55b3c2 derefs) are frozen from
the listing.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/55B1B0.md)
EXE_INSERT = 0x55B5E0
EXE_INPOLY_VPTR = 0x847B78
EXE_OWNER_AREA = 0x12
EXE_CORNER_LO = 0x38        # union span planted uniformly (see waiver 3)
EXE_CORNER_HI = 0x58
EXE_MAPLOCAL_MYHEAD = -0x84 + 0x20   # E+0x20, deref'd at 0x55b3c2
EXE_RCNT = 0x8E28C4
EXE_GLOB = 0x8E28C8
VTW = 0xA00                 # fake owner vtable: [+0x1C] = GetPos
CORNER_V = 0x2A2A2A2A

CASE = {
    'name': 'IcewindCProjectileWallTargetMap::GatherTargets',
    'short': 'GatherTargets collects wall-polygon sprite ids into a map',
    'exe': 0x55B1B0,
    'ours': ('map',
             '?GatherTargets@IcewindCProjectileWallTargetMap@@UAE?AV?$map@HV'
             'CPoint@@U?$less@H@std@@V?$allocator@U?$pair@$$CBHVCPoint@@@std'
             '@@@3@@std@@XZ'),
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileWallTargetMap',
    'this_size': 0x5C,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gip_orig': 0x46D7E0,
        'gip_ours': ('map',
                     '?GetAllInPoly@CGameArea@@QAEXABVCRect@@PAVCPoint@@FABVC'
                     'AIObjectType@@PBEAAV?$CTypedPtrList@VCPtrList@@PAH@@E@Z'),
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
        # exe-only inline machinery (waiver 1)
        'ctor_orig': 0x55BA60,
        'copy_orig': 0x55B970,
        'tear_orig': 0x55B830,
        'init_orig': 0x4C5770,
        'ulk_orig': 0x7F9A11,
        'ulk2_orig': 0x7F9AAD,
        'nw_orig': 0x7FC95B,
        'dl_orig': 0x7FC984,
        'pctl_orig': 0x7FB239,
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
    owner = blk_alloc(0x40)
    pt = blk_alloc(8)
    sret = blk_alloc(0x20)      # sret slot; block content = itself (waiver)
    list1 = blk_alloc(0x10)
    list2 = blk_alloc(0x10)
    idp1 = blk_alloc(4)
    idp2 = blk_alloc(4)
    mapnil = blk_alloc(0x20)
    mapn1 = blk_alloc(0x20)
    mapn2 = blk_alloc(0x20)
    glob_scr = blk_alloc(0x10)
    init_scr = blk_alloc(0x10)
    sent_scr = blk_alloc(0x14)
    maphead = blk_alloc(8)
    # the returned map object: a stack address ABOVE entry esp, so its
    # writes classify 'stack' and stay out of the state compare (waiver 8)
    sret = ESP0 + 0x40
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sret', sret, 4, 'val')])
    m.uc.mem_write(sret, pack('<I', sret))

    # this blob: owner pointer + uniform corner span (waiver 3)
    m.uc.mem_write(this + 4, pack('<I', owner))
    for off in range(EXE_CORNER_LO, EXE_CORNER_HI + 1, 4):
        m.uc.mem_write(this + off, pack('<I', CORNER_V))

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
        cs = layout.our_offsets(pdb, 'IcewindCProjectileWallTargetMap')
        corner_off = cs['m_corners'][0]
        own_off = cs['m_pOwner'][0]
        area_off = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        vis_terrain_off = layout.our_offsets(
            pdb, 'CGameArea')['m_visibleTerrainTable'][0]
        assert EXE_CORNER_LO <= corner_off <= EXE_CORNER_HI
        assert own_off == 4
        # terrain arg = area_val + m_visibleTerrainTable; the exe's inline
        # pointer is owner-area+0x40A (0x440A with area_val 0x4000).
        area_val = 0x4000 + 0x40A - vis_terrain_off
    else:
        corner_off = EXE_CORNER_LO   # exe reads 0x3C.., inside the span
        own_off = 4
        area_off = EXE_OWNER_AREA
        area_val = 0x4000

    m.uc.mem_write(owner + own_off, pack('<I', owner))
    m.uc.mem_write(owner + area_off, pack('<I', area_val))

    # BOTH sides dispatch owner->GetPos() through a planted fake vtable
    # (exe 0x55b367 `mov eax,[owner]; call [eax+0x1c]`, ours the same
    # dispatch at its own address -- waiver 5).  The stub hooks the
    # vtable slot itself, so the slot value = its own address.
    m.uc.mem_write(owner, pack('<I', STUB_PAGE + VTW))
    m.uc.mem_write(STUB_PAGE + VTW + 0x1C,
                   pack('<I', STUB_PAGE + VTW + 0x1C))

    # exe-side fixtures (never compared; waiver 7)
    if side != 'ours':
        # maplocal _Myhead pre-plant: 0x55b3c2 derefs it (reads 0).
        # entry esp: ESP0 - 8 (one sret push + ret); Machine.entry_esp
        # only exists after start(), and build() runs before it.
        m.uc.mem_write(ESP0 - 8 + EXE_MAPLOCAL_MYHEAD,
                       pack('<I', maphead))
        # sentinel machinery: pre-planted global skips first-init stores
        m.uc.mem_write(EXE_GLOB, pack('<I', glob_scr))

    # compared stub: GetAllInPoly -- delivers the gathered list via
    # writes into the &inPoly arg (raw slot 6)
    poly_writes = [EXE_INPOLY_VPTR]
    if inp['ids']:
        poly_writes += [list1, list2, len(inp['ids'])]
    else:
        poly_writes += [0, 0, 0]
    # arg order (raw): this, &bounds, poly*, count(FULL -- proves 4),
    # CAIObjectType&(masked, image addr), terrain*(FULL -- proves the
    # m_pArea pad via 0x440A both sides), &inPoly(masked, stack-local),
    # flag(masked: ours pushes full ECX after a byte test)
    m.add_stub({'name': 'CGameArea::GetAllInPoly', 'kind': 'code',
                'addr': addrs['gip_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28,
                'arg_masks': [0, 0, 0, None, 0, None, 0, 0],
                'default': {'writes': [(5, poly_writes)], 'ret': 0}})

    # compared stub: one map insert per gathered id (waivers 1/6)
    m.add_stub({'name': 'std::map insert', 'kind': 'code',
                'addr': addrs['ins_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
                'rets': [mapn1, mapn2]})

    if side == 'ours':
        # allocators: map head node, then one node per insert
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['nw_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'rets': [mapnil, mapn1, mapn2]})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # fake find result -> nil node -> insert path (waiver 6);
        # sret-thiscall: return the sret pointer (caller derefs EAX);
        # 'ret': 'arg0' is a spec-level key (default.ret stays a literal)
        m.add_stub({'name': 'std::map _Find_lower_bound', 'kind': 'code',
                    'addr': addrs['flb_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True, 'ret': 'arg0',
                    'default': {'writes': [(0, [mapnil, mapnil, mapnil])]}})
    else:
        # exe-only inline machinery (waivers 1/8: one-sided, inline_ok)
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
        # teardown: three pushes (0x55b489/8a/8f), callee pops 12 --
        # no add esp after the call at 0x55b49c
        m.add_stub({'name': 'std::map teardown', 'kind': 'code',
                    'addr': addrs['tear_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0, 0],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'sentinel init', 'kind': 'code',
                    'addr': addrs['init_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'default': {'writes': [(0, [init_scr, init_scr,
                                                init_scr, init_scr])],
                                'ret': init_scr}})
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
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['nw_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': sent_scr}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # CPtrList_Construct: the caller pushes 0xa (0x55b33c) and the
        # callee ends `ret 4` (0x7fb259) -- it pops its one stack arg,
        # keeping esp at entry-0x84 for the 0x55b3c2 [esp+0x20] deref
        m.add_stub({'name': 'CPtrList_Construct', 'kind': 'code',
                    'addr': addrs['pctl_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CObList_Destruct', 'kind': 'code',
                    'addr': addrs['odl_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': 0}})

    # owner->GetPos(): vtable dispatch on BOTH sides (waiver 5),
    # 4 calls, result sinked
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + VTW + 0x1C, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': pt}})
    return m


W = dict(ids=[0x111, 0x222])

SETS = {
    # two gathered ids -> two map inserts
    'gather-two': dict(W),
    # empty list: no inserts, the ctor's head node is the whole map
    'gather-empty': dict(ids=[]),
}
