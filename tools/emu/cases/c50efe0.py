"""0x50EFE0 CMessageStartFollow::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData);                                (never fires)
    rpID = *(PLAYER_ID*)(pData+3); roID = *(LONG*)(pData+7);
    if (Find(rpID, roID, &local) != TRUE)
        return FALSE;                       // nothing stored
    m_targetId = local;                     (this+4)
    // NOTE (ours + exe): no trailing cnt assert -- shared omission, cf.
    // src/CMessage.cpp CMessageStartFollow::UnmarshalMessage.  dwSize is
    // therefore never checked; sets pass the true cnt 3+4+4 = 0xB anyway.

Evidence 50EFE0.md.  Family chassis is c50bfb0 (CMessageSpritePetrify::
UnmarshalMessage, committed passing): same CGameRemoteObjectArray::Find
stub, same fixed rarray receiver game+0x3800 (exe lea [game+0x375A]
embeds CGameRemoteObjectArray; ours walks its own offsets, normalized
by game_side), same wire ref arg.  Payload differs only: 11 bytes =
the remote id pair, no trailing flag byte (set3 plants 0x7F junk at
wire bytes 0xC..0xE so a third dword read at pData+0xB would consume
0x7F7F7FC3 -- neither side does).

this is 0xC on both sides: CMessage head only (vptr 0, m_targetId 4,
m_sourceId 8) -- CMessageStartFollow adds no members (src/CMessage.h).
field_mapped resolves m_targetId per side.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.

SPEC_MSG_HEADER_LENGTH (exe .data 0x85E670, file-initialized) is read
natively per side, no mapping needed.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
RARRAY_THIS_REL = 0x3800    # receiver both sides: game block + this
THIS_SIZE = 0xC

CASE = {
    'name': 'CMessageStartFollow::UnmarshalMessage',
    'short': 'CMessageStartFollow::Unmarshal',
    'exe': 0x50EFE0,
    'ours': 'CMessageStartFollow::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStartFollow',
    'this_size': THIS_SIZE,
    'members': ('m_targetId',),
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
    # wire: [3]=rpID [7]=roID; body bytes deterministic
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
    # hit: m_targetId := local
    # wire bytes: 66 55 00 00 | 3C 3C 00 00 | ..  -> rpID = 0x3C3C00, roID = 0
    'set1-hit': dict(dwSize=0xB, found=True, localId=0x2FA,
                     oldTargetId=0xDEADBEEF,
                     wire=[0x5566, 0x3C3C, 0, 0, 0]),
    # miss: return FALSE, m_targetId stays stale -- the overwrite witness
    # (0xDEADBEEF) must survive untouched
    #   rpID = 0xAABBCC00, roID = 0x345678AA
    'set2-miss': dict(dwSize=0xB, found=False, localId=0x2FA,
                      oldTargetId=0xDEADBEEF,
                      wire=[0x5566, 0xDDAABBCC, 0x12345678, 0, 0]),
    # payload-width tripwire: the pair is exactly 8 bytes at pData+3;
    # junk C3 7F 7F 7F planted at wire bytes 0xB..0xE -- a third dword
    # read at pData+0xB would consume 0x7F7F7FC3 (neither side does).
    # Layout: AA BB CC 11 | 22 33 44 DD | CC BB AA C3 | 7F 7F 7F 00 | 0
    #   rpID = 0x44332211, roID = 0xAABBCCDD
    'set3-junk-after': dict(dwSize=0xB, found=True, localId=0x1234,
                            oldTargetId=7,
                            wire=[0x11CCBBAA, 0xDD443322, 0xC3AABBCC,
                                  0x7F7F7F00, 0]),
    # hit with zero ids and extreme local id back from Find
    'set4-zero-ids': dict(dwSize=0xB, found=True, localId=-1,
                          oldTargetId=-1,
                          wire=[0, 0, 0, 0, 0]),
}
