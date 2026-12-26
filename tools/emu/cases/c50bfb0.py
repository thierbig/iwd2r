"""0x50BFB0 CMessageSpritePetrify::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData);                                (never fires)
    rpID = *(PLAYER_ID*)(pData+3); roID = *(LONG*)(pData+7);
    if (Find(rpID, roID, &local) != TRUE)
        return FALSE;                       // nothing stored
    m_targetId = local;                     (this+4)
    m_bPetrify = *(BOOLEAN*)(pData+0xB);    (this+0xC, BYTE width)
    UTIL_ASSERT(cnt == dwSize);             (never fires -- cnt = SPEC header
                                             3 + 4 + 4 + 1 = 0xC, and sets
                                             pass dwSize=0xC)

Evidence 50BFB0.md.  Family chassis is c50b080 (CMessageSpawnPtSpawn::
UnmarshalMessage, committed passing): same CGameRemoteObjectArray::Find
stub, same fixed rarray receiver game+0x3800 (exe lea [game+0x375A]
embeds CGameRemoteObjectArray; ours walks its own offsets, normalized
by game_side), same wire ref arg.  Payload differs only: 12 bytes =
remote id pair + the low BYTE petrify flag (exe copies ONE byte at
pData+0xB -- set3 plants 0x7F junk at wire bytes 0xC..0xE so a
full-dword BOOLEAN read would store 0x7F7F7FC3 into this+0xC).

this is 0x10 on both sides: CMessage head (vptr 0, m_targetId 4,
m_sourceId 8) + BOOLEAN m_bPetrify at 0xC (BOOLEAN is BYTE, winnt.h --
the exe's *dwSize 9 in c50be80 proves the 1-byte width).  field_mapped
resolves m_targetId / m_bPetrify per side.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.

SPEC_MSG_HEADER_LENGTH (exe .data 0x85E670, file-initialized) is read
natively per side, no mapping needed.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
RARRAY_THIS_REL = 0x3800    # receiver both sides: game block + this
THIS_SIZE = 0x10

CASE = {
    'name': 'CMessageSpritePetrify::UnmarshalMessage',
    'short': 'CMessageSpritePetrify::Unmarshal',
    'exe': 0x50BFB0,
    'ours': 'CMessageSpritePetrify::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpritePetrify',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_bPetrify'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getrarr_ours': ('map',
                               '?GetRemoteObjectArray@CInfGame@@QAEPAVCGameRemoteObjectArray@@XZ')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        game_side = RARRAY_THIS_REL - game_rarray
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
        game_side = RARRAY_THIS_REL - game_rarray
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    pdata = blk_alloc(0x40)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pData', pdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.uc.mem_write(dwsize, struct.pack('<I', inp['dwSize']))
    m.set_this(off(ctx, side, 'm_targetId'),
               struct.pack('<I', inp['oldTargetId'] & 0xFFFFFFFF))
    m.set_this(off(ctx, side, 'm_bPetrify'),
               struct.pack('<B', inp['oldPetrify'] & 0xFF))
    # wire: [3]=rpID [7]=roID [0xB]=petrify byte; body bytes deterministic
    m.uc.mem_write(pdata, struct.pack('<5I',
                                      *[v & 0xFFFFFFFF for v in inp['wire']]))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game + RARRAY_THIS_REL))
    m.uc.mem_write(game + RARRAY_THIS_REL, struct.pack('<I', 0))    # count 0
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    fs = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
          'addr': addrs['find_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12,
          'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                      if inp['found'] else {'ret': 0})}
    m.add_stub(fs)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + RARRAY_THIS_REL}})
        m.add_stub({'name': 'CInfGame::GetRemoteObjectArray', 'kind': 'code',
                    'addr': addrs['getrarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + RARRAY_THIS_REL}})
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit: m_targetId := local, petrify TRUE decoded from 0xB
    # wire bytes: 55 66 00 00 | 3C 3C 00 00 | 00 00 01 00 | 0..
    #   rpID = bytes 3..6 = 0x3C3C0000, roID = bytes 7..10 = 0, petrify = 1
    'set1-hit-true': dict(dwSize=0xC, found=True, localId=0x2FA,
                          oldTargetId=0xDEADBEEF, oldPetrify=0,
                          wire=[0x5566, 0x3C3C, 0x01000000, 0, 0]),
    # miss: return FALSE, m_targetId and petrify stay stale -- the overwrite
    # witnesses (0xDEADBEEF / 0xAA) must survive untouched
    'set2-miss': dict(dwSize=0xC, found=False, localId=0x2FA,
                      oldTargetId=0xDEADBEEF, oldPetrify=0xAA,
                      wire=[0x5566, -700, 0x5A000000, 0, 0]),
    # byte-width tripwire: petrify byte 0xC3 at pData+0xB with 0x7F junk
    # planted at wire bytes 0xC..0xE -- a dword BOOLEAN read would store
    # 0x7F7F7FC3 (bytes 0xB..0xE) into this+0xC.  Layout:
    #   11 CC BB AA | DD 22 33 44 | CC BB AA C3 | 7F 7F 7F 00 | 0
    #   rpID = 0x44332211, roID = 0xAABBCCDD
    'set3-byte-width': dict(dwSize=0xC, found=True, localId=-912,
                            oldTargetId=7, oldPetrify=0x5A,
                            wire=[0x11CCBBAA, 0xDD443322, 0xC3AABBCC,
                                  0x007F7F7F, 0]),
    # hit with zero ids / zero flag and extreme local id back from Find
    'set4-zero-ids': dict(dwSize=0xC, found=True, localId=-1,
                          oldTargetId=-1, oldPetrify=1,
                          wire=[0, 0, 0, 0, 0]),
}
