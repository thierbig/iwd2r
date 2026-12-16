"""0x500BB0 CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage.

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (.data 3, own copy/side)
    player1   = *(PLAYER_ID*)(pData + cnt);        (wire +3)
    remoteId1 = *(LONG*)(pData + cnt + 4);         (wire +7)
    Find#1(player1, remoteId1, &local) == 1 ?  m_targetId = local   (+4)
                                             :  m_targetId = -1     (image
                                                    default 0x851878,
                                                    verified -1)
    m_projectileType = *(WORD*)(pData + 0xB);      (+0xC)
    player2   = *(PLAYER_ID*)(pData + 0xD);
    remoteId2 = *(LONG*)(pData + 0x11);
    Find#2(player2, remoteId2, &local):
      == 1                 -> m_projectileTargetId = local        (+0xE)
      != 1, remoteId2 != -1 or player2 != 0
                           -> return FALSE;                       (early ret,
                                                    nothing after Find#2
                                                    is written)
      != 1, ids == (0,-1)  -> m_projectileTargetId = -1
    m_projectileTarget = *(CPoint*)(pData + 0x15); (+0x12, 8 bytes)
    m_height    = *(LONG*)(pData + 0x1D);          (+0x1A)
    field_20    = *(int*)(pData + 0x21);           (+0x20)
    field_1E    = *(BYTE*)(pData + 0x25);          (+0x1E)
    UTIL_ASSERT(cnt == dwSize);                    (cnt = 0x26; driven
                                                    PASSING every set)
    return TRUE;

Second Find-dance unmarshal (c4fe500 family, two Find calls): the class
is pack(2) so ours' member offsets are read live from the build's PDB
(exe literals +4/+0xC/+0xE/+0x12/+0x1A/+0x1E/+0x20 are exe-side only).
Fixture: g_pBaldurChitin -> fake chitin -> fake game, exe inline chain
[0x8CF6DC]+0x1C54 vs ours' real GetObjectGame/GetRemoteObjectArray over
live PDB offsets, ours' game pointer planted (rarray - ours_rarray)
lower so both Find calls hit the SAME array at game+0x3800.  The Find
stub sequences two rets/writes (slot 2 out-param) -- one per dance; the
second dance's miss arm (ids != (0,-1)) returns FALSE with the tail
fields still holding their planted sentinels on both sides, pinning the
early-return boundary.

Returns 'u32' -- TRUE on every full path, FALSE only on the miss arm.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # exe CChitin+0x1C54 -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # exe embedded CGameRemoteObjectArray

CASE = {
    'name': 'CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage',
    'short': 'SpellHit2ndProj::Unmarshal',
    'exe': 0x500BB0,
    'ours': 'CMessageSpellHitEffectSecondaryProjectile::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpellHitEffectSecondaryProjectile',
    'this_size': 0x24,                      # pack(2): exe sizeof 0x24
    'members': ('m_targetId', 'm_projectileType', 'm_projectileTargetId',
                'm_projectileTarget', 'm_height', 'field_1E', 'field_20'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
}


SETS = {
    # both dances hit: targetId/projTargetId = stub localIds
    'set1-hit-hit': dict(player1=0xAAAA, remote1=0x3333, local1=0x777,
                         ret1=1, projType=0x132, player2=0xBBBB, remote2=0x4444,
                         local2=0x888, ret2=1,
                         px=-100, py=200, height=0x2A, f20=-7, f1e=0xFF),
    # second dance misses with (player2 != 0, remote2 != -1): FALSE early,
    # m_projectileTargetId and everything after stay sentinel
    'set2-miss-fatal': dict(player1=0xAAAA, remote1=0x3333, local1=0x777,
                            ret1=1, projType=0x132, player2=0xBBBB,
                            remote2=0x4444, local2=0x888, ret2=0,
                            px=0x11111111, py=0x22222222, height=0x33333333,
                            f20=0x44444444, f1e=0x99),
    # second dance misses but ids are exactly (0, -1): projTargetId = -1, TRUE
    'set3-miss-zeroids': dict(player1=0xAAAA, remote1=0x3333, local1=0x777,
                              ret1=1, projType=0x456, player2=0, remote2=-1,
                              local2=0x888, ret2=0,
                              px=0x7FFFFFFF, py=-0x80000000, height=-1,
                              f20=-0x80000000, f1e=0),
    # first dance misses: m_targetId = -1; second hits
    'set4-miss1-hit2': dict(player1=0x7FFFFFFF, remote1=-0x80000000,
                            local1=0x777, ret1=0, projType=0xFFFF,
                            player2=-5, remote2=0x7F001, local2=-2, ret2=1,
                            px=-2000000000, py=2000000000, height=0x12345678,
                            f20=0x55555555, f1e=0x7F),
    # both miss with zero ids: both ids -1, TRUE; flat-edge wire
    'set5-miss-miss': dict(player1=0, remote1=0, local1=0x777, ret1=0,
                           projType=0, player2=0, remote2=-1, local2=0,
                           ret2=0, px=0, py=0, height=0, f20=0, f1e=0x80),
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
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    pdata = blk_alloc(0x40)               # header +3.., wire 0x26 bytes
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0x26))       # 3+35, assert passes
    off = ctx['off'][side]
    for member, seed in (('m_targetId', 0xDEADBEEF),
                         ('m_projectileType', 0xBEEF),
                         ('m_projectileTargetId', 0xFEEDFACE),
                         ('m_projectileTarget', 0x11111111),
                         ('m_height', 0x22222222),
                         ('field_1E', 0xAA),
                         ('field_20', 0x33333333)):
        size = {'m_projectileType': 2, 'm_projectileTarget': 8,
                'field_1E': 1}.get(member, 4)
        m.set_this(off[member], (struct.pack('<I', seed) * 3)[:size])
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['player1']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['remote1']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<H', inp['projType']))
    m.uc.mem_write(pdata + 0xD, struct.pack('<i', inp['player2']))
    m.uc.mem_write(pdata + 0x11, struct.pack('<i', inp['remote2']))
    m.uc.mem_write(pdata + 0x15, struct.pack('<2i', inp['px'], inp['py']))
    m.uc.mem_write(pdata + 0x1D, struct.pack('<i', inp['height']))
    m.uc.mem_write(pdata + 0x21, struct.pack('<i', inp['f20']))
    m.uc.mem_write(pdata + 0x25, struct.pack('<B', inp['f1e']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['ret1'], inp['ret2']],
                'rets_writes': [[(2, [inp['local1']])],
                                [(2, [inp['local2']])]]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m
