"""0x4313E0 CBaldurMessage::OnObjectDelete(msgFrom, pData, dwSize).

Network object-delete handler (exe 0x4313E0-0x431562, pefile+capstone
this segment; ours 0x68e990, objdump this segment).  Returns BOOLEAN:
every gate failure exits through 0x431557/0x68eaf9 (xor eax -> 0, NO
ReleaseDeny); the success tail ALWAYS releases the deny and returns 1
(after the RemoveFromArea arm AND after a failed Delete alike).

    net gate: [g_pChitin]+0x1032 != 0 else exit (exe test cl,cl at
        0x4313ea; ours its real helper 0x6b1b50 `mov al,[ecx+0x6e0]`
        with receiver chitin+0x952 -- same absolute byte, CLEAN).
    session gate: byte +0x1033 -- exe exits iff ==1 (0x4313f8), ours
        exits iff !=0 (helper 0x6b1b00 `mov al,[ecx+0x6e1]`): the byte
        is a single-player boolean, equal for 0/1 -- the sets only
        plant 0/1.
    owner gate: CNetwork::GetPlayerID(msgFrom) 0x7A7220 /
        ?GetPlayerID@CNetwork@@QAEIH@Z 0x6b19a0 (same twin shape:
        checks byte [chitin+0x10B8+idx]==1 then [chitin+0x10A0+idx*4],
        receiver chitin+0x952 BOTH sides -- CLEAN).  The expected id
        comes from the REAL active-index read: [chitin+0x10E0] idx,
        -1 -> 0 else [chitin+0x10A0+idx*4] (exe 0x431405; ours
        0x68e9ca -- same absolute offsets).  Scripted stub ret drives
        the gate.
    payload pair: [0x85E670]==3 and ours [0xC61078]==3 -- byte-equal
        statics (pefile both sides, NO plant); reads lo=[3+pData],
        hi=[3+pData+4] from the SAME blob P both sides (args clean).
    registry lookup: CGameRemoteObjectArray::Find(lo, hi, &out)
        0x59B300 / ?Find@...QAEHIHAAH@Z 0x5a1bb0 -- the twin returns
        ONLY 0/1 with the id written through &out, so ours' `cmp
        eax,1` equals the exe's `test eax,eax`.  &out DRIFT: the exe
        passes its arg0 STACK slot (lea esi,[esp+0x10] at 0x43144f),
        ours a LOCAL ebp-4 -> mask raw 3 and let the stub WRITE the
        same id through each side's pointer; both sides' subsequent
        GetDeny/Delete/ReleaseDeny id reloads then read the same
        value.  Receiver drift (exe lea game+0x375A / ours
        game+0x370C) -> mask raw 0.
    shared-deny: rc = array->GetDeny(id, flags, &V, -1) 0x599C70 /
        ?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z --
        retry loop while al==[0x851870](4) or [0x851871](5) (byte
        statics, pefile-equal to ours [0xC5683C/D], NO plant); other
        nonzero -> exit 0 with NO ReleaseDeny.  flags byte: exe
        xor-clears dl of [0x851873](0), ours loads it into cl of ECX
        still holding the ARRAY POINTER -> dirty -> compare BYTE
        0xFF (c5306f0 rule).  &V drift (exe its saved-this stack slot
        F-4, ours local ebp-8) -> mask raw 3 + 'writes' [(3, [V])].
        Receiver drift: exe lea game+0x372C inline, ours loads the
        array pointer through its REAL outlined accessor pair
        (GetObjectGame 0x40ca18 + GetObjectArray ILT 0x409336, run
        unstubbed) -> mask raw 0.
    success arm: this->m_bInOnObjectDelete (this+1 BOTH sides --
    src/CMessage.h:497 member 0001; the byte is written at a literal +1
    by real code on both sides, same offset, no drift -> field_mapped
    False) set 1.  V area gate: exe reads DWORD [V+0x12],
    ours DWORD [V+0x14] (CGameObject area-flag field drift) -> BOTH
    planted with the same objarea value (read-only same-value plants,
    documented, NOT waived).
      objarea != 0 -> RemoveFromArea() through V's vtable slot +0x48
      (exe 0x4C7F60 = CGameObject::RemoveFromArea; ours its real
      mapped twin) then the tail -- NO Delete, NO dtor.
      objarea == 0 -> array->Delete(id, flags, NULL, -1) 0x59A530
      (same dirty-flags/masks as GetDeny); rc == SUCCESS([0x85186C]=0
      / [0xC56838]=0, byte-equal statics, BYTE compare -- 'edges'
      scripts ret 0x100 to pin al) -> V's deleting dtor through vtable
      slot 0 with delete flag 1: exe anchors 0x44CC50 (base vtable
      0x8486B0 slot 0 -- the exe's ??_ECGameObject, capstone-verified
      scalar deleting dtor), ours ??_ECGameObject@@UAEPAXI@Z.
    tail: this+1 cleared 0, array->ReleaseDeny(id, flags, -1)
    0x59A010 / ?ReleaseDeny@...@@QAEEHEI@Z -- flags CLEAN on both
    sides here (exe xor-cl, ours movzx) -> mask receiver drift only.
    arg2 dwSize is NEVER read by either side -> 'edges' fills it with
    garbage (c529950 rule).  The V==0 guard before the area read is
    undrivable (exe DEREFERENCES V at +0x12 before testing it -- a
    zero V crashes both sides identically; undefined behaviour is
    never copied into a set).

LAYOUT DRIFT (real finding, reconciled by masks + same-value plants
-- NOT waived): the registry-receiver literal 0x375A vs 0x370C, the
array-receiver inline-lea vs outlined-accessor forms, &out stack-slot
vs local for Find/GetDeny, and the V area-flag dword 0x12 vs 0x14.
All are recorded-call surfaces, not field_map territory (no this-region
member of ours is read or written at a drifted offset).

Seams: g2.plant_g2 (chitin -> game -> array + per-side timestop
dwords -- ours' real GetObjectGame/GetObjectArray accessors run
unstubbed against the planted seam); the net blob (~0x1100, planted
pointer into g_pChitin per side, SAME address both sides via the
shared aux_alloc order); fake vtable on V (slot 0 dtor anchor + slot
0x48 RemoveFromArea anchor, rest 0xDEADBEEF; ours' anchors are its
real mapped callees).  Returns 'u8' (exe mov eax,1 / xor eax,eax;
ours mov al,1 / xor al,al).

SETS cover:
  net-off     net byte 0 -> 0, NOTHING recorded.
  session     net 1 + session byte 1 (single-player) -> 0, nothing.
  not-owner   GetPlayerID ret != active-party id -> 0, owner call
              only (indexed arm, idx=1).
  owner-zero  active idx -1 -> expected id 0; ret 0 passes (the zero
              arm), full success flow.
  map-miss    Find ret 0 -> 0 (no GetDeny).
  share-fail  GetDeny ret 7 (non-retry failure) -> 0, NO
              ReleaseDeny.
  basic       full success: deny 0, objarea 0, Delete 0 -> dtor(1) +
              ReleaseDeny -> 1.
  rfa-arm     objarea != 0 -> RemoveFromArea + ReleaseDeny, NO
              Delete/dtor -> 1.
  del-fail    Delete ret 7 -> ReleaseDeny, NO dtor -> 1.
  edges       extremes + dwSize garbage 0xABCD1234 + Delete ret
              0x100 (BYTE compare: al==0 == SUCCESS -> dtor runs).
"""

