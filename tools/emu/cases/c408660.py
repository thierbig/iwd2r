"""Differential case for CAIGroup::GroupCancelMove.

exe 0x408660 (disasm: /tmp/w-p3-emu-w123/408660-full.asm) vs ours
CAIGroup::GroupCancelMove (src/CAIGroup.cpp).

The function walks the member list (head at exe this+0xa, count at
this+0x12; nodes {+0 next, +4 prev, +8 id}) and for every member id
runs the GetDeny retry loop against the game object array, then on
SUCCESS cancels the sprite's group move:

    exe 0x4086c3  mov dword [pobj+0x5694], -1   ; m_targetPoint.x
    exe 0x4086d3  mov dword [pobj+0x5698], -1   ; m_targetPoint.y
    exe 0x4086dd  mov dword [pobj+0x558a], 0    ; m_groupMove = FALSE
followed by ReleaseDeny(id, THREAD_ASYNCH, -1).  A deny MISS (the
array returning neither SUCCESS/SHARED/DENIED, stub ret 2) skips BOTH
the stores and the ReleaseDeny (exe 0x4086bd jne 0x408709) -- the
set 'mixed' pins that asymmetry per-member.

Stubs (c405e00 contract, identical call shapes):
  CGameObjectArray::GetDeny 0x599c70 / ours map symbol:
    thiscall this = array, args (id, mode, &pSprite, -1), 4 stack
    args, pop 16, arg_masks [None,None,0xff,0,None] -- the mode byte
    is masked (exe pushes full edx) and the &pSprite stack local is
    masked to 0 (frames differ); the out slot is written through
    default {'writes': [(2, [pobj])], 'ret': 0}; 'retry' -> rets
    [4,4] (two SHARED retries then exhausted rets -> SUCCESS 0),
    'denied' -> rets [4,5], 'miss' -> default {'ret': 2} with no
    write.  rets are consumed in call order, so a multi-member set
    can sequence per-member outcomes.
  CGameObjectArray::ReleaseDeny 0x59a010 / ours: thiscall, 3 stack
    args (id, mode, -1), pop 12, arg_masks [None,None,0xff,None],
    default {'ret': 0}.  Its CALL/NO-CALL is part of the diff: the
    miss arm must not release.

Runs NATIVE unwatched on both sides: the CAIGroup list walk
(GetCount/GetHeadPosition/GetNext inlined on both images), ours'
GetObjectGame/GetObjectArray leaves, and the CGameSprite field
stores (plain stores, no vcalls).

Layout reconciliation (setup only, c405e00 precedent): the exe side
stays frozen listing literals (list head this+0xa, sprite +0x558a/
+0x5694/+0x5698, array chitin+0x1c54+0x372c, constants 0x85186c/70/
71/73); ours resolves every seam live from the build PDB and named
map symbols so a layout change can not rot the fixture: list head =
m_memberList+4, CGameSprite m_groupMove / m_targetPoint, game seam
CBaldurChitin::m_pObjectGame and CInfGame::m_cObjectArray, constants
?SUCCESS/?SHARED/?DENIED/?THREAD_ASYNCH@CGameObjectArray.  ours'
object pointer is padded (pobj = sprite + exe_off - our_off) so every
compared store lands at the identical absolute heap address; here
ours' own offsets already match the exe's (header-annotated), so the
pad is 0 but still computed live.

Undriven arms, by design: the deny-forever loop (infinite SHARED/
DENIED retries -- would not terminate an emu run), the CInfGame
NULL-deref when no game is loaded, and the CGameObjectArray
GetDeny/ReleaseDeny internals (stubbed above).

Precedents: c405e00 (the CAIGroup+GetDeny shape this case clones),
c470f10 (chitin global), c4f59d0 (batch sibling).

Expected verdict: EQUAL per set -- 'returns' is 'void' so EAX is not
compared; the measured writes are the three sprite cancels (two
dwords + one byte) at identical heap addresses, and the stub call
sequences (GetDeny count/args, ReleaseDeny only on success) compare.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CAIGroup::GroupCancelMove',
    'short': 'CAIGroup::GroupCancelMove',
    'exe': 0x408660,
    'ours': 'CAIGroup::GroupCancelMove',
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
    'empty': {'ids': [], 'deny': 'success'},
    'single-success': {'ids': [5], 'deny': 'success'},
    'multi': {'ids': [5, 9, 13, 1], 'deny': 'success'},
    'retry': {'ids': [7], 'deny': 'retry'},
    'denied': {'ids': [7], 'deny': 'denied'},
    'miss': {'ids': [7], 'deny': 'miss'},
    'mixed': {'ids': [7, 11], 'deny': 'miss-success'},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    ids = inp['ids']

    this = blk_alloc(CASE['this_size'])
    nodes = [blk_alloc(12) for _ in ids]
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: the exe side is frozen (listing); ours
    # resolves live from the build PDB (c405e00 precedent).
    EXE_HEAD = 0xA                # CAIGroup m_memberList.m_pNodeHead
    EXE_GROUP_MOVE = 0x558A       # CGameSprite m_groupMove
    EXE_TARGET_X = 0x5694         # CGameSprite m_targetPoint.x
    EXE_ARRAY_OFF = 0x372C        # CInfGame m_cObjectArray
    EXE_GAME_IN_CHITIN = 0x1C54   # CBaldurChitin m_pObjectGame

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        group_move_off = spr['m_groupMove'][0]
        target_off = spr['m_targetPoint'][0]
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
        group_move_off, target_off = EXE_GROUP_MOVE, EXE_TARGET_X
        game_in_chitin, game_pad = EXE_GAME_IN_CHITIN, 0

    # Sprite blob on the scratch heap (blk arena is capped at 0x8000).
    # preseed bumps from HEAP_BUMP0 in a fresh Machine each build, so
    # both sides get the identical address; ours' object pointer sits
    # at the pad that puts m_targetPoint.x at the exe's absolute
    # address (the callee's dword store compares; m_groupMove and
    # m_targetPoint share the exe's 0x104 gap on both images).
    sprite = m.preseed_heap(0x5800, b'\x00' * 0x57FF, 0)
    pobj = sprite + (EXE_TARGET_X - target_off)

    # CAIGroup list: nodes {+0 next, +4 prev, +8 id}, head ptr at
    # exe +0xa / ours m_memberList+4, 0 for the empty list; count at
    # head+8 (exe +0x12) -- the function's FIRST guard is
    # GetCount()==0 (exe 0x408661 mov eax,[ecx+0x12]), so an unplanted
    # count early-returns both sides before the walk and every set
    # silently degrades to the guard (the pre-fix case ran 8
    # instructions in all 7 sets).
    chain = nodes + [0]
    for i, node in enumerate(nodes):
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0,
                                         ids[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + head + 8, struct.pack('<I', len(ids)))

    # Globals.  ours plants game+pad into the chitin so the accessors
    # (GetObjectGame / GetObjectArray, both native leaves) land on the
    # same array address as the exe's inline
    # lea ecx,[[chitin]+0x1c54]+0x372c.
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
