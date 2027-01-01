"""0x515670 CMessage105 (ours: CMessageGroup)::UnmarshalMessage(this,
BYTE* pData, DWORD dwSize) -- __thiscall ret 8, vtable slot +0x14.

Evidence docs/evidence/515670.md; read from the vanilla disassembly
(0x515670-0x51587x).

Shape: UtilAssert(pData != NULL), then CNetwork::SPEC_MSG_HEADER_LENGTH
is read at RUNTIME from .data on both sides (exe [0x85E670] = 3, ours
[map CNetwork::SPEC_MSG_HEADER_LENGTH] = 3 per CNetwork.cpp:77 -- the
case therefore pins the constant by effect: any divergence shifts every
wire offset and goes RED).  remotePlayerID = pData[cnt], remoteObjectID
= pData[cnt+4]; CGameRemoteObjectArray::Find(player, remote, &local)
must return 1 or the parent returns FALSE untouched (m_targetId stays
0xEEEEEEEE).  On a hit: m_targetId = local, nCount = pData[cnt+8],
subSize = dword pData[cnt+9], then operator-new(cnt+subSize) scratch,
and per iteration: memcpy(scratch+cnt, pData+cursor, subSize), cursor
+= subSize, operator-new(0x10) -> the exe INLINES the CMessageAddEffect
ctor (zero +4/+8/+0xC, vptr) while ours calls the real ctor -- vptr_norm
zeros each side's own-image vptr in the log only, the live vptr still
dispatches ours' real [vtable+0x14] call; node = operator-new(0xC)
{next=_Myhead, prev=_Myhead->prev, value=pSub}, link head->prev and
last->next, _Mysize++ at [this+0x14] (the exe's m_nCount offset -- ours
lands there through the pinned VC6 allocator slot, see the CMessageGroup
header note).  Tail: operator-delete(scratch), return TRUE.  nCount = 0
exercises alloc/delete with no messages; a Find miss allocates nothing.

Both new sites and the list-node linking are black-boxed at REAL
addresses: the exe shares one operator-new entry (0x7FC95B) for the
array new and the two scalar news, ours splits them (??_U@YAPAXI@Z for
the scratch buffer, ??2@YAPAXI@Z for the message and node); the
sub-Unmarshal call dispatches through each side's own vtable, so a
wrong slot lands on an unstubbed address and goes RED (the sub-body
itself is the 0x4F8880 row).  Ours' Find receiver lowers to game+0x372C
(lea [eax+0x372C] @0x6a40f0; exe +0x375A -- ours' CInfGame tail sits
0x2E below the exe's, pre-existing, though the header comment still
says 375A) -- the fixture carves the game base per side on the remote
array offset so both receiver pointers land on the same address and
the call lists compare; nothing in either body derefs the receiver.

Fixture: the chitin seam of c4f8470/c5154e0 (chitin global -> +0x1C54
-> game block, one base carved per side) and an EMPTY list (self-linked
sentinel, _Mysize 0) -- the parent appends, it never walks.  Allocation
order is identical per side (scratch, then msg+node per iteration), so
the bump addresses line up.  Ours-only stubs: the imported memcpy (the
exe copies with an in-image call) and a second operator-new stub.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 4/4 EQUAL -- one and two messages return TRUE with the
same final list state but a different store order inside the exe's
inlined ctor/node-init vs ours' real-ctor calls (EQUAL(state,layout));
the Find miss returns FALSE untouched and the nCount=0 path allocates
and frees the scratch with identical sequences (both EQUAL(layout)).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c4f8470/c5154e0 seam).
CHITIN_GAME_ORIG = 0x1C54    # -> CInfGame*
REMOTE_ARRAY_ORIG = 0x375A   # exe &CInfGame::m_cRemoteObjectArray
SUBMESSAGE_SIZE = 0x59
HEADER_SIZE = 0xD

CASE = {
    'name': 'CMessageGroup::UnmarshalMessage',
    'short': 'CMessageGroup::Unmarshal',
    'exe': 0x515670,
    'ours': 'CMessageGroup::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageGroup',
    'this_size': 0x18,
    'members': ('m_targetId', 'm_messages'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'nw_orig': 0x7FC95B,          # exe: one entry, all news
              'nwu_ours': ('map', '??_U@YAPAXI@Z'),   # new BYTE[cnt+subSize]
              'nws_ours': ('map', '??2@YAPAXI@Z'),    # new CMessageAddEffect,
                                                    # new list node
              'dl_orig': 0x7FC984,
              'dl_ours': ('map', '??_V@YAXPAX@Z'),    # delete[] scratch
              'subu_orig': 0x4F8880,
              'subu_ours': ('map',
                            '?UnmarshalMessage@CMessageAddEffect@@UAEHPAEI@Z'),
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        # ours' CInfGame tail sits 0x2E below the exe's (binary 0x372C via
        # lea [eax+0x372C] @0x6a40f0; the header comment still says 375A) --
        # nothing in this case derefs the array, so align the receivers by
        # carving the game base per side instead of judging the layout.
        remote = layout.our_offsets(pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        game_shift = REMOTE_ARRAY_ORIG - remote
        list_base = ctx['off'][side]['m_messages']  # _Myhead +0, _Mysize +4
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_shift = 0
        list_base = 0x10                    # exe _Myhead 0x10, _Mysize 0x14
    n = inp['n']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    wire = blk_alloc(HEADER_SIZE + 3 + n * SUBMESSAGE_SIZE)
    dwcell = blk_alloc(4)                   # by-value dwSize, seeded below
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, covers both receivers
    sentinel = blk_alloc(0xC)               # the empty list's sentinel node
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pData', wire, HEADER_SIZE + 3 + n * SUBMESSAGE_SIZE,
                  'ref'),
                 ('dwSize', dwcell, 4, 'val')])
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<I', 0xEEEEEEEE))
    # the parent APPENDS to an empty list: self-linked sentinel, _Mysize 0
    m.set_this(list_base, struct.pack('<II', sentinel, 0))
    m.uc.mem_write(sentinel, struct.pack('<III', sentinel, sentinel, 0))
    # wire: [0,cnt) header, player, remote id, nCount, subSize, payload --
    # every offset is relative to the RUNTIME global, planted nowhere: both
    # images already carry SPEC_MSG_HEADER_LENGTH == 3 in .data.
    m.uc.mem_write(wire, b'SPE')
    m.uc.mem_write(wire + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(wire + 7,
                   struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(wire + 0xB, struct.pack('<B', n))
    m.uc.mem_write(wire + 0xC, struct.pack('<I', inp['subSize']))
    for i in range(n):
        m.uc.mem_write(wire + 0x10 + i * inp['subSize'],
                       bytes(((i * 7 + j) & 0xFF) for j in
                             range(inp['subSize'])))
    m.uc.mem_write(dwcell, struct.pack('<I', inp['dwSize']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # Find(player, remote, &local): hit writes the local id through the
    # out-pointer (parent's frame -> 'stack', effective but exempt) and
    # returns 1; miss returns 0 and the parent bails untouched.
    fnd = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
           'addr': addrs['find_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12,
           'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                       if inp['find'] else {'ret': 0})}
    m.add_stub(fnd)
    # exe: one operator-new entry for the array new and both scalar news;
    # ours splits ??_U (scratch) from ??2 (message + node).  Same stub NAME
    # on both sides -- the call lists compare by name -- and bump_new
    # provides the retval, so the split is invisible except in allocation
    # COUNT, which the identical per-side allocation order keeps equal.
    for key in ('nw_orig', 'nwu_ours', 'nws_ours'):
        if key in addrs:
            m.add_stub({'name': 'operator new', 'kind': 'code',
                        'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'operator delete[] (scratch)', 'kind': 'code',
                'addr': addrs['dl_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None]})
    # black-boxed at the real address on both sides (vtable slot +0x14):
    # returns TRUE, writes nothing; the parent does all the copying itself.
    m.add_stub({'name': 'CMessageAddEffect::UnmarshalMessage',
                'kind': 'code', 'addr': addrs['subu_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 1}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    if side == 'ours':
        # the exe copies with an in-image call; ours goes through memcpy IAT
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # one message: scratch + msg + node per side, TRUE, m_targetId set
    's1-one': dict(playerId=0xAAAA0001, remoteId=-1, localId=0x40000000,
                   n=1, find=True, subSize=SUBMESSAGE_SIZE, dwSize=0x10 + 0x59),
    # two messages: cursor advances twice, both sub-calls dispatch
    's2-two': dict(playerId=-0x80000000, remoteId=0x7FFFFFFF,
                   localId=-700, n=2, find=True, subSize=SUBMESSAGE_SIZE,
                   dwSize=0x10 + 2 * 0x59),
    # Find miss: FALSE, m_targetId untouched, nothing allocated
    's3-find-miss': dict(playerId=0xBEEF, remoteId=0x11, localId=0,
                         n=1, find=False, subSize=SUBMESSAGE_SIZE,
                         dwSize=0x10 + 0x59),
    # nCount 0: scratch alloc + delete, TRUE, empty list stays empty
    's4-zero-count': dict(playerId=0x99, remoteId=-2, localId=0x21234567,
                          n=0, find=True, subSize=SUBMESSAGE_SIZE,
                          dwSize=0x10),
}
