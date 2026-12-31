"""emu case 0x4C83F0 CGameObject::TransferInventory (ours 0x5970E0).

TransferInventory hands every droppable item of `this` (container or
sprite) to the receiver pushed on the stack and queues the matching
messages through the chitin's message handler; returns SHORT in ax:
ACT_DONE (0xffff) or ACT_ERROR (0xfffe).  Head dispatch: giver type byte
[this+4] 0x11 -> container walk (movsx count at lst+0xC, GetItem(0) drain
loop, real CGameContainer::RemoveItem(0) on the container-receiver arm),
0x31 -> sprite walk (NUM_SLOT equipment pointers, SLOT_FIST skip,
CItem::GetFlagsFile &4 gate, GetCharacterPortraitNum FeedBack gate,
CItem copy + CMessageRemoveItem + CMessageAddItem /
CMessageContainerAddItem, sg arms delete their copy via the item's
virtual slot 0); anything else -> ACT_ERROR.  Receiver type is read
through the receiver's vtable slot +4 (GetObjectType).

Waivers (all listing-verified against /tmp listings of both sides):

 1. (RESOLVED 2026-12-30) The former KNOWN-DIVERGENCE, root-caused in
    1bb27f580 (CGameContainer::RemoveItem, the sibling case): ours
    sizeof(CItem)=0xEC vs exe 0xEE, so the message classes differed too
    (exe CMessageRemoveItem 0xE / CMessageAddItem 0xFA /
    CMessageContainerAddItem 0xFE vs ours 0x10 / 0xF8 / 0xFC) and the
    heap-tail slot word/flag bytes swapped; the four message-building
    sets sat DIFF under a "Needs a ruling" entry.  The ruling arrived as
    the fix itself: 7ac0c67a2 "pack the trigger structs and CItem to the
    exe layout (#246 part B)" gave ours' CItem the CResHelper base at
    0x0004 and the exe's packing, so the message sizes now match and
    those four sets run EQUAL with the FULL message heap compared (the
    embedded CItem bytes, the 0x7fff/0 container-message tail and the
    sg->sprite CItem::operator= shape are all under comparison and pass).
    Kept here as the record of why they once DIFFed; nothing is masked.

 2. CItem ctor/dtor/copy-ctor are stubbed on BOTH sides (inline_ok): the
    exe's CItem::CItem 0x4E7840 and ~CItem 0x4E8180 deref the live game
    singleton chain 0x9060EC -> chitin -> indirect call that no fixture
    can satisfy, and the exe copy ctor 0x4E7900 is stubbed as assign_ecx
    symmetric with ours.  CResRef::operator= 0x4E8350 runs REAL on both
    sides and is safe on the empty resrefs this fixture feeds it (its
    resource-manager branch at 0x4E83CB stays off -- same finding as
    1bb27f580).  The sg->container arm's full-copy CItem::operator=
    (exe 0x464130, ours real through its own ILT) also runs REAL: body
    verified as resref op= + four WORD copies + one DWORD copy +
    `ret 4`, no dangerous helper.  vptr_norm zaps each side's own-image
    vptr stores; STUB_PAGE values survive.

 3. The receiver is a fake object: [rx+0] -> fake vtable whose slot +4 is
    a RECORDED code stub at STUB_PAGE+0xE10 returning inp['rxtype'] --
    exactly the exe's `mov eax,[ebp]; call [eax+4]` dispatch at
    0x4c843d/0x4c845a (machine.py takes a code-stub 'addr' verbatim, so
    the fake vtable slot can live on STUB_PAGE).  The transferred item's
    [item+0] -> a second fake vtable whose slot 0 is the deleting-dtor
    stub (exe 0x4E78E0, ours real ??_GCItem@@UAEPAXI@Z mapped): both
    sg arms issue `push 1; call *(edx)` virtual deletes after AddMessage
    (0x4c85e6 / 0x4c8780).  Host plants are invisible to every verdict:
    run_case replays run writes onto pre-plant snapshots, so only what
    the function itself writes is judged.

 4. Constants parity, checked against the exe -- no plants, no waiver:
    NUM_SLOT 0x85BD87=0x33 == ours static 0xC55652, SLOT_FIST
    0x85BD83=0x0A == ours 0xC5564E, the FeedBack arg WORD 0x8518C2=3 ==
    ours literal 3, ACT_DONE WORD 0x8485C4=0xffff == ours 0xC482CC,
    ACT_ERROR WORD 0x8485CA=0xfffe == ours 0xC482D8.

 5. Chitin trick (from 1bb27f580): the chitin is placed per side as
    BLK_LO+0x2000+(0x4980-handler) so BOTH AddMessage `this` pointers
    land on one address (exe inlines lea ecx,[chitin+0x4980]; ours' real
    GetMessageHandler returns &m_cMessageHandler at its own PDB offset).
    The m_pObjectGame slot inside it is READ on both sides (exe inline
    [chitin+0x1C54], ours real GetObjectGame), so the game pointer goes
    there at each side's own offset and both sides record the same
    FeedBack/AddMessage blob addresses.

 6. Count cell: the container-giver arm reads the count with movsx
    WORD [this+lst+0xC] (exe 0x4c87ae, low word of the planted count
    dword) and ours reads it through GetNumItems of its own offset --
    same planted value, same trip count.

 7. GetItem(0)/RemoveItem(0) with literal 0: the container arms drain the
    list from the head, index 0 on every iteration -- that is the exe
    shape, not a fixture shortcut.  ours' real GetItem/RemoveItem run the
    same way; RemoveItem is the already-emulated 0x481EB0 and calls
    AddDisposableItem / sub_480480, both stubbed RECORDED here (needed
    even in the found sets so the real chain does not fault).

 8. The exe container list runs REAL (single MFC CList node); ours walks
    its own inline list.  The PARKED compat/mfc_list.h free-node recycle
    is not touched and nothing here depends on it (one node, no recycle).

 9. The exe sg arms never clear the equipment slot after transferring
    (the pointer stays; the messages tell the receivers).  If ours
    clears it, the oracle shows a one-sided write -- a finding, not a
    waiver.

10. The sg arms build their CMessageAddItem from the COPY via
    CItem::operator= (exe passes the copy at 0x4c8513/0x4c8671) and then
    re-copies four WORDs + one DWORD inline from the same copy (compiler
    artifact at 0x4c871b-0x4c873e); the argument mapping is identical on
    both sides -- not a finding.

Sets (11): four message-free pins (bad-giver-type, bad-receiver-type =
the SPRITE walk's dispatch, cg-rx-container-empty, cg-rx-sprite-empty),
four message sets (waiver-1 DIFF while ours' CItem was 0xEC, EQUAL
since 7ac0c67a2 packed ours to the exe layout), and three added
2026-12-30 --
cg-rx-bad-type (the container walk's OWN dispatch at 0x4c87c9, which
runs unconditionally before any count gate; the old bad-receiver set
only exercised the sprite walk's), sg-fist-skip (droppable item planted
IN the FIST slot 10 -- only the SLOT_FIST gate can skip it) and
sg-flags-skip (slot 2, flags 0 -- only the GetFlagsFile &4 gate can
skip it).  Before that addition both sg skip gates were exercised by no
EQUAL set: every sg set planted items that PASS the gates, so a wrong
SLOT_FIST constant or a dropped flags gate in ours was invisible (it
would have run the message chain -> DIFF).
"""

