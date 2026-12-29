"""Emulation case for exe CGameArea::OnLightningStrike 0x4774B0.

Reads m_lVertSort.m_nCount (exe this+0x99E, `mov edi,[esi+0x99e]`
0x4774b5); empty -> exit (`test edi,edi; je` 0x4774bb/0x4774bd).
Otherwise rand() (call 0x7E8160 0x4774c9) % count (idiv edi
0x4774cf) indexes CPtrList::FindIndex 0x7FB6C0 over the list base
this+0x992 (`lea ecx` 0x4774d2, `call` 0x4774d8 -- real code on both
sides, bounds-checked against the planted m_nCount); GetAt reads the
node id at node+8 (`mov edi,[eax+8]` 0x4774dd).  Then a deny loop on
the object array at m_pGame+0x372C (m_pGame at this+0x234,
0x4774f0/0x4774f7): GetDeny(id, THREAD_ASYNCH, &out, -1) 0x599C70
(call 0x4774fd) -- the retry is `cmp al,[0x851870]` SHARED only
(`je 0x4774e0` 0x477502); rc != SUCCESS leaves WITHOUT ReleaseDeny
(`cmp al,[0x85186c]; jne 0x477544` 0x47750a/0x477510).  SUCCESS gates
a virtual GetObjectType (vcall slot +4, `call [edx+4]` 0x477518)
compared to TYPE_SPRITE (`cmp al,0x31` 0x47751b); sprites get a
direct CGameSprite::OnLightningStrike 0x700BE0 (0x47751f/0x477523);
both arms fall into ReleaseDeny 0x59A010 (call 0x47753f).

Conventions:
1.  Object-array receiver compared for real (c405a10 class): ours'
    m_pGame slot carries game+pad with pad = exe 0x372C minus the
    live CInfGame::m_cObjectArray offset; GetDeny/ReleaseDeny are
    stubbed, nothing derefs the receiver further.
2.  GetDeny/ReleaseDeny seam (c405a10 class): THREAD_ASYNCH byte
    slot masked 0xFF, &pObject slot masked 0 with the fake object
    delivered INTO it via 'writes' (slot 2); rc comes from the stub
    ('rets' drives retries).  The exe's retry only ever refires on
    SHARED -- ours matched that after the 0x477502/0x47750a-sourced
    fix (it also retried on DENIED, a state exe GetDeny 0x599C70
    never returns -- decompile 599C70.c returns {0,1,2,3,4}).
3.  rand seam: exe rand 0x7E8160 / ours ?iwd2r_rand@@YAHXZ (cdecl
    compat shim), stubbed name-matched with the same per-set value;
    FindIndex/GetAt run for real on both sides over planted MFC
    nodes, so the compared GetDeny id pins the whole
    rand->%count->FindIndex->GetAt chain.
4.  Virtual seam on the fake shared object: synthetic vtable in
    scratch, thunk at the GetObjectType slot.  Exe side frozen slot
    +4 (listing 0x477518); ours side scans ours' real CGameObject
    vtable (map ??_7CGameObject@@6B@) for the map-resolved
    ?GetObjectType@CGameObject@@UAEEXZ and places the thunk at
    ours' live slot (E9-thunk unwrapped, unmapped tail guarded).
    The stub returns TYPE_SPRITE (exe literal 0x31 at 0x47751b;
    ours CGameObject::TYPE_SPRITE = 49, src/CGameObject.cpp:40) or
    a non-sprite byte for the miss set.
5.  List layout (c46d4d0 class): nodes next +0 / id +8; head/count
    planted at the exe literals 0x996/0x99E and at ours' live
    nested CPtrList m_pNodeHead/m_nCount offsets.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/4774B0.txt)
EXE_LIST_HEAD = 0x996    # m_lVertSort.m_pNodeHead (list base 0x992)
EXE_LIST_COUNT = 0x99E   # m_lVertSort.m_nCount
EXE_PGAME = 0x234        # CGameArea m_pGame
EXE_ARRAY_OFF = 0x372C   # CInfGame m_cObjectArray
EXE_VT_GETOBJTYPE = 4    # vtable slot of GetObjectType (slot 1)
TYPE_SPRITE = 0x31       # exe cmp al,0x31 0x47751b / src CGameObject.cpp:40

CASE = {
    'name': 'CGameArea::OnLightningStrike',
    'short': 'OnLightningStrike denies a random vert-sort object and '
             'strikes it when it is a sprite',
    'exe': 0x4774B0,
    'ours': 'CGameArea::OnLightningStrike',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'ols_orig': 0x700BE0,
        'ols_ours': ('map', '?OnLightningStrike@CGameSprite@@QAEXXZ'),
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'vt_ours': ('map', '??_7CGameObject@@6B@'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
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
    obj = blk_alloc(0x8)        # fake denied object (vptr only)
    chitin = blk_alloc(0x2000)  # spans chitin+0x1C54 (real deref in ours)
    nodes = [blk_alloc(0x10) for _ in range(inp['count'])]
    vt = blk_alloc(0x80)        # synthetic vtable (32 slots)
    pad = blk_alloc(0x4)        # bare-ret pad for unused slots
    got_thunk = blk_alloc(0x4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # m_lVertSort names the embedded CPtrList subobject (vptr slot);
        # head/count are its walked fields -- live ours-side offsets
        lst = layout.nested_offset(pdb, 'CGameArea', ('m_lVertSort',))
        pl = layout.our_offsets(pdb, 'CPtrList')
        head_rel = lst + pl['m_pNodeHead'][0]
        count_rel = lst + pl['m_nCount'][0]
        pg_rel = layout.nested_offset(pdb, 'CGameArea', ('m_pGame',))
        arr_rel = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY_OFF - arr_rel
        ch_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        # route ours' GetObjectType vcall live: scan ours' real
        # CGameObject vtable (mapped image) for the map-resolved slot;
        # incremental-link slots hold jmp thunks, unwrap E9 rel32
        def thunk_target(v):
            try:
                b = m.uc.mem_read(v, 5)
            except UcError:
                return None     # slot value unmapped (past vtable end)
            if b[0] == 0xE9:
                return (v + 5 + unpack('<i', b, 1)[0]) & 0xFFFFFFFF
            return v

        got_addr = addrs['got_ours']
        vt_base = addrs['vt_ours']
        got_slot = None
        for k in range(32):
            v = unpack('<I', m.uc.mem_read(vt_base + 4 * k, 4))[0]
            if thunk_target(v) == got_addr:
                got_slot = k
                break
        assert got_slot is not None, 'GetObjectType slot not found in ours vtable'
    else:
        head_rel, count_rel = EXE_LIST_HEAD, EXE_LIST_COUNT
        pg_rel = EXE_PGAME
        game_pad = 0
        ch_game = 0x1C54
        got_slot = EXE_VT_GETOBJTYPE // 4

    # m_lVertSort: chain of nodes (next +0, id +8), NULL tail
    ids = [0x1000 + i * 0x11 for i in range(inp['count'])]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < inp['count'] else 0
        m.uc.mem_write(node, pack('<II', nxt, ids[i]))
    m.uc.mem_write(this + head_rel, pack('<I', nodes[0] if inp['count'] else 0))
    m.uc.mem_write(this + count_rel, pack('<I', inp['count']))

    # m_pGame -> token CInfGame; ours' pointer carries the pad so its
    # real GetObjectArray lands on the exe's inlined game+0x372C receiver
    m.uc.mem_write(this + pg_rel, pack('<I', game + game_pad))

    # chitin -> game chain (ours' real GetObjectGame derefs chitin+0x1C54)
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch_game, pack('<I', game + game_pad))

    # synthetic vtable: GetObjectType thunk at the live slot, bare ret
    # elsewhere
    m.uc.mem_write(pad, b'\xc3')
    m.uc.mem_write(got_thunk, b'\xc3')
    slots = [pad] * 32
    slots[got_slot] = got_thunk
    m.uc.mem_write(vt, b''.join(pack('<I', a) for a in slots))
    m.uc.mem_write(obj, pack('<I', vt))

    # status byte constants the deny loop reloads every pass
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'rets': [inp['rand']]})

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # ta byte: register dirt differs; &pObject: caller-stack slot
          # differs, fake object delivered via writes (slot 2)
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [obj])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gd['rets'] = list(inp['gd'])
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': got_thunk, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': inp['otype']}})

    m.add_stub({'name': 'CGameSprite::OnLightningStrike', 'kind': 'code',
                'addr': addrs['ols_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'arg_masks': [None],
                'default': {'ret': 0}})
    return m


W = dict(count=3, rand=2, gd='ok', otype=TYPE_SPRITE)

SETS = {
    # empty list: exit before rand, no calls on either side
    'empty-list': dict(W, count=0),
    # rand=2 of 3 -> node 0x1022, SUCCESS, sprite -> strike + ReleaseDeny
    'sprite-hit': dict(W),
    # rand=4 of 3 -> 4%3=1 -> node 0x1011: pins the idiv remainder
    # (0x4774cf) + FindIndex walk on a DIFFERENT node than the identity
    # index; id compared in the GetDeny args
    'rand-mod': dict(W, rand=4),
    # SHARED then SUCCESS: one retry, then the strike path
    'shared-retry-then-hit': dict(W, gd=[4, 0]),
    # two SHARED then SUCCESS: retry loop itself compared, id unchanged
    'shared-twice': dict(W, gd=[4, 4, 0]),
    # GetDeny DENIED (5): exe leaves after ONE call with no ReleaseDeny
    # (0x477502 retries on SHARED only; 0x47750a exits on rc != SUCCESS)
    'denied-exit': dict(W, gd=[5, 0]),
    # non-sprite object: no strike, ReleaseDeny still runs
    'non-sprite': dict(W, otype=30),
}
