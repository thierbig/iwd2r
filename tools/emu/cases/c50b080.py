"""0x50B080 CMessageSpawnPtSpawn::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData && dwSize == SPEC_MSG_HEADER_LENGTH+0x10);  (never fires)
    rpID = *(PLAYER_ID*)(pData+3); roID = *(LONG*)(pData+7);
    // 0x50B0ED cmp eax,1, 0x50B0F0 jne 0x50B117 (xor eax,eax, ret 8):
    if (Find(rpID, roID, &local) != TRUE)
        return FALSE;                       // nothing stored -- NOT the
                                            // SetVariable both-branch shape
                                            // (c50a6c0); ours fixed 2026-12-22.
    m_targetId = local;                     (this+4)
    m_ptFacingTowards.x = *(LONG*)(pData+0xB);   (this+0xC)
    m_ptFacingTowards.y = *(LONG*)(pData+0xF);   (this+0x10)
    return TRUE;

Chassis is c50a6c0 (CMessageSetVariable::UnmarshalMessage, committed
EQUAL): same Find stub, same fixed rarray receiver game+0x3800 (exe
lea [game+0x375A] embeds CGameRemoteObjectArray; ours walks its own
offsets, normalized by game_side), same wire ref arg.  SetVariable's
exe keeps going on a Find miss (stores INVALID_INDEX, single
`return 1` -- evidence 50A6C0.md); SpawnPtSpawn's exe does NOT, which
is the whole point of set3/set4 here.

this is 0x14 on both sides: CMessage head + CPoint at 0xC.
field_mapped resolves m_targetId / m_ptFacingTowards per side.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.

SPEC_MSG_HEADER_LENGTH (exe .data 0x85E670, file-initialized) is read
natively per side, no mapping needed.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded CGameRemoteObjectArray (exe constant)
RARRAY_THIS_REL = 0x3800    # receiver both sides: game block + this
THIS_SIZE = 0x14

CASE = {
    'name': 'CMessageSpawnPtSpawn::UnmarshalMessage',
    'short': 'CMessageSpawnPtSpawn::Unmarshal',
    'exe': 0x50B080,
    'ours': 'CMessageSpawnPtSpawn::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpawnPtSpawn',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_ptFacingTowards'),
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
    m.set_this(off(ctx, side, 'm_ptFacingTowards'),
               struct.pack('<II', inp['oldPtX'] & 0xFFFFFFFF,
                           inp['oldPtY'] & 0xFFFFFFFF))
    # wire: [3]=rpID [7]=roID [0xB]=pt.x [0xF]=pt.y; body bytes deterministic
    m.uc.mem_write(pdata, struct.pack('<13I',
                                      *[v & 0xFFFFFFFF for v in inp['wire']]))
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
    # hit: m_targetId := local, both points decoded from 0xB/0xF
    'set1-hit': dict(dwSize=0x13, found=True, localId=0x2FA,
                     oldTargetId=0xDEADBEEF, oldPtX=0x1111111, oldPtY=-3,
                     wire=[0, 0, 0, 0x5566, 0x3C3C, 0x5A5A5A5A, 0x2C2C2C2C,
                           -0x3D3D3D3D, 0, 0, 0, 0, 0]),
    # miss: return FALSE, m_targetId and points stay stale -- the overwrite
    # witnesses (0xDEADBEEF / marker points) must survive untouched
    'set2-miss': dict(dwSize=0x13, found=False, localId=0x2FA,
                      oldTargetId=0xDEADBEEF, oldPtX=0x1111111, oldPtY=-3,
                      wire=[0, 0, 0, 0x5566, -700, 0x5A5A5A5A, 0x2C2C2C2C,
                            -0x3D3D3D3D, 0, 0, 0, 0, 0]),
    # hit with zero / extreme ids and extreme point longs
    'set3-zero-ids': dict(dwSize=0x13, found=True, localId=0,
                          oldTargetId=-1, oldPtX=0, oldPtY=0,
                          wire=[0, 0, 0, 0, 0, -0x80000000, 0x7FFFFFFF,
                                0, 0, 0, 0, 0, 0]),
    # hit with negative local id handed back by Find
    'set4-neg-local': dict(dwSize=0x13, found=True, localId=-912,
                           oldTargetId=7, oldPtX=8, oldPtY=9,
                           wire=[0, 0, 0, -2, 0x7F00FF00, 1, -1,
                                 0x7F7F7F7F, 0, 0, 0, 0, 0]),
}