import struct
from pathlib import Path

import layout

EXE_MPA = 0x12
EXE_MID = 0x5C
EXE_LST = 0x5AE
EXE_EQUIP = 0x4AD8
EXE_HANDLER = 0x4980
EXE_MPGAME = 0x1C54
AREA_RR = 0x1F0
RR_V = 'AR6051\0\0'
GID_V = 0x1111
RID_V = 0x2222
STUB_PAGE = 0x61000000          # machine.STUB_PAGE
VT_RX = STUB_PAGE + 0xE00
VT_RX_FN = STUB_PAGE + 0xE10
VT_ITEM = STUB_PAGE + 0xF00

CASE = {
    'name': 'CGameObject::TransferInventory',
    'short': 'TransferInventory',
    'exe': 0x4C83F0,
    'ours': ('map', '?TransferInventory@CGameObject@@QAEFPAV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x4C00,        # exe sprite extent 0x4AD8+0x33*4 = 0x4BA4
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'itemctor_orig': 0x4E7840,
        'itemctor_ours': ('map', '??0CItem@@QAE@XZ'),
        'itemcopy_orig': 0x4E7900,
        'itemcopy_ours': ('map', '??0CItem@@QAE@ABV0@@Z'),
        'itemdtor_orig': 0x4E8180,
        'itemdtor_ours': ('map', '??1CItem@@UAE@XZ'),
        'deldtor_orig': 0x4E78E0,
        'deldtor_ours': ('map', '??_GCItem@@UAEPAXI@Z'),
        'flags_orig': 0x4E9BE0,
        'flags_ours': ('map', '?GetFlagsFile@CItem@@QAEIXZ'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'feedback_orig': 0x5C2630,
        'feedback_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'adi_orig': 0x5BF4B0,
        'adi_ours': ('map', '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        's480_orig': 0x480480,
        's480_ours': ('map', '?sub_480480@CGameContainer@@QAEXFPAVCItem@@@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rr_orig': 0x8D3988,
        'rr_ours': ('map', '?RESREF_AR6051@CGameContainer@@2VCResRef@@B'),
    },
    'returns': 'u16',           # SHORT in ax: ACT_DONE / ACT_ERROR
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        return {'mpa': EXE_MPA, 'mid': EXE_MID, 'lst': EXE_LST,
                'equip': EXE_EQUIP, 'mpgame': EXE_MPGAME,
                'handler': EXE_HANDLER}
    pdb = Path(pe.path).with_suffix('.pdb')
    go = layout.our_offsets(pdb, 'CGameObject')
    cc = layout.our_offsets(pdb, 'CGameContainer')
    cs = layout.our_offsets(pdb, 'CGameSprite')
    ch = layout.our_offsets(pdb, 'CBaldurChitin')
    assert go['m_objectType'][0] == 4
    assert cc['m_pArea'][0] == 0x12
    mid = cc['m_id'][0]
    assert mid == 0x5C
    assert cs['m_id'][0] == mid
    lst = cc['m_lstItems'][0]
    assert lst == 0x5AE  # now matches the exe offset (lea 0x47BFCA)
    equip = cs['m_equipment'][0]
    assert equip == 0x4AD8
    return {'mpa': cc['m_pArea'][0], 'mid': mid, 'lst': lst, 'equip': equip,
            'mpgame': ch['m_pObjectGame'][0],
            'handler': ch['m_cMessageHandler'][0]}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x400)
    game = blk_alloc(0x40)
    item = blk_alloc(0x10)
    node = blk_alloc(12)
    blk_alloc(0x100)
    rx = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rx', rx, 0x100, 'ref')])
    geo = _geo(side, pe)

    # giver/receiver identity + area link (the REAL RemoveItem chain in the
    # container-giver found sets gates on the area resref)
    m.set_this(4, struct.pack('<B', inp['gtype']))
    m.set_this(geo['mid'], struct.pack('<i', GID_V))
    m.set_this(geo['mpa'], struct.pack('<I', area))
    m.uc.mem_write(rx + geo['mid'], struct.pack('<I', RID_V))
    m.uc.mem_write(addrs['rr_' + side], RR_V.encode())
    m.uc.mem_write(area + AREA_RR, inp.get('area', RR_V).encode())

    # chitin trick (waiver 5): one shared AddMessage `this` address
    target = BLK_LO + 0x2000 + EXE_HANDLER
    chitin = target - geo['handler']
    assert BLK_LO <= chitin < BLK_LO + 0x8000, hex(chitin)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['mpgame'], struct.pack('<I', game))
    m.uc.mem_write(chitin + geo['handler'], struct.pack('<I', target))

    # fake receiver vtable: the head dispatch reads slot +4 (waiver 3)
    m.uc.mem_write(rx, struct.pack('<I', VT_RX))
    m.uc.mem_write(VT_RX + 4, struct.pack('<I', VT_RX_FN))
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': VT_RX_FN, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': [inp['rxtype']]})

    # transferred CItem: fake vtable, slot 0 -> deleting dtor (sg arms'
    # virtual delete)
    m.uc.mem_write(item, struct.pack('<I', VT_ITEM))
    m.uc.mem_write(VT_ITEM, struct.pack('<I', addrs['deldtor_' + side]))
    m.add_stub({'name': 'CItem::~CItem(delete)', 'kind': 'code',
                'addr': addrs['deldtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0,
                'inline_ok': True})

    if inp.get('list'):
        m.uc.mem_write(node, struct.pack('<III', 0, 0, item))
        m.uc.mem_write(this + geo['lst'] + 4, struct.pack('<I', node))
        m.uc.mem_write(this + geo['lst'] + 8, struct.pack('<I', node))
        m.uc.mem_write(this + geo['lst'] + 0xC, struct.pack('<I', 1))

    if inp.get('equip'):
        m.set_this(geo['equip'] + 4 * inp['equip_slot'],
                   struct.pack('<I', item))

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'bump_new', 'ret': 0,
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['dl_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
    m.add_stub({'name': 'CItem::CItem', 'kind': 'code',
                'addr': addrs['itemctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 'ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CItem::CItem(copy)', 'kind': 'code',
                'addr': addrs['itemcopy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx', 'ret': 'ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CItem::~CItem', 'kind': 'code',
                'addr': addrs['itemdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'inline_ok': True})
    for nm, key, nargs, pop, rets in (
            ('CItem::GetFlagsFile', 'flags', 0, 0, [inp.get('flags', 4)]),
            ('CInfGame::GetCharacterPortraitNum', 'portrait', 1, 4,
             [inp.get('portrait', -1)]),
            ('CInfGame::FeedBack', 'feedback', 3, 12, None),
            ('CMessageHandler::AddMessage', 'addmsg', 2, 8, None),
            ('CInfGame::AddDisposableItem', 'adi', 1, 4, None),
            ('CGameContainer::sub_480480', 's480', 2, 8, None)):
        spec = {'name': nm, 'kind': 'code', 'addr': addrs[key + '_' + side],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop,
                'action': 'plain'}
        if rets is not None:
            spec['rets'] = rets
        else:
            spec['ret'] = 0
        m.add_stub(spec)
    return m


SETS = {
    # giver type 0x50: head rejects -> ACT_ERROR, nothing else runs.
    'bad-giver-type': dict(gtype=0x50, rxtype=0x31),
    # receiver GetObjectType 0x50: dispatch rejects -> ACT_ERROR.
    'bad-receiver-type': dict(gtype=0x31, rxtype=0x50, flags=4),
    # container -> container, empty list: count 0 -> ACT_DONE, no messages.
    'cg-rx-container-empty': dict(gtype=0x11, rxtype=0x11),
    # container -> sprite, empty list: ACT_DONE, no messages.
    'cg-rx-sprite-empty': dict(gtype=0x11, rxtype=0x31),
    # container -> container, one found item: 0xFE container-add message
    # built from the ORIGINAL item + REAL RemoveItem(0) chain (waiver 1
    # resolved: now EQUAL with the message heap compared).  No portrait
    # gate in this arm.
    'cg-rx-container-found': dict(gtype=0x11, rxtype=0x11, list=1,
                                  area=RR_V),
    # container -> sprite, one found item: portrait gate MISS (-1) so
    # FeedBack stays off, 0xFA add message built from the ORIGINAL item
    # (waiver 1 resolved: now EQUAL).
    'cg-rx-sprite-found': dict(gtype=0x11, rxtype=0x31, list=1,
                               portrait=-1, area=RR_V),
    # sprite -> container, equipment slot 2: copy + CMessageRemoveItem +
    # 0xFE container-add message, no RemoveItem, no portrait gate
    # (waiver 1 resolved: now EQUAL).
    'sg-rx-container': dict(gtype=0x31, rxtype=0x11, equip=1, equip_slot=2,
                            flags=4),
    # sprite -> sprite, slot 2, portrait present: full chain incl. FeedBack,
    # REAL CItem::operator= from the copy and the virtual delete
    # (waiver 1 resolved: now EQUAL).
    'sg-rx-sprite': dict(gtype=0x31, rxtype=0x31, equip=1, equip_slot=2,
                         flags=4, portrait=3),
    # container giver, receiver type 0x50: the container walk's OWN dispatch
    # (exe 0x4c87c9-0x4c87d8) rejects -> ACT_ERROR before any GetItem.  The
    # old bad-receiver-type set only exercised the SPRITE walk's dispatch
    # (gtype=0x31); ours' container-walk else branch was uncovered.
    'cg-rx-bad-type': dict(gtype=0x11, rxtype=0x50),
    # sprite -> container, item planted in the FIST slot (10) itself and
    # droppable (flags 4): only the SLOT_FIST gate can skip it.  Decisive
    # vs ours' wrong SLOT_FIST constant (exe ds:0x85bd83=0x0A) or a dropped
    # check - either way ours would run the message chain -> DIFF.  Skip
    # path -> no messages -> EQUAL.
    'sg-fist-skip': dict(gtype=0x31, rxtype=0x11, equip=1, equip_slot=10,
                         flags=4),
    # sprite -> container, item in slot 2 with flags 0: only the
    # GetFlagsFile & 4 gate can skip it.  Decisive vs a dropped gate or a
    # wrong mask in ours.  Skip path -> EQUAL.
    'sg-flags-skip': dict(gtype=0x31, rxtype=0x11, equip=1, equip_slot=2,
                          flags=0),
}
