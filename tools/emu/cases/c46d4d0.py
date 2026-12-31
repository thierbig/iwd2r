"""Emulation case for exe CGameArea::GetCountInPoly 0x46D4D0.

Loop over m_lVertSort (exe this+0x996): per node read id at node+8 and
next at node+0; GetShare(id, THREAD_ASYNCH, &out, INFINITE) on the
object array at m_pGame+0x372C (exe m_pGame at this+0x234); rc ==
SUCCESS byte 0x85186C gates the body: virtual GetPos (vcall slot
+0x1C, exe 0x46d526) -> POINT* derefed to (x,y) -> user32 PtInRect
IAT 0x8474F8 (rect*, x, y); hit gates virtual GetAIType (vcall slot
+0x10, exe 0x46d54a; its OfType args &type,0,0 are pre-pushed before
the GetAIType vcall and consumed by CAIObjectType::OfType 0x40AFE0,
thiscall this=aiType) -> count++.  ReleaseShare runs on every
SUCCESS node, fail nodes release nothing.

Conventions:
1.  The object array receiver is compared for real (c405a10 class):
    ours' m_pGame slot carries game+pad with pad = exe 0x372C minus
    the live CInfGame::m_cObjectArray offset so ours' real out-of-line
    CInfGame::GetObjectArray (lea eax,[ecx+m_cObjectArray]) lands on
    the exe's inlined game+0x372C receiver; nothing derefs it further
    (GetShare/ReleaseShare are stubbed).
2.  GetShare/ReleaseShare seam (c405a10 class): the THREAD_ASYNCH
    byte slot is masked 0xFF (register dirt differs), the &pObject
    slot is masked 0 and the stub delivers the fake object pointer
    INTO that slot via 'writes'; SUCCESS/SHARED/DENIED/
    THREAD_ASYNCH byte globals are planted on both sides (exe
    0x85186C/0x851870/0x851871/0x851873); the stub rc is 0 == the
    planted SUCCESS on both sides.
3.  Virtual seam on the fake shared object: each side gets a
    synthetic vtable in scratch.  The exe side places the GetPos /
    GetAIType thunks at the exe's frozen slots +0x1C / +0x10
    (listing 0x46d526 / 0x46d54a); the ours side scans ours' real
    CGameObject vtable (map ??_7CGameObject@@6B@, read live from the
    mapped image) for the map-resolved ?GetPos@CGameObject@@ /
    ?GetAIType@CGameObject@@ addresses and places the same-named
    thunks at whatever slots ours' build actually uses.  Both thunks
    and all pad slots carry a bare ret.  GetPos/GetAIType stubs
    return scratch POINT / CAIObjectType blobs (same address both
    sides; the caller derefs the POINT blob for real on both sides).
4.  PtInRect seam: both sides reach user32 through their IAT (exe
    call [0x8474F8] 0x46d535; ours via the real CRect::PtInRect
    member over the planted rect blob), stubbed name-matched with
    all three args compared (rect blob address, x, y) and the
    inclusive-left/exclusive-right result computed from the planted
    rect and point.
5.  OfType seam: stubbed name-matched (exe 0x40AFE0 / ours
    ?OfType@CAIObjectType@@QBEHABV1@HH@Z); this (aiType blob) and
    the &type argument (a scratch CAIObjectType blob passed as
    arg 1 of GetCountInPoly) are the same address on both sides and
    compared for real, the two FALSE bytes are compared, and the
    BOOL result comes from the set.
6.  List layout: MFC CPtrList nodes (next +0, data +8), planted in
    scratch with distinct ids; ours' m_lVertSort offset is read live
    from the PDB, the exe keeps 0x996.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/46D4D0-asm.txt)
EXE_LIST_HEAD = 0x996    # CGameArea m_lVertSort
EXE_PGAME = 0x234        # CGameArea m_pGame
EXE_ARRAY_OFF = 0x372C   # CInfGame m_cObjectArray
EXE_VT_GETPOS = 0x1C     # vtable slot of GetPos (slot 7)
EXE_VT_GETAITYPE = 0x10  # vtable slot of GetAIType (slot 4)

CASE = {
    'name': 'CGameArea::GetCountInPoly',
    'short': 'GetCountInPoly counts poly objects of a type in a rect',
    'exe': 0x46D4D0,
    'ours': 'CGameArea::GetCountInPoly',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',       # count in EAX
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'pir_orig': 0x8474F8,   # user32 PtInRect IAT slot
        'pir_ours': ('map', '__imp__PtInRect@12'),
        'oft_orig': 0x40AFE0,
        'oft_ours': ('map', '?OfType@CAIObjectType@@QBEHABV1@HH@Z'),
        'gp_ours': ('map', '?GetPos@CGameObject@@UAEAAVCPoint@@XZ'),
        'gat_ours': ('map', '?GetAIType@CGameObject@@UAEABVCAIObjectType@@XZ'),
        'vt_ours': ('map', '??_7CGameObject@@6B@'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from unicorn import UcError   # lazy: module must import without emu-venv
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    unpack = struct.unpack_from

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x10)      # token CInfGame, only address math
    obj = blk_alloc(0x8)        # fake shared object (vptr only)
    # one POINT blob per node: 'pts' (ret-scripted GetPos/PtInRect) lets a
    # mid-loop node MISS while later nodes still count
    pts_in = inp.get('pts') or [inp['pt']]
    pts = [blk_alloc(0x8) for _ in pts_in]
    ai = blk_alloc(0x10)        # CAIObjectType delivered by GetAIType
    typeb = blk_alloc(0x10)     # the `type` argument blob
    rectb = blk_alloc(0x10)     # the rBounding argument blob
    nodes = [blk_alloc(0x10) for _ in range(inp['count'])]
    vt = blk_alloc(0x80)        # synthetic vtable (32 slots)
    pad = blk_alloc(0x4)        # bare-ret pad for unused slots
    gp_thunk = blk_alloc(0x4)
    gat_thunk = blk_alloc(0x4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('rect', rectb, 4, 'ref'), ('type', typeb, 4, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # m_lVertSort names the embedded CPtrList subobject (vptr slot);
        # the walked head pointer is its m_pNodeHead field -- live ours-side
        # offsets, no literal
        head_rel = (layout.nested_offset(pdb, 'CGameArea', ('m_lVertSort',))
                    + layout.our_offsets(pdb, 'CPtrList')['m_pNodeHead'][0])
        pg_rel = layout.nested_offset(pdb, 'CGameArea', ('m_pGame',))
        arr_rel = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - arr_rel
        # route ours' vcalls live: scan ours' real CGameObject vtable
        # (mapped image) for the map-resolved GetPos/GetAIType slots;
        # incremental-link slots hold jmp thunks, so unwrap E9 rel32
        def thunk_target(v):
            try:
                b = m.uc.mem_read(v, 5)
            except UcError:
                return None     # slot value unmapped (past vtable end): skip
            if b[0] == 0xE9:
                return (v + 5 + unpack('<i', b, 1)[0]) & 0xFFFFFFFF
            return v

        gp_addr = addrs['gp_ours']
        gat_addr = addrs['gat_ours']
        vt_base = addrs['vt_ours']
        gp_slot = gat_slot = None
        for k in range(32):
            v = unpack('<I', m.uc.mem_read(vt_base + 4 * k, 4))[0]
            if thunk_target(v) == gp_addr:
                gp_slot = k
            elif thunk_target(v) == gat_addr:
                gat_slot = k
            if gp_slot is not None and gat_slot is not None:
                break
        assert gp_slot is not None, 'GetPos slot not found in ours vtable'
        assert gat_slot is not None, 'GetAIType slot not found in ours vtable'
    else:
        head_rel, pg_rel = EXE_LIST_HEAD, EXE_PGAME
        game_pad = 0
        gp_slot = EXE_VT_GETPOS // 4
        gat_slot = EXE_VT_GETAITYPE // 4

    # m_lVertSort: chain of nodes (next +0, id +8), NULL tail
    ids = [0x1000 + i * 0x11 for i in range(inp['count'])]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < inp['count'] else 0
        m.uc.mem_write(node, pack('<II', nxt, ids[i]))
    m.uc.mem_write(this + head_rel, pack('<I', nodes[0] if inp['count'] else 0))

    # m_pGame -> token CInfGame; ours' pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(this + pg_rel, pack('<I', game + game_pad))

    # synthetic vtable: thunks at the live slots, bare ret elsewhere
    m.uc.mem_write(pad, b'\xc3')
    m.uc.mem_write(gp_thunk, b'\xc3')
    m.uc.mem_write(gat_thunk, b'\xc3')
    slots = [pad] * 32
    slots[gp_slot] = gp_thunk
    slots[gat_slot] = gat_thunk
    m.uc.mem_write(vt, b''.join(pack('<I', a) for a in slots))
    m.uc.mem_write(obj, pack('<I', vt))

    # planted argument blobs: rect and points drive the PtInRect results
    l, t, r, b = inp['rect']
    m.uc.mem_write(rectb, pack('<iiii', l, t, r, b))
    for blob, (x, y) in zip(pts, pts_in):
        m.uc.mem_write(blob, pack('<ii', x, y))

    # status byte constants the gates reload every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    gd = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: register dirt differs; &pObject: caller-stack slot
          # differs, fake object delivered via writes (slot 2)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [obj])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    # per-call PtInRect verdicts, computed from each planted point
    hits = [1 if (l <= x < r and t <= y < b) else 0 for x, y in pts_in]
    pir = {'name': 'user32!PtInRect@12', 'kind': 'iat',
           'addr': addrs['pir_' + side], 'conv': 'stdcall',
           'nargs': 3, 'pop': 12,
           'arg_masks': [None, None, None],
           'default': {'ret': hits[0]}}
    if len(hits) > 1:
        pir['rets'] = hits
    m.add_stub(pir)

    m.add_stub({'name': 'CAIObjectType::OfType', 'kind': 'code',
                'addr': addrs['oft_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': inp['oftype']}})

    gp = {'name': 'CGameObject::GetPos', 'kind': 'code',
          'addr': gp_thunk, 'conv': 'thiscall',
          'nargs': 0, 'pop': 0,
          'arg_masks': [None],
          'default': {'ret': pts[0]}}
    if len(pts) > 1:
        gp['rets'] = list(pts)
    m.add_stub(gp)

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': gat_thunk, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': ai}})
    return m


W = dict(count=1, rect=(10, 20, 110, 120), pt=(50, 60), oftype=1, gd='ok')

SETS = {
    # empty list: head NULL -> count 0, no calls on either side
    'poly-empty': dict(W, count=0),
    # full chain: share, in-rect, OfType hit -> count 1, release
    'one-in-hit': dict(W),
    # point outside the rect: PtInRect 0 -> no OfType, count 0,
    # ReleaseShare still runs
    'one-out': dict(W, pt=(200, 60)),
    # in-rect but OfType false: no count, ReleaseShare runs
    'oftype-false': dict(W, oftype=0),
    # GetShare DENIED: body and ReleaseShare skipped, walk continues
    'share-fail': dict(W, gd=[5]),
    # two nodes, first out then in+hit (per-call GetPos/PtInRect rets):
    # a mid-loop MISS node releases and the walk continues to count the
    # next node -- per-node ids compared, count 1
    'two-mixed': dict(W, count=2, pts=[(200, 60), (50, 60)]),
    # boundary: point on the left/top edge (inclusive) still counts
    'edge-hit': dict(W, pt=(10, 20)),
}
