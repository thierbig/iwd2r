"""0x5089E0 CMessageStartTextScreen::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {                               (hit)
        playerId = pObject->m_remotePlayerID;          (+0x62 vanilla / +0x6C ours)
        objectId = pObject->m_remoteObjectID;          (+0x66 vanilla / +0x70 ours)
        ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    } else { playerId = 0; objectId = -1; }            (miss: image default dword
                                                        vanilla 0x851878 / ours
                                                        0xbf386c, both -1; NO
                                                        ReleaseShare, continues)
    m_screen.CopyToString(&localCString);      (this +0xC; callee stubbed)
    len = localCString.GetLength();                    ([data-8] after the stub write)
    *dwSize = len + 9;                                 (payload-only)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (never fires here)
    (*pData)[0] = playerId;  [4] = objectId;  [8] = (BYTE)len;
    memcpy((*pData)+9, resrefChars, len);              (vanilla: GetBuffer + inline
                                                        rep movsd/movsb; ours:
                                                        GetBuffer + imported
                                                        memcpy IAT thunk)
    UTIL_ASSERT(cnt == *dwSize);                       (never fires here)
    localCString.~CString();

Byte-identical exe twin of 0x511640 apart from the assert
line ids (0x4ce6/0x4d01/0x4d1c) and the resref member's name
(m_screen at +0xC, evidence 5089E0.md class identity).  The port
differs from CMessage83's in two absorbed ways: its header dwords
are stored via imported memcpy (inline_ok iat copy, state-compared)
and it used to copy the resref through a local CResRef temp --
removed to match the exe's single member CopyToString (0x505CED
is the 505C00 twin; same shape here).  Every MFC
consumer is stubbed: CopyToString writes a fake CString data pointer (a
block with the length dword at ptr-8, chars at ptr) into its out-param, and
GetBuffer's ret feeds the same block to the copy -- so the body's reads
([ptr-8] length) and the wire bytes are fully driven by the case.

Slot shapes checked before writing this: vanilla keeps the local CString at
[esp+0x10]; ours constructs it on a reused stack slot (same 'STACK*'
normalization as c511d00, so the reuse cannot leak into the verdict).
Ours' extra CString default-ctor call (vanilla inlines it) is inline_ok;
the imported memcpy is the iat+copy+inline_ok stub of c515010/c511d00.

The miss path is the interesting one: no ReleaseShare, playerId forced to 0
and objectId to the image default dword (both images hold -1 at vanilla
0x851878 / ours 0xbf386c -- verified equal in c511d00) -- then the body
CONTINUES into the same wire build with the defaulted pair.

m_screen (this+0xC, 8 bytes) and m_sourceId (this+8) are seeded
with sentinels and never touched: CopyToString is stubbed, so only
the m_screen ADDRESS (this-relative, equal on both sides) is observed.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct

# ours offsets verified against the CURRENT branch build's codegen (this
# tree links the embedded CGameObjectArray at game+0x3690; c511d00's
# 0x36C4 was measured on the p3/emu-e build): ours' decoded GetShare `this`
# was game+0x36F8 = (game+0x68 seeded at chitin+0x17EC) + 0x3690.  m_pObjectGame
# = chitin+0x17EC is confirmed by the deref itself.  The seed below writes
# game + (0x372C - 0x3690) so BOTH sides land the array at game+0x372C.
CHITIN_GAME = {'orig': 0x1C54, 'ours': 0x17EC}   # -> CInfGame*
GAME_ARRAY = {'orig': 0x372C, 'ours': 0x3690}    # embedded array offset
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x6C}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x70}
GAME_SHIFT = GAME_ARRAY['orig'] - GAME_ARRAY['ours']

CASE = {
    'name': 'CMessageStartTextScreen::MarshalMessage',
    'short': 'CMessageStartText::Marshal',
    'exe': 0x5089E0,
    'ours': 'CMessageStartTextScreen::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStartTextScreen',
    'this_size': 0x14,                      # vptr + base ids + CResRef at 0xC
    'members': ('m_targetId', 'm_sourceId', 'm_screen'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'copytostring_orig': 0x78A9F0,
              'copytostring_ours': ('map',
                                    '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
              'getbuffer_orig': 0x7FCFFE,
              'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
              'ctor_ours': ('map', '??0CString@@QAE@XZ'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              # our rebuild imports memcpy; vanilla inlines rep movsd+movsb.
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    buf_need = 0x20 + 9 + len(inp['resref'])
    this = blk_alloc(0x14)
    ppdata = blk_alloc(max(0x40, buf_need))  # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    rblk = blk_alloc(8 + len(inp['resref']))  # fake CString data: len at -8
    rdata = rblk + 8
    game_side = game + (GAME_SHIFT if side == 'ours' else 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('ppData', ppdata, max(0x40, buf_need), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(this + off['m_screen'], b'\x99' * 8)  # stub's this, unread
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(rblk, struct.pack('<I', len(inp['resref'])))
    m.uc.mem_write(rdata, inp['resref'])
    m.uc.mem_write(chitin + CHITIN_GAME[side], struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = [5]                  # DENIED once, then SUCCESS
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'writes': [(0, [rdata])], 'ret': 0}})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': [rdata]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # vanilla inlines the local CString's default construction; our
        # rebuild may call the imported ctor on a reused stack slot.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # vanilla inlines the copy (rep movsd + movsb); ours imports memcpy
        # through the vcruntime140 IAT (call -> jmp dword ptr [slot]).
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # hit: both ids from the object, plain string length
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     hit=True, retry=False, resref=b'AR3000'),
    # miss: no ReleaseShare, playerId 0 / objectId -1 (image default) on the wire
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      hit=False, retry=False, resref=b'AR3000'),
    # DENIED once then SUCCESS (loop back to GetShare)
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, hit=True, retry=True,
                              resref=b'AB'),
    # empty string: *dwSize = 9, length byte zero, no copy iterations
    'set4-empty-string': dict(targetId=0, playerId=0, objectId=-1,
                              hit=True, retry=False, resref=b''),
    # odd length exercises the movsb tail (vanilla) vs memcpy (ours)
    'set5-odd-length': dict(targetId=0x99, playerId=-5, objectId=0x7F001,
                            hit=True, retry=False, resref=b'ODD'),
}
