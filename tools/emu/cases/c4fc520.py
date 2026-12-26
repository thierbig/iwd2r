"""0x4FC520 CMessageDisplayTextRef::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires; tag 0x21E5
                                                        @0x4fc52c-0x4fc547)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));        (0x4fc574 call 0x599a50,
                                                        receiver lea [game+
                                                        0x372c] @0x4fc56e; retry
                                                        je 0x4fc54f @0x4fc588
                                                        SHARED [0x851870]=4 and
                                                        @0x4fc595 DENIED
                                                        [0x851871]=5; SUCCESS
                                                        [0x85186c]=0
                                                        @0x4fc59f-0x4fc5a2)
    hit:  remotePlayerID = pObject->[0x62]             (ebp @0x4fc5ab, read
          remoteObjectID = pObject->[0x66]              PRE-release; ebx
                                                        @0x4fc5a8)
          ReleaseShare(targetId, THREAD_ASYNCH, -1)    (0x4fc5ce call 0x599e70)
    miss: remotePlayerID = 0 (xor ebp,ebp)             (@0x4fc5db)
          remoteObjectID = INVALID_INDEX               ([0x851878]=0xFFFFFFFF,
                                                        ebx @0x4fc5d4-0x4fc5d5)
    *dwSize = 0x1D (29)                                (@0x4fc5dd-0x4fc5e1)
    assert STATICBUFFERSIZE >= 0x1D                    (cmp [0x8abe0c],0x1d jae
                                                        @0x4fc5e7, tag 0x2201)
    wire[0x00] = remotePlayerID                        ([buf] = ebp @0x4fc60b)
    wire[0x04] = remoteObjectID                        ([buf+4] = ebx @0x4fc60f)
    wire[0x08] = m_name          STRREF [esi+0xc]      (@0x4fc614-0x4fc617)
    wire[0x0C] = m_text          STRREF [esi+0x10]     (@0x4fc61a-0x4fc61f)
    wire[0x10] = m_nameColor     COLORREF [esi+0x14]   (@0x4fc622-0x4fc627)
    wire[0x14] = m_textColor     COLORREF [esi+0x18]   (@0x4fc62a-0x4fc62f)
    wire[0x18] = m_marker        LONG [esi+0x1c]       (@0x4fc632-0x4fc637)
    wire[0x1C] = m_moveToTop     BOOLEAN byte [esi+0x20](@0x4fc63c-0x4fc645)
    assert *dwSize == 0x1D                             (tag 0x222A @0x4fc648-
                                                        0x4fc664; never fires)

Same GetShare machinery as 4FBE00 (pObject through the reused stack slot;
slot address per-image -> ppObj arg masked 0).  Wire body is 29 bytes
(7 dwords + BOOLEAN byte) vs CutSceneMode's 9.  Exe preamble reads the game
via [chitin_orig+0x1c54] with no calls (@0x4fc54f); ours reaches it through
GetObjectGame()/GetObjectArray() getters that execute natively (globals
planted) and record nothing -- only the stubbed GetShare/ReleaseShare enter
the call records on either side.  this is 0x24 (fields end at +0x20).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant; ours resolved live)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}   # m_remotePlayerID (c4fae00)
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}   # m_remoteObjectID

CASE = {
    'name': 'CMessageDisplayTextRef::MarshalMessage',
    'short': 'CMessageDisplayTextRef::Marshal',
    'exe': 0x4FC520,
    'ours': 'CMessageDisplayTextRef::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayTextRef',
    'this_size': 0x24,          # fields end at +0x20 (moveToTop byte) both
    'members': ('m_targetId', 'm_sourceId', 'm_name', 'm_text',
                'm_nameColor', 'm_textColor', 'm_marker', 'm_moveToTop'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    ppdata = blk_alloc(0x40)     # *ppData = buffer at ppdata+8 (29-byte wire)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)       # m_remote*ID at +0x62/+0x66 both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_name'], struct.pack('<i', inp['name']))
    m.set_this(off['m_text'], struct.pack('<i', inp['text']))
    m.set_this(off['m_nameColor'], struct.pack('<I', inp['nameColor']))
    m.set_this(off['m_textColor'], struct.pack('<I', inp['textColor']))
    m.set_this(off['m_marker'], struct.pack('<i', inp['marker']))
    m.set_this(off['m_moveToTop'], struct.pack('<B', inp['moveToTop']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\xEE' * 0x20)   # wire garbage: hits register
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, 0, None]}   # BYTE flag; ppObj slot
                                                      # address is per-image
    if inp.get('retry'):
        gs['rets'] = inp['retry']           # e.g. [5, 0]: DENIED then SUCCESS
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # hit: full field set on the wire, moveToTop = 1
    'set1-hit': dict(targetId=0x4001, name=0x2A0100, text=0x2A0200,
                     nameColor=0x11, textColor=0x22, marker=5, moveToTop=1,
                     playerId=0x11111111, objectId=0x22222222,
                     hit=True, retry=()),
    # miss: playerId 0 / INVALID_INDEX on the wire, no ReleaseShare
    'set2-miss': dict(targetId=0x4002, name=-1, text=-2,
                      nameColor=0xAB, textColor=0xCD, marker=-700,
                      moveToTop=0xAB, playerId=0xBEEF, objectId=-700,
                      hit=False, retry=()),
    # DENIED once then SUCCESS (loop back to GetShare)
    'set3-retry-denied': dict(targetId=-2, name=0x7FFFFFFF, text=-0x80000000,
                              nameColor=0xFF000000,
                              textColor=0x00FF0000,  # lint: ok RGB color value, not an address
                              marker=0x7FFFFFFF, moveToTop=1,
                              playerId=0x7FFFFFFF, objectId=-0x80000000,
                              hit=True, retry=(5, 0)),
    # SHARED once then SUCCESS (the other retry code)
    'set4-retry-shared': dict(targetId=-3, name=0x2A00, text=0x2A01,
                              nameColor=0xFF000001, textColor=0xFF000002,
                              marker=-1, moveToTop=0x80,
                              playerId=-1, objectId=0x40000000,
                              hit=True, retry=(4, 0)),
    # all-zero fields: lanes identical, 0x1D write still observes
    'set5-zero': dict(targetId=0, name=0, text=0, nameColor=0, textColor=0,
                      marker=0, moveToTop=0, playerId=0, objectId=0,
                      hit=True, retry=()),
}
