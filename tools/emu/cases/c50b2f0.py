"""0x50B2F0 CMessageSpriteDeath::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                     (never fires)
    rpID = *(PLAYER_ID*)(pData+3); roID = *(LONG*)(pData+7);
    if (Find(rpID, roID, &local) != TRUE)
        return FALSE;                       // nothing stored (0x50B2F0 exe:
                                            // Find miss -> return 0, same bail
                                            // shape as SpawnPtSpawn c50b080,
                                            // NOT the SetVariable both-branch)
    m_targetId = local;                     (this+4)
    m_nDeathType = *(DWORD*)(pData+0xB);    (this+0xC)
    UTIL_ASSERT(cnt == dwSize);             (trailing guard, 0xF; never fires)
    return TRUE;

Wire includes the 3-byte SPEC transport header (CNetwork::SPEC_MSG_HEADER_
LENGTH): [0..2] header, [3..6] rpID, [7..0xA] roID, [0xB..0xE] deathType,
dwSize 0xF.

Chassis is c50b080 (CMessageSpawnPtSpawn::UnmarshalMessage, committed
EQUAL): same Find stub, same fixed rarray receiver game+0x3800 (exe
lea [game+0x375A] embeds CGameRemoteObjectArray; ours walks its own
offsets, normalized by game_side), same wire ref + dwSize val args.
this is 0x10 on both sides: CMessage head (vptr 0, m_targetId 4,
m_sourceId 8) + DWORD m_nDeathType at 0xC.  field_mapped resolves
m_targetId / m_nDeathType per side live.  Old member values are seeded
as overwrite witnesses so the miss set proves nothing is stored.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
RARRAY_THIS_REL = 0x3800    # receiver both sides: game block + this
THIS_SIZE = 0x10

CASE = {
    'name': 'CMessageSpriteDeath::UnmarshalMessage',
    'short': 'CMessageSpriteDeath::Unmarshal',
    'exe': 0x50B2F0,
    'ours': 'CMessageSpriteDeath::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteDeath',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_nDeathType'),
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
    m.set_this(off(ctx, side, 'm_nDeathType'),
               struct.pack('<I', inp['oldDeathType'] & 0xFFFFFFFF))
    # wire: [0..2] SPEC header, [3] rpID, [7] roID, [0xB] deathType
    m.uc.mem_write(pdata, struct.pack('<3BIII', 0x5A, 0x5A, 0x5A,
                                      inp['rpId'] & 0xFFFFFFFF,
                                      inp['roId'] & 0xFFFFFFFF,
                                      inp['deathType'] & 0xFFFFFFFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game + RARRAY_THIS_REL))
    m.uc.mem_write(game + RARRAY_THIS_REL, struct.pack('<I', 0))    # count 0
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    fs = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
          'addr': addrs['find_' + side], 'conv': 'thiscall',
          'nargs': 3, 'pop': 12,
          'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                      if inp['found'] else {'ret': 0})}
    if inp.get('retry'):
        fs['rets'] = list(inp['retry'])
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
    # hit: m_targetId := local, m_nDeathType decoded from 0xB
    'set1-hit': dict(dwSize=0xF, found=True, localId=0x2FA,
                     oldTargetId=0xDEADBEEF, oldDeathType=0x1111111,
                     rpId=0x5566, roId=0x3C3C, deathType=0x2D2D),
    # miss: return FALSE, m_targetId and death type stay stale -- the
    # overwrite witnesses (0xDEADBEEF / 0x1111111) must survive untouched
    'set2-miss': dict(dwSize=0xF, found=False, localId=0x2FA,
                      oldTargetId=0xDEADBEEF, oldDeathType=0x1111111,
                      rpId=0x5566, roId=-700, deathType=0x2D2D),
    # hit with zero ids on the wire and an extreme death type
    'set3-zero-ids': dict(dwSize=0xF, found=True, localId=0,
                          oldTargetId=-1, oldDeathType=0,
                          rpId=0, roId=0, deathType=0x7F7F7F7F),
    # hit with negative local id handed back by Find
    'set4-neg-local': dict(dwSize=0xF, found=True, localId=-912,
                           oldTargetId=7, oldDeathType=9,
                           rpId=-2, roId=0x7F00FF00, deathType=0x80000000),
}
