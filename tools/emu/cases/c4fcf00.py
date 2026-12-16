"""emu case 0x4FCF00 CMessageDoorOpen::MarshalMessage.

EXPECTED-DIFF (c537010/c55acc0 sanctioned shape): ours' body is the
deliberate ADR 0002 empty stub (src/CMessage.cpp marker 0x4FCF00 NOTE:
sending is host/client-only MP wire code and single player never opens a
session), while the exe marshals the door-open message for real.  The
whole divergence is the point of the case.

The exe body (fresh listing, listed line numbers 9194/9235/9265):

  - guards pData/dwSize NULL -> UtilAssert 0x780C00 (line 0x23EA,
    0x8ABE54/0x8ABE84).  Undriven here, like c504c40's shape-assert arm.
  - share-locks each id through the CGameObjectArray embedded in
    CInfGame: array this = [ds:0x8CF6DC -> +0x1C54] + 0x372C;
    GetShare 0x599A50(id, roleByte ds:0x851873, &outObj, -1) returns the
    owner byte.  Owners ds:0x851870/ds:0x851871 retry the call (wait
    loop); owner ds:0x85186C is the local player: outObj->+0x66 is the
    remote object id and outObj->+0x62 the remote player id, followed by
    ReleaseShare 0x599E70(id, roleByte, -1).  Any other owner is remote:
    the id's own dword stays 0 (ebp was zeroed at entry) and the player
    dword is ds:0x851878.
  - *dwSize = 0x11.  STATICBUFFERSIZE ds:0x8ABE0C < 0x11 -> UtilAssert
    (line 0x2413, 0x8ABE38) -- driven by the 'small-buffer' set via a
    noreturn UtilAssert stub (c7122e0 shape).
  - writes the 17-byte wire buffer *pData: +0 targetObject dword, +4
    targetPlayer dword, +8 sourcePlayer dword, +0xC sourceObject dword
    (the two halves really are mirrored like that), +0x10 the m_bOpen
    byte from this+0xC.  *dwSize != 0x11 -> UtilAssert (line 0x2431,
    0x8A89EC) -- unreachable by construction.

Reach contract: 'local-both'/'remote-both' run to a normal ret 8 on the
exe side with four recorded stub calls
(GetShare, ReleaseShare, GetShare, ReleaseShare) and 17 recorded buffer
bytes; 'small-buffer' stops at UtilAssert(0x2413, ...) after the same
four calls.  ours' side runs its empty body: no calls, no writes, normal
void return -- every set DIFFs, on the call list and the buffer bytes.

No evidence file is written for this case: the row's kept divergence is
documented in docs/evidence/4FCF00.md's exemption and the source NOTE,
and the sweep (evidence-backed trace rows only) never sees it.
"""

import struct

CHITIN_GLOBAL = 0x8CF6DC   # g_pBaldurChitin (exe .data)
RC_G1 = 0x851870           # GetShare owner byte that retries the call (1)
RC_G2 = 0x851871           # the other retry owner byte (0)
RC_SELF = 0x85186C         # local-player owner byte
ROLE = 0x851873            # local player id byte handed to Get/ReleaseShare
PLAYER_REMOTE = 0x851878   # remote player id dword used in the remote branch
STATIC_BUF = 0x8ABE0C      # STATICBUFFERSIZE (image value 16384)

CASE = {
    'name': 'CMessageDoorOpen::MarshalMessage',
    'short': 'MP wire marshal: exe share-locks both ids and writes 17 '
             'bytes; ours is the deliberate ADR 0002 empty stub -> '
             'expected DIFF (c537010 shape)',
    'exe': 0x4FCF00,
    'ours': ('map', '?MarshalMessage@CMessageDoorOpen@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageDoorOpen',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bOpen'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'getshare': 0x599A50,
        'release': 0x599E70,
        'util_assert': 0x780C00,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x20)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel overwritten
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<i', inp['sourceId']))
    m.set_this(off['m_bOpen'], struct.pack('<B', inp['bOpen']))
    if side == 'orig':
        # exe-only fixture: fake CChitin -> CInfGame hop (the embedded
        # CGameObjectArray lives at game+0x372C), one fake shared-object
        # record, and the network role bytes; all host-planted so none of
        # it enters the record.  ours reads none of it (empty body).
        chitin = blk_alloc(0x2000)
        game = blk_alloc(0x3800)
        obj = blk_alloc(0x80)
        m.uc.mem_write(CHITIN_GLOBAL, struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
        m.uc.mem_write(obj + 0x62, struct.pack('<I', inp['remotePlayerId']))
        m.uc.mem_write(obj + 0x66, struct.pack('<I', inp['remoteObjectId']))
        m.uc.mem_write(RC_G1, bytes([inp['rcOther1']]))
        m.uc.mem_write(RC_G2, bytes([inp['rcOther2']]))
        m.uc.mem_write(RC_SELF, bytes([inp['rcSelf']]))
        m.uc.mem_write(ROLE, bytes([inp['role']]))
        m.uc.mem_write(PLAYER_REMOTE, struct.pack('<I', inp['roleRemote']))
        if inp.get('staticBuf') is not None:
            m.uc.mem_write(STATIC_BUF, struct.pack('<I', inp['staticBuf']))
            m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                        'addr': addrs['util_assert'], 'conv': 'cdecl',
                        'nargs': 4, 'pop': 0, 'noreturn': True})
        m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                    'addr': addrs['getshare'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    'default': {'ret': inp['rc'],
                                'writes': [(2, [obj])]}})
        m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                    'addr': addrs['release'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    # both ids resolve to the local player: wire carries the fake object's
    # remote ids (+0x66 object / +0x62 player) at all four dwords.
    'local-both': dict(targetId=0x401, sourceId=0x402, bOpen=1,
                       role=2, rc=2, rcSelf=2, rcOther1=1, rcOther2=0,
                       roleRemote=3, remoteObjectId=0x8888,
                       remotePlayerId=0x7777),
    # owner byte matches no retry owner and not the local player: both ids
    # take the remote branch -- object dwords 0, player dwords ds:0x851878.
    'remote-both': dict(targetId=0x401, sourceId=0x402, bOpen=0,
                        role=2, rc=2, rcSelf=7, rcOther1=1, rcOther2=0,
                        roleRemote=3, remoteObjectId=0x8888,
                        remotePlayerId=0x7777),
    # marshal completes both share dances, then STATICBUFFERSIZE (0x10)
    # < 0x11 stops the run at UtilAssert line 0x2413 (noreturn stub).
    'small-buffer': dict(targetId=0x5A5A, sourceId=0x5A5B, bOpen=1,
                         role=4, rc=4, rcSelf=4, rcOther1=1, rcOther2=0,
                         roleRemote=9, remoteObjectId=0x41414141,
                         remotePlayerId=0x42424242, staticBuf=0x10),
}
