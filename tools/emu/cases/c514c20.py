"""0x514C20 CMessage103::UnmarshalMessage(pData, dwSize) -> BOOL.

    UTIL_ASSERT(pData != NULL);                       (0x773d, line 30525,
                                                       never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;           exe `mov esi,
                                                       [0x85e670]` 0x514c45
                                                       (image byte 3; ours
                                                       ?SPEC_MSG_HEADER_
                                                       LENGTH@CNetwork@@2HB
                                                       = 3, src/CNetwork.cpp:77)
    playerId = *(DWORD*)(pData + cnt);                0x514c4a (+3)
    objectId = *(DWORD*)(pData + cnt + 4);            (+7)
    if (!g_pBaldurChitin->GetObjectGame()->
            GetRemoteObjectArray()->Find(
            playerId, objectId, localObjectID))      remote array receiver
                                                      `lea ecx,[edx+0x375a]`
                                                      0x514c69 (exe constant;
                                                      ours CInfGame.h:608
                                                      static_assert 0x375A),
                                                      call 0x59b300; ours
                                                      0x59f180; gate
                                                      `cmp eax,1; jne` 0x514c76
        return FALSE;                                 0x514ca3 `xor eax,eax;
                                                       ret 8` -- NO member
                                                       stores on the miss
                                                       path (the Find gate
                                                       sits BEFORE the
                                                       m_targetId store on
                                                       both sides)
    m_targetId = localObjectID;                       `mov eax,[esp+0x10];
                                                       mov [ebx+4],eax`
                                                       0x514c7d
    field_C = *(BYTE*)(pData + 11);                   `mov cl,[esi+edi]` --
                                                       esi evolved 3 -> 7
                                                       (0x514c5f add esi,4)
                                                       -> 11 (0x514c6f add
                                                       esi,4), so [esi+edi]
                                                       = pData+11 here
    m_idPlayer = *(DWORD*)(pData + 12);               `inc esi` 0x514c87 ->
                                                       esi 12; [esi+edi]
                                                       0x514c8b -> this+0xe
    m_nCharacterPortraitSlotNumber =
        *(DWORD*)(pData + 16);                        [esi+edi+4] 0x514c91
                                                       -> this+0x12
    return TRUE;                                      `mov eax,1; ret 8`

Wire layout +3/+7/+11/+12/+16 matches ours line for line
(src/CMessage.cpp:28270).  The exe never validates dwSize (ours'
"// NOTE: Missing trailing guard." documents exactly that -- no
divergence to waive; like 0x5149a0 the dead by-value dwSize stack slot
is dead on both sides and neither writes *dwSize).

Scratch-shape note (same artifact as 0x514AE0): the exe places
localObjectID in the CALLER's pData argument slot -- `lea ebp,
[esp+0x14]` 0x514c62 at ESP=E-16 resolves to E+4 -- and reloads it from
there at 0x514c7d after Find writes it, with the real pData surviving
in edi for the wire reads.  Ours keeps localObjectID in its own frame.
The Find stub therefore writes through stack_args[2] into stack space
that the state compare does not cover on either side, and the reloaded
value is inp['localId'] on both sides by construction -- invisible to
the compare, documented here rather than masked.

One boundary stub, real-compare (NOT inline_ok -- its arg list is the
seam proof):

  CGameRemoteObjectArray::Find (exe 0x59B300 / ours 0x59F180): writes
  localObjectID into stack_args[2] (the int& out-param) and returns
  TRUE/FALSE; the returned value is the control-flow driver -- sets
  flip it 1 -> 0, which flips the m_targetId/field_C/m_idPlayer/
  portrait stores AND the BOOL return (verbose per-side calls: Find
  ret 1/0 shown on both sides).  The Find receiver arg compares the
  remote-array walk: exe inline `lea ecx,[edx+0x375a]` off the game
  block, ours the same live offset via layout.our_offsets (game_shift
  pattern from c505c00/c514500, m_cRemoteObjectArray in place of
  m_cObjectArray).  The out-param POINTER arg differs per side (exe
  caller-slot vs ours callee-local) exactly like 0x5149a0, whose Find
  stub passed 4/4 with full arg_masks -- the harness compares pointee
  bytes, not raw pointer values.

Returns 'u32' (BOOL) like c514630/c5149a0 -- unlike MarshalMessage,
EAX IS the contract (TRUE=1 hit, FALSE=0 miss).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_REMOTE_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
HDR = 3                     # [0x85e670] = SPEC_MSG_HEADER_LENGTH (both)

CASE = {
    'name': 'CMessage103::UnmarshalMessage',
    'short': 'Message103::Unmarshal',
    'exe': 0x514C20,
    'ours': 'CMessage103::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage103',
    'this_size': 0x16,                      # 0xC header + 10 payload bytes
    'members': ('m_targetId', 'field_C', 'm_idPlayer',
                'm_nCharacterPortraitSlotNumber'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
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
    this = blk_alloc(0x16)
    pdata = blk_alloc(0x20)                  # 3 hdr + 17 payload bytes
    dwsize = blk_alloc(4)                    # by value, never read/written
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # covers game + 0x375A
    game_side = game + remote_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x16,
                [('pData', pdata, 0x20, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    # pre-state distinct from the wire values so the hit sets prove the
    # stores fire and the miss sets prove they don't
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['field_C'], struct.pack('<B', 0x77))
    m.set_this(off['m_idPlayer'], struct.pack('<I', 0xBEEFBEEF))
    m.set_this(off['m_nCharacterPortraitSlotNumber'],
               struct.pack('<i', -1))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # planted wire message: 3-byte header (never validated), then the
    # SPEC fields at +3/+7/+11/+12/+16 -- identical bytes per side.
    wire = (struct.pack('<3B', 0xC0, 0xDE, 0xC0)
            + struct.pack('<ii', inp['playerId'], inp['objectId'])
            + struct.pack('<B', inp['fieldC'])
            + struct.pack('<I', inp['idPlayer'])
            + struct.pack('<i', inp['portrait']))
    m.uc.mem_write(pdata, wire)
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
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # hit: Find -> TRUE, all four members overwritten from the wire,
    # return 1
    'set1-hit': dict(targetId=0x1111, playerId=0x1234, objectId=0x5678,
                     hit=True, localId=0x8888, fieldC=0x5A,
                     idPlayer=0xAABBCCDD, portrait=0x6040),
    # miss: Find -> FALSE, every member keeps its init value, return 0
    'set2-miss': dict(targetId=-2, playerId=0x11223344, objectId=-700,
                      hit=False, localId=0x7777, fieldC=0xFF,
                      idPlayer=0x80000000, portrait=-2),
    # hit with extreme wire values: min/max signed pair, max idPlayer
    'set3-hit-alt': dict(targetId=0x7FFF, playerId=0x7FFFFFFF,
                         objectId=-0x80000000, hit=True, localId=0x9999,
                         fieldC=0, idPlayer=0xFFFFFFFF, portrait=-1),
    # miss with different values: still FALSE, still no stores
    'set4-miss-big': dict(targetId=0x1234, playerId=0xBEEF, objectId=0x4444,
                          hit=False, localId=0x12345678, fieldC=0x7F,
                          idPlayer=0x12345678, portrait=-0x80000000),
}
