"""0x5149A0 CMessageWeaponImmumityUpdate::UnmarshalMessage(pData, dwSize)
-> BOOL.

    UTIL_ASSERT(pData != NULL);                       (0x5149bc, line 30388,
                                                       never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;           exe `mov eax,
                                                       [0x85e670]` 0x5149c8
                                                       (image byte 3; ours
                                                       ?SPEC_MSG_HEADER_
                                                       LENGTH@CNetwork@@2HB
                                                       = 3, src/CNetwork.cpp:77)
    playerId = *(DWORD*)(pData + cnt);                0x5149cd (+3)
    objectId = *(DWORD*)(pData + cnt + 4);            (+7)
    immunitySize = *(DWORD*)(pData + cnt + 8);        (+11)
    if (!m_weaponImmunities.Unmarshal(pData + cnt + 12, immunitySize))
                                                      receiver `lea ecx,
                                                       [ebp+0xc]` this+0xC,
                                                       call 0x4e7290;
                                                       ours 0x61d7c0
        return FALSE;
    if (g_pBaldurChitin->GetObjectGame()->GetRemoteObjectArray()->Find(
            playerId, objectId, localObjectID) != TRUE)
                                                      remote array receiver
                                                       `lea ecx,[eax+0x375a]`
                                                       (exe constant; ours
                                                       CInfGame.h:608
                                                       static_assert 0x375A),
                                                       call 0x59b300; ours
                                                       0x59f180; gate
                                                       `cmp eax,1` 0x5149fb
        return FALSE;                                 `xor eax,eax; ret 8`
    m_targetId = localObjectID;                       `mov [ebp+4],edx`
                                                       0x514a12
    return TRUE;                                      `ret 8` with eax=1

The exe never validates dwSize (ours' "// NOTE: Missing trailing
guard." documents exactly that -- no divergence to waive; the exe goes
further and reuses the dead by-value dwSize stack slot as the
localObjectID local, a scratch shape difference invisible to the state
compare since neither side writes *dwSize).

Two boundary stubs, both real-compare (NOT inline_ok -- their arg
lists are the seam proof):

  CImmunitiesWeapon::Unmarshal (exe 0x4E7290 / ours 0x61d7c0): void
  body stubbed no-write; arg_masks compare receiver this+0xC (ours
  passes the same embedded list), the payload pointer pData+15
  (identical per side -- the planted wire buffer) and the size.  Ours'
  Unmarshal body is deliberately different like Marshal's (src/
  CImmunities.cpp NOTE), so the boundary is the comparison point;
  everything upstream (header fetch chain, payload pointer arithmetic)
  and downstream (Find gate, m_targetId store, retval) runs for real.

  CGameRemoteObjectArray::Find (exe 0x59B300 / ours 0x59F180): writes
  localObjectID into stack_args[2] (the int& out-param) and returns
  TRUE/FALSE; the returned value is the control-flow driver -- sets
  flip it 1 -> 0, which flips both the m_targetId store and the BOOL
  return (verbose per-side calls: Find ret 1/0 shown on both sides).
  The Find receiver arg compares the remote-array walk: exe inline
  `lea ecx,[eax+0x375a]` off the game block, ours the same live offset
  via layout.our_offsets (game_shift pattern from c505c00/c514500,
  with m_cRemoteObjectArray in place of m_cObjectArray).

Returns 'u32' (BOOL) like c514630 -- unlike MarshalMessage, EAX IS the
contract (TRUE=1 hit, FALSE=0 miss).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_REMOTE_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
HDR = 3                     # [0x85e670] = SPEC_MSG_HEADER_LENGTH (both)

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::UnmarshalMessage',
    'short': 'MessageWImmum::Unmarshal',
    'exe': 0x5149A0,
    'ours': 'CMessageWeaponImmumityUpdate::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageWeaponImmumityUpdate',
    'this_size': 0x28,                      # 0xC header + 0x1C immunities
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'unmarshal_orig': 0x4E7290,
              'unmarshal_ours': ('map',
                                 '?Unmarshal@CImmunitiesWeapon@@QAEXPAEI@Z'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'hdrlen_orig': 0x85E670,
              'hdrlen_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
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
        game_remote = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        remote_shift = GAME_REMOTE_ORIG - game_remote
    else:
        chitin_game, game_remote = CHITIN_GAME_ORIG, GAME_REMOTE_ORIG
        remote_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x28)
    pdata = blk_alloc(0x30)                  # 3 hdr + 12 fields + payload
    dwsize = blk_alloc(4)                    # by value, never read/written
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # covers game + 0x375A
    game_side = game + remote_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('pData', pdata, 0x30, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # planted wire message: 3-byte header (never validated), then the
    # SPEC fields at +3/+7/+11 and the immunity payload at +15 --
    # identical bytes per side.
    wire = (struct.pack('<3B', 0xC0, 0xDE, 0xC0)
            + struct.pack('<iiii', inp['playerId'], inp['objectId'],
                          inp['isize'], 0x5A5A5A5A)
            + b''.join(struct.pack('<HIIH', 0xA0 + i, 0xB0000000 + i,
                                   0xC0000000 + i, 0xD000 + i)
                       for i in range(2)))
    m.uc.mem_write(pdata, wire[:0x30])
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    # header length constant: one source of truth per side
    m.uc.mem_write(addrs['hdrlen_' + side], struct.pack('<i', HDR))

    # CGameRemoteObjectArray::Find: out-param write + TRUE/FALSE return
    # (the control-flow driver -- flipped across sets)
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 1 if inp['hit'] else 0,
                            'writes': [(2, [inp['localId']])],
                            }})
    # CImmunitiesWeapon::Unmarshal boundary stub (deliberate deviation
    # in ours' body -- see docstring): void, no writes.
    m.add_stub({'name': 'CImmunitiesWeapon::Unmarshal', 'kind': 'code',
                'addr': addrs['unmarshal_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # hit: Find -> TRUE, m_targetId overwritten with localObjectID,
    # return 1; one-element payload (14 bytes)
    'set1-hit': dict(targetId=0x1111, playerId=0x1234, objectId=0x5678,
                     hit=True, localId=0x8888, isize=0xE),
    # miss: Find -> FALSE, m_targetId keeps its init value, return 0
    'set2-miss': dict(targetId=-2, playerId=0x11223344, objectId=-700,
                      hit=False, localId=0x7777, isize=0xE),
    # hit with empty immunities: Unmarshal size 0, still TRUE path
    'set3-hit-empty': dict(targetId=0x7FFF, playerId=0x7FFFFFFF,
                           objectId=-0x80000000, hit=True, localId=0x9999,
                           isize=0),
    # miss with two-element payload: Unmarshal size 0x1C, then FALSE
    'set4-miss-big': dict(targetId=0x1234, playerId=0xBEEF, objectId=0x4444,
                          hit=False, localId=0x12345678, isize=0x1C),
}
