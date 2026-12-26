"""0x507E20 CMessageSetNumTimesTalkedTo::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                      (0x4a40, never fires)
    playerId  = *(int*)(pData + 3);                  (SPEC_MSG_HEADER_LENGTH 3:
    objectId  = *(int*)(pData + 7);                   CNetwork.cpp:77 both sides)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                (0x59B300; members stay
                                                      poisoned, NO writes)
    m_targetId = local;                              (this +4)
    m_nNumTimesTalkedTo = *(int*)(pData + 0xB);      (this +0xC, LONG)
    UTIL_ASSERT(cnt == dwSize);                      (0x4a5a: 0xF == dwSize,
                                                      never fires)
    return TRUE;

The c506F00 (SetInCutScene::Unmarshal) shape verbatim -- the minimal member
of the Unmarshal family -- with the third wire dword stored into
m_nNumTimesTalkedTo (LONG at this+0xC in both headers) instead of m_status.
Find stub scripted with 'rets' ([1] hit / [0] miss) and a 'default.writes'
out-param store through stack slot 2 (&local); on the miss arm the stored
value is read by neither side (both return FALSE before touching members),
so the constant write is harmless.  The Find receiver is seeded at the same
absolute address on both sides -- rarray = game+0x3800, game_side = rarray
minus the per-side m_cRemoteObjectArray offset resolved live from the
build's PDB -- so the unmasked Find `this` compares EQUAL (exe +0x375A /
ours +0x370C per the PDB; c5073c0 precedent).

this is poisoned 0x99 over [4,0x10) (both member slots) after seeding, so
the miss arm proves itself: zero compared writes, FALSE return.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c506F00).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetNumTimesTalkedTo::UnmarshalMessage',
    'short': 'NumTimesTalkedTo::Unmarshal',
    'exe': 0x507E20,
    'ours': 'CMessageSetNumTimesTalkedTo::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetNumTimesTalkedTo',
    'this_size': 0x10,                      # CMessage 0xC + LONG m_nNumTimes...
    'members': ('m_targetId', 'm_nNumTimesTalkedTo'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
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
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x40)                 # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    rarray = game + 0x3800                  # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0xF))   # 3 + 4 + 4 + 4
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_nNumTimesTalkedTo'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * 0xC)          # poison both members
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')       # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['times']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])], 'ret': 0},
                'rets': [inp['hit']]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # Find hits: m_targetId := local, m_nNumTimesTalkedTo := wire, TRUE
    'set1-hit-true': dict(playerId=0xAAAA, objectId=0x3333,
                          times=5, localId=0x2222, hit=1),
    # Find misses: FALSE, both members keep their 0x99 poison (kept 0/0)
    'set2-find-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                           times=5, localId=0x2222, hit=0),
    # Find hits, wire times negative: the store flips vs set1
    'set3-hit-negative-times': dict(playerId=0xBBBB, objectId=0x4444,
                                    times=-7, localId=0x2222, hit=1),
    # Find hits, local := -1: the m_targetId store carries the sentinel
    'set4-hit-negative-local': dict(playerId=-2, objectId=-3,
                                    times=5, localId=-1, hit=1),
    # extreme wire values: max pid/oid, INT_MIN times (0x80000000), local 0
    'set5-extreme-values': dict(playerId=0x7FFFFFFF, objectId=0x7FFFFFFF,
                                times=-0x80000000, localId=0, hit=1),
}