import struct
from pathlib import Path

THIS_SIZE = 0x20              # only [this+1] (m_bInOnObjectDelete) written
NET_SZ = 0x1100               # net blob through +0x10E0
PAY_SIZE = 0x10               # wire payload: lo @+3, hi @+7
V_SIZE = 0x40                 # shared object + fake vtable pointer
VTBL_SIZE = 0x100             # slots 0 (dtor) and 0x48 (RemoveFromArea)

CASE = {
    'name': 'CBaldurMessage::OnObjectDelete',
    'short': 'BaldurMsg::ObjDelete',
    'exe': 0x4313E0,
    'ours': ('map', '?OnObjectDelete@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,       # no member offsets needed: the only
                              # this-field is the literal +1 flag byte
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'netg_orig': 0x8CF6D8,     # g_pChitin (net/session blob)
        'netg_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'owner_orig': 0x7A7220,    # CNetwork::GetPlayerID
        'owner_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'lookup_orig': 0x59B300,   # CGameRemoteObjectArray::Find
        'lookup_ours': ('map',
                        '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'deny_orig': 0x599C70,     # CGameObjectArray::GetDeny
        'deny_ours': ('map',
                      '?GetDeny@CGameObjectArray@@QAEEHEPAPAV'
                      'CGameObject@@I@Z'),
        'del_orig': 0x59A530,      # CGameObjectArray::Delete
        'del_ours': ('map',
                     '?Delete@CGameObjectArray@@QAEEHEPAPAV'
                     'CGameObject@@I@Z'),
        'release_orig': 0x59A010,  # CGameObjectArray::ReleaseDeny
        'release_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'rfa_orig': 0x4C7F60,      # CGameObject::RemoveFromArea (V +0x48)
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        # vtable slot 0 of V: the base CGameObject scalar deleting
        # dtor (exe base vtable 0x8486B0 slot 0; ours its real ??_E).
        'dtor_orig': 0x44CC50,
        'dtor_ours': ('map', '??_ECGameObject@@UAEPAXI@Z'),
    },
    'returns': 'u8',
}

W = dict(net=1, session=0, idx=1, ids=(0x11111111, 0xBEEF, 0x33333333,
                                       0x44444444),
         ownerret=0xBEEF, id=0x1234, loid=0x321, lo=0x5678, hi=0x9ABC,
         map=1, deny=0, objarea=0, delret=0, p2=0,
         tstop=0, tcast=0)

SETS = {
    'net-off':    dict(W, net=0),                     # exit 0, no calls
    'session':    dict(W, session=1),                 # single-player -> 0
    'not-owner':  dict(W, ownerret=0x1337),           # gate -> 0
    'owner-zero': dict(W, idx=-1, ownerret=0),        # zero arm, full flow
    'map-miss':   dict(W, map=0),                     # Find misses -> 0
    'share-fail': dict(W, deny=7),                    # no ReleaseDeny
    'basic':      dict(W),                            # Delete + dtor + RD
    'rfa-arm':    dict(W, objarea=1),                 # RFA, no Delete
    'del-fail':   dict(W, delret=7),                  # no dtor, still RD
    'edges':      dict(W, idx=2, ids=(0x11111111, 0xBEEF, 0x76543210,
                                      0x44444444),
                       ownerret=0x76543210, id=0x7FFFFFFF,
                       loid=0x7654321, lo=0x80000000, hi=0x7FFFFFFF,
                       p2=0xABCD1234, delret=0x100),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        g2offs = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    payload = blk_alloc(PAY_SIZE)
    p2 = blk_alloc(4)
    vid = blk_alloc(4)
    vtbl = blk_alloc(VTBL_SIZE)
    vobj = blk_alloc(V_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('id', vid, 4, 'val'),
                 ('payload', payload, PAY_SIZE, 'ref'),
                 ('p2', p2, 4, 'val')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    net = g2.aux_alloc(NET_SZ)             # net blob FIRST (shared order)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    # net blob: same address both sides, same content -> gates compare
    # clean.  net/session bytes, active index, party id table.
    m.uc.mem_write(net + 0x1032, bytes([inp['net'] & 0xFF]))
    m.uc.mem_write(net + 0x1033, bytes([inp['session'] & 0xFF]))
    m.uc.mem_write(net + 0x10E0, struct.pack('<i', inp['idx']))
    for i in range(4):
        m.uc.mem_write(net + 0x10A0 + i * 4,
                       struct.pack('<I', inp['ids'][i]))
    m.uc.mem_write(addrs['netg_' + side], struct.pack('<I', net))

    # g2 seam: chitin -> CInfGame -> array + per-side timestop dwords
    # (ours' REAL GetObjectGame/GetObjectArray accessors run unstubbed)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # payload blob: lo @+3, hi @+7 (both sides read [3+pData] via the
    # byte-equal statics 3); rest deterministic zero
    m.uc.mem_write(payload, struct.pack('<3xII2x', inp['lo'], inp['hi']))
    m.set_arg('id', 0, struct.pack('<I', inp['id']))
    m.set_arg('p2', 0, struct.pack('<I', inp['p2']))

    # fake vtable on the shared object V: slot 0 deleting dtor, slot
    # +0x48 RemoveFromArea, rest a loud sentinel
    slots = {0: addrs['dtor_' + side], 0x48: addrs['rfa_' + side]}
    for s in range(0, VTBL_SIZE, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(vobj, struct.pack('<I', vtbl))
    # area-flag gate: exe reads DWORD [V+0x12], ours DWORD [V+0x14]
    # (CGameObject field drift) -> same-value plants at BOTH, never
    # compared (read-only pre-run plants)
    m.uc.mem_write(vobj + 0x12, struct.pack('<I', inp['objarea']))
    m.uc.mem_write(vobj + 0x14, struct.pack('<I', inp['objarea']))

    # GetPlayerID(msgFrom): receiver chitin+0x952 both sides (same net
    # blob), arg0 the same id blk -> all clean.  Scripted ret drives
    # the owner gate against the REAL indexed blob read.
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': addrs['owner_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['ownerret']}})
    # Find(lo, hi, &out): receiver drift (game+0x375A vs game+0x370C)
    # -> mask 0; &out drift (arg0 stack slot vs local ebp-4) -> mask 3
    # + write the same id through each side's pointer (the callers'
    # later reloads must agree).  The twin returns 0/1 only.
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['lookup_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, 0],
                # 'writes' slots index STACK args only (machine.py raw =
                # [ECX] + stack_args): Find(lo, hi, &out) -> &out = slot 2.
                # The write lands in each side's stack slot ('stack' writes
                # never compare); the VALUE is verified downstream through
                # GetDeny's recorded id arg and the ReleaseDeny tail id.
                'default': {'writes': [(2, [inp['loid']])],
                            'ret': inp['map']}})
    # GetDeny(id, flags, &V, INFINITE): receiver drift (inline lea
    # game+0x372C vs ours' real accessor-loaded array ptr) -> mask 0;
    # flags dirty on ours (cl of the array pointer) -> 0xFF; &V drift
    # -> mask 3 + write V.  NEVER script a retry status (4/5) -- the
    # stub would spin the real retry loop forever.
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['deny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                # GetDeny(id, flags, &out, timeout) -> &out = stack slot 2;
                # the written vobj is verified downstream: the success arm
                # reads [vobj+0x12]/[vobj+0x14] and the Delete/dtor arms
                # push it (Delete's recorded &out arg pins the pointer).
                'default': {'writes': [(2, [vobj])],
                            'ret': inp['deny']}})
    # Delete(id, flags, NULL, INFINITE): same masks as GetDeny, no
    # out-write (ppObject NULL both sides)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],
                'default': {'ret': inp['delret']}})
    # ReleaseDeny(id, flags, INFINITE): flags CLEAN both sides (exe
    # xor-cl, ours movzx) -> receiver mask only
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # RemoveFromArea(): receiver = V, no stack args
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # scalar deleting dtor(delete flag 1): receiver = V
    m.add_stub({'name': '~CGameObject', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
