"""Differential case for CAIGroup::SetGroupTriggerId.

exe 0x4052D0 (annotate: /tmp/task135/x4052d0.txt) vs ours
CAIGroup::SetGroupTriggerId (src/CAIGroup.cpp:735).

Walks the member list (head at exe this+0xa, count at this+0x12;
nodes {+0 next, +4 prev, +8 id}) and for every member id runs the
GetDeny retry loop; on SUCCESS it stores the WORD/LONG trigger
argument into the sprite and releases the deny:

    exe 0x405335  mov dword [pobj+0x50a2], ebx   ; m_triggerId = arg
followed by ReleaseDeny(id, THREAD_ASYNCH, -1).  A deny MISS (stub
ret 2) skips BOTH the store and the ReleaseDeny (exe 0x40532d jne
0x40535c); SHARED/DENIED retry (exe 0x40531d/0x405325 je 0x4052f0).
The scalar triggerId argument arrives through a 'val' arg cell (the
cell address is pushed, the callee reads the dword).

Stubs (c408660 contract, itself the c405e00 CAIGroup/GetDeny shape):
  CGameObjectArray::GetDeny 0x599c70 / ours map symbol: thiscall
    this = array, args (id, mode, &pSprite, -1), pop 16, arg_masks
    [None,None,0xff,0,None] (mode byte masked, &pSprite stack local
    masked to 0); default {'writes': [(2, [pobj])], 'ret': 0};
    'retry' -> rets [4,4], 'denied' -> rets [4,5], 'miss' ->
    {'ret': 2}, 'miss-success' -> rets [2,0] (per-member sequencing).
  CGameObjectArray::ReleaseDeny 0x59a010 / ours: thiscall, pop 12,
    arg_masks [None,None,0xff,None], default {'ret': 0}; NO-CALL on
    the miss arm is part of the diff.

Runs NATIVE unwatched on both sides: the list walk (GetCount/
IsEmpty, GetHeadPosition/GetNext inlined both images), ours'
GetObjectGame/GetObjectArray leaves, and the m_triggerId store.

Layout reconciliation (setup only, c405e00 precedent): exe literals
frozen (head this+0xa, m_triggerId +0x50a2, array
chitin+0x1c54+0x372c, constants 0x85186c/70/71/73); ours resolves
live from the build PDB and named map symbols; ours' object pointer
is padded so the store lands at the identical absolute heap address.

Undriven arms, by design: deny-forever retry (would not terminate an
emu run) and the CInfGame NULL-deref when no game is loaded.

Precedents: c408660 (the clone source), c405e00 (GetDeny/ReleaseDeny
stub contract), c401b60 ('val' arg-cell plumbing).

Expected verdict: EQUAL per set -- 'returns' is 'void' so EAX is not
compared; the measured writes are the m_triggerId dwords at
identical heap addresses plus the stub call sequences.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::SetGroupTriggerId',
    'short': 'CAIGroup::SetGroupTriggerId',
    'exe': 0x4052D0,
    'ours': 'CAIGroup::SetGroupTriggerId',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'returns': 'void',
}

SETS = {
    'empty': {'ids': [], 'trigger': 0x2A, 'deny': 'success'},
    'single': {'ids': [5], 'trigger': 0x2A, 'deny': 'success'},
    'trigger0': {'ids': [5], 'trigger': 0, 'deny': 'success'},
    'multi': {'ids': [5, 9, 13, 1], 'trigger': 0xBEEF, 'deny': 'success'},
    'retry': {'ids': [7], 'trigger': 3, 'deny': 'retry'},
    'denied': {'ids': [7], 'trigger': 3, 'deny': 'denied'},
    'miss': {'ids': [7], 'trigger': 3, 'deny': 'miss'},
    'mixed': {'ids': [7, 11], 'trigger': 3, 'deny': 'miss-success'},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    trig = blk_alloc(4)
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('trigger', trig, 4, 'val')])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c408660 precedent).
    EXE_HEAD = 0xA                # CAIGroup m_memberList.m_pNodeHead
    EXE_TRIGGER_ID = 0x50A2       # CGameSprite m_triggerId
    EXE_ARRAY_OFF = 0x372C        # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54   # CBaldurChitin m_pObjectGame

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        trig_off = spr['m_triggerId'][0]
        head = (layout.our_offsets(pdb, 'CAIGroup')
                ['m_memberList'][0] + 4)
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        # Plant the CInfGame pointer so ours' GetObjectArray() leaf
        # lands on the same absolute address the exe computes
        # (game + 0x372C): the stub compares GetDeny's `this`.
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        head = EXE_HEAD
        trig_off = EXE_TRIGGER_ID
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # Sprite blob on the scratch heap; ours' object pointer sits at
    # the pad that puts m_triggerId at the exe's absolute address.
    sprite = m.preseed_heap(0x5200, b'\x00' * 0x51FF, 0)
    pobj = sprite + (EXE_TRIGGER_ID - trig_off)

    # CAIGroup list: nodes {+0 next, +4 prev, +8 id}, head ptr at
    # exe +0xa / ours m_memberList+4, 0 for the empty list.
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))

    # Globals (c408660 seam).
    if side == 'orig':
        suc, shr, den, ta = 0x85186C, 0x851870, 0x851871, 0x851873
    else:
        suc, shr, den, ta = (addrs['suc_ours'], addrs['shr_ours'],
                             addrs['den_ours'], addrs['ta_ours'])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))
    m.uc.mem_write(suc, bytes([0]))        # SUCCESS
    m.uc.mem_write(shr, bytes([4]))        # retry state 1
    m.uc.mem_write(den, bytes([5]))        # retry state 2
    m.uc.mem_write(ta, bytes([4]))         # THREAD_ASYNCH flag

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None]}
    if inp['deny'] == 'miss':
        gd['default'] = {'ret': 2}
    else:
        gd['default'] = {'writes': [(2, [pobj])], 'ret': 0}
        if inp['deny'] == 'retry':
            gd['rets'] = [4, 4]
        elif inp['deny'] == 'denied':
            gd['rets'] = [4, 5]
        elif inp['deny'] == 'miss-success':
            gd['rets'] = [2, 0]
    m.add_stub(gd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})

    return m
