"""0x516A80 CMessage117::UnmarshalMessage(this, BYTE* pData,
DWORD dwSize) -- __thiscall ret 8, vtable slot +0x14.

Evidence docs/evidence/516A80.md; read from the vanilla disassembly
(0x516A80-0x516B70).

Shape: UtilAssert(pData != NULL), then CNetwork::SPEC_MSG_HEADER_LENGTH
is read at RUNTIME from .data on both sides (exe [0x85E670] = 3, ours
[map CNetwork::SPEC_MSG_HEADER_LENGTH] = 3 -- the case pins the
constant by effect: any divergence shifts every wire offset and goes
RED).  remotePlayerID = pData[cnt], remoteObjectID = pData[cnt+4];
CGameRemoteObjectArray::Find(player, remote, &local) must return 1 or
the parent returns FALSE untouched (m_targetId stays 0xEEEEEEEE).  On a
hit: m_targetId = local (the exe reuses its caller's pData arg slot as
Find's &local and reloads it; ours uses a frame local -- both land in
the stack region, effective but exempt), then CResRef::operator=
(BYTE*) on m_sourceRes [+0xC] / m_spellRes [+0x14]: both sides copy 8
bytes from the wire, uppercase IN PLACE on the member stopping at the
first NUL (zero-filling the rest), and write back to a per-frame retbuf
-- exe's writeback [esp+0x8] is the retbuf pushed last, never the wire;
ours' is arg0.  With the fixtures all-lowercase and 8 nonzero bytes,
both take the no-NUL path with identical dword/byte store granularity
(the a-z store is conditional on both sides: exe 0x78AC74, ours
0x6EE1B7).  Tail: level = pData[cnt+0x18], m_target.x/.y =
pData[cnt+0x1C]/[+0x20], and the parent asserts dwSize == cnt+36 --
the fixtures pass dwSize = 39.

Find is stubbed at its REAL address on both sides (receiver =
g_pBaldurChitin -> m_pObjectGame -> the remote object array: exe
+0x375A, ours' CInfGame tail 0x2E lower -- the game base is carved per
side on the remote-array offset so both receivers land on the same
address; nothing in either body derefs the receiver).  The op= chain
runs REAL on both sides (exe 0x78AC50 leaf; ours' ILT thunks to
0x6EDCF0 -> 0x6EE1A0 MakeUpper, also leaf) -- no stubs besides Find and
the UtilAssert safety net, and no allocations.

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 4/4 EQUAL(layout) -- identical store sequences on hit,
extreme, find-miss and boundary sets; the op= (BYTE*) semantics really
are identical (uppercase-in-place on the member, retbuf writeback,
wire untouched).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c515670 seam).
CHITIN_GAME_ORIG = 0x1C54    # -> CInfGame*
REMOTE_ARRAY_ORIG = 0x375A   # exe &CInfGame::m_cRemoteObjectArray
WIRE_SIZE = 39               # header length 3 + 36

CASE = {
    'name': 'CMessage117::UnmarshalMessage',
    'short': 'msg117 unmarshal',
    'exe': 0x516A80,
    'ours': ('map', '?UnmarshalMessage@CMessage117@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessage117',
    'this_size': 0x28,
    'members': ('m_targetId', 'm_sourceRes', 'm_spellRes', 'm_level',
                'm_target'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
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
        # lea [eax+0x372C] @0x6a04xx; the header comment still says 375A) --
        # carve the game base per side on the remote array offset so both
        # Find receivers land on the same address.
        remote = layout.our_offsets(pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        game_shift = REMOTE_ARRAY_ORIG - remote
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_shift = 0
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    wire = blk_alloc(44)
    dwcell = blk_alloc(4)                   # by-value dwSize, seeded below
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', wire, 44, 'ref'),
                 ('dwSize', dwcell, 4, 'val')])
    m.set_this(0, b'\x00' * size)
    m.set_this(off['m_targetId'], struct.pack('<I', 0xEEEEEEEE))
    # wire: [0,3) header, player, remote id, two 8-byte resref names,
    # level, x, y -- every offset is relative to the RUNTIME global,
    # planted nowhere: both images carry SPEC_MSG_HEADER_LENGTH == 3 in
    # .data.
    m.uc.mem_write(wire, b'SPE')
    m.uc.mem_write(wire + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(wire + 7,
                   struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(wire + 0xB, inp['sourceRes'])
    m.uc.mem_write(wire + 0x13, inp['spellRes'])
    m.uc.mem_write(wire + 0x1B,
                   struct.pack('<I', inp['level'] & 0xFFFFFFFF))
    m.uc.mem_write(wire + 0x1F, struct.pack('<i', inp['x']))
    m.uc.mem_write(wire + 0x23, struct.pack('<i', inp['y']))
    m.uc.mem_write(dwcell, struct.pack('<I', WIRE_SIZE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # Find(player, remote, &local): hit writes the local id through the
    # out-pointer (stack, effective but exempt) and returns 1; miss
    # returns 0 and the parent bails untouched.
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                            if inp['find'] else {'ret': 0})})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # straight hit: m_targetId = local, both resrefs uppercased in place
    's1-hit': dict(playerId=0xAAAA0001, remoteId=-1, localId=0x40000000,
                   find=True, sourceRes=b'blunord1', spellRes=b'melfspl1',
                   level=5, x=100, y=200),
    # dword extremes on every wire scalar
    's2-hit-extreme': dict(playerId=-0x80000000, remoteId=0x7FFFFFFF,
                           localId=-700, find=True,
                           sourceRes=b'blunord1', spellRes=b'melfspl1',
                           level=0xFFFFFFFF, x=-0x80000000, y=0x7FFFFFFF),
    # Find miss: FALSE, m_targetId untouched, no member stores at all
    's3-find-miss': dict(playerId=0xBEEF, remoteId=0x11, localId=0x1234567,
                         find=False, sourceRes=b'blunord1',
                         spellRes=b'melfspl1', level=1, x=2, y=3),
    # boundary wire: level 0, zero target point
    's4-boundary': dict(playerId=0x99, remoteId=-2, localId=-1,
                        find=True, sourceRes=b'blunord1',
                        spellRes=b'melfspl1', level=0, x=0, y=0),
}
