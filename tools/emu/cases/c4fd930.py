"""emu case 0x4FD930 CMessageContinueDialog::MarshalMessage.

All-EQUAL row: ours' body is fully implemented (src/CMessage.cpp marker
0x4FD930, assert 9814 / 9849 / 9960) and the exe listing confirms the same
share-lock dance, the same wire order, and the same size computation.

exe body (fresh listing 0x4FD930-0x4FDD2B):

  - guards pData/dwSize NULL -> UtilAssert 0x780C00 (line 0x2656=9814).
    Undriven: both arg slots are always valid here.
  - four share-locked id dances, in wire order: m_targetId (early-exit on
    failure), then m_sourceSpriteId, m_talkerIndex, m_characterIndex
    (failure writes player 0 / object INVALID_INDEX and CONTINUES).  Each
    dance: GetShare 0x599A50(id, byte ds:0x851873, &out, -1) retried while
    the byte rc equals ds:0x851870 or ds:0x851871; SUCCESS (ds:0x85186C)
    reads out->+0x66/+0x62 and ReleaseShares 0x599E70(id, byte, -1).
    Those ds addresses are the exe's CGameObjectArray enum const table in
    .data, and their image values equal ours' compiled constants
    (SHARED=4 / DENIED=5 / SUCCESS=0 / THREAD_ASYNCH=0 / INVALID_INDEX
    dword 0x851878 = -1) -- verified byte-for-byte against
    src/CGameObjectArray.cpp -- so NO plants are needed on either side,
    including the fail arms where the exe reads 0x851878 and ours writes
    its INVALID_INDEX constant.  (The c4FCF00 docstring mislabels these
    same bytes as owner/role slots; they are the enum table.)
    The CGameObjectArray lives inside CInfGame: the exe computes
    game+0x372C inline, ours calls the real out-of-line
    CInfGame::GetObjectArray which leas OUR array member -- the PDB puts
    ours' CInfGame::m_cObjectArray at 0x36F8, 0x34 below the exe's 0x372C
    (ours' CInfGame re-declaration is smaller before the member; CInfGame
    is a Bart-lane class, so that static size delta is a known accepted
    divergence, not a port bug).  The fixture therefore plants OURS'
    chitin->game pointer 0x34 higher (exe_off - pdb_off), so both sides'
    own getters compute the SAME arena address for the array object and
    the stub's `this` token compares honestly.
  - *dwSize dead store 0xA, then nameLen+0x20, then += nextLen+0x15
    (0x20+0x15 = 0x35 = the exact wire byte count 8 + 2+name + 12 + 8 +
    2+next + 8 + 8 + 4 + 1).  STATICBUFFERSIZE ds:0x8ABE0C (image 16384 =
    ours' folded constant 0x4000) is never approached -- UtilAssert
    0x2679=9849 undriven.
  - wire: remotePlayerID(4) remoteObjectID(4) nameLen(2) name bytes
    (GetBuffer 0x7FCFFE + rep movs), entryIndex(4) marker(4)
    nameColor(4), then the source/talker/character dance pairs (8 each),
    nextDialogLen(2) nextDialog bytes, nextEntryIndex(4), flag(1);
    cnt != *dwSize -> UtilAssert 0x26E8=9960 -- driven and passing in
    every set here; GetBuffer's realloc arm undriven (nAllocLength ==
    length == requested, nRefs 1 on both sides' CString headers).

Fixture (both sides): g_pBaldurChitin -> fake chitin -> fake game
(exe literal chain ds:0x8CF6DC/+0x1C54, ours the live m_pObjectGame
offset, which the PDB confirms is also 0x1C54), one fake shared
CGameObject carrying m_remotePlayerID/m_remoteObjectID (exe literals
+0x62/+0x66, ours live offsets) handed to every successful GetShare by
the stub, and two VC6 CStringData blocks (nRefs/nDataLength/nAllocLength
+ chars) planted for m_name/m_nextDialog -- ours' compat/mfc_string.cpp
uses the same layout, so one shape serves both sides.
GetShare/ReleaseShare are stubbed on BOTH sides (exe literals vs map
symbols); the per-call rets/rets_writes sequences shape each set's rc
pattern (rets_writes slot 2 is the &out stack arg -- stack args exclude
`this`).

Sets: 'all-local' (four successes, 8 calls, full wire), 'retry-shared'
(first rc=SHARED -> the wait loop re-calls, 9 calls), 'target-fail'
(rc=6 -> *dwSize=0, early ret 8, 1 call, no buffer writes), and the
three continue-fail arms 'source-fail'/'talker-fail'/'character-fail'
(7 calls each, the failed dance's wire pair is 0 / -1).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare

OBJ_PLAYER = 2
OBJ_OBJECT = 0x1234

CASE = {
    'name': 'CMessageContinueDialog::MarshalMessage',
    'short': 'MP wire marshal: four share-locked id dances, 0x35+strlen '
             'wire bytes; ours fully implemented -> all-EQUAL',
    'exe': 0x4FD930,
    'ours': ('map', '?MarshalMessage@CMessageContinueDialog@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageContinueDialog',
    'this_size': 0x34,
    'members': ('m_targetId', 'm_entryIndex', 'm_marker', 'm_nameColor',
                'm_sourceSpriteId', 'm_nextDialog', 'm_talkerIndex',
                'm_characterIndex', 'm_nextEntryIndex', 'm_flag'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'getshare_orig': GETSHARE,
        'release_orig': RELEASESHARE,
        'gbc_orig': CHITIN_GLOBAL,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}

_NAME = b'Sala'
_NEXT = b'Hello'

_IDS = {'targetId': 3, 'sourceId': 7, 'talkerId': 11, 'charId': 13,
        'entry': 0x55, 'marker': 0x66, 'color': 0x77, 'nextEntry': 0x88,
        'flag': 1}

SETS = {
    'all-local': dict(_IDS, rets=[0, 0, 0, 0], wr=[True, True, True, True]),
    'retry-shared': dict(_IDS, rets=[4, 0, 0, 0, 0],
                         wr=[False, True, True, True, True]),
    'target-fail': dict(_IDS, rets=[6], wr=[False]),
    'source-fail': dict(_IDS, rets=[0, 6, 0, 0], wr=[True, False, True, True]),
    'talker-fail': dict(_IDS, rets=[0, 0, 6, 0], wr=[True, True, False, True]),
    'character-fail': dict(_IDS, rets=[0, 0, 0, 6],
                           wr=[True, True, True, False]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x34)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x80)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)
    name_d = blk_alloc(12 + len(_NAME))     # CStringData for m_name
    next_d = blk_alloc(12 + len(_NEXT))     # CStringData for m_nextDialog
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x34,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    # VC6 CStringData headers: [nRefs, nDataLength, nAllocLength] then
    # chars; ours' compat CString uses the identical shape.
    n = len(_NAME)
    m.uc.mem_write(name_d, struct.pack('<iii', 1, n, n) + _NAME + b'\0')
    n = len(_NEXT)
    m.uc.mem_write(next_d, struct.pack('<iii', 1, n, n) + _NEXT + b'\0')

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_entryIndex'], struct.pack('<i', inp['entry']))
    m.set_this(off['m_marker'], struct.pack('<i', inp['marker']))
    m.set_this(off['m_nameColor'], struct.pack('<I', inp['color']))
    m.set_this(off['m_sourceSpriteId'], struct.pack('<i', inp['sourceId']))
    m.set_this(off['m_name'], struct.pack('<I', name_d + 12))
    m.set_this(off['m_nextDialog'], struct.pack('<I', next_d + 12))
    m.set_this(off['m_talkerIndex'], struct.pack('<i', inp['talkerId']))
    m.set_this(off['m_characterIndex'], struct.pack('<i', inp['charId']))
    m.set_this(off['m_nextEntryIndex'], struct.pack('<i', inp['nextEntry']))
    m.set_this(off['m_flag'], struct.pack('<B', inp['flag']))

    # the chitin -> game hop: exe literal chain, ours the live
    # m_pObjectGame offset.  Each side then computes its own array member
    # address from the game pointer (exe lea +0x372C inline, ours the real
    # GetObjectArray over the PDB offset) -- ours' member sits 0x34 lower,
    # so ours' game pointer is planted GAME_ARRAY - ours_off higher and
    # both getters land on the same arena address (see docstring).
    if side == 'orig':
        a_game = CHITIN_GAME
        a_gbc = addrs['gbc_orig']
        o_player, o_object = 0x62, 0x66
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        a_gbc = addrs['gbc_ours']
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours' dynamic CRT imports memcpy (call -> jmp [slot]); vanilla's
        # static CRT has it in-image (c43b4e0 rule).  Both name/nextDialog
        # copy sites go through the same thunk, so one stub covers them.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    m.uc.mem_write(a_gbc, struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', OBJ_PLAYER))
    m.uc.mem_write(obj + o_object, struct.pack('<I', OBJ_OBJECT))

    # every successful GetShare hands back the fake CGameObject; fails
    # write nothing (the out-param stack slot keeps its stale value, but
    # the fail arms never read it).
    rets_writes = [[(2, [obj])] if ok else [] for ok in inp['wr']]
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'], 'rets_writes': rets_writes})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    return m
