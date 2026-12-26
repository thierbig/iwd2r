"""0x508800 CMessageSetSequence::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                      (0x4c76, never fires)
    playerId  = *(int*)(pData + 3);                  (SPEC_MSG_HEADER_LENGTH 3:
    objectId  = *(int*)(pData + 7);                   CNetwork.cpp:77 both sides)
    m_sequence = *(BYTE*)(pData + 0xB);              (this +0xC, BYTE, stored
                                                      BEFORE the Find call --
                                                      exe 0x50883c precedes
                                                      0x508858; a failed lookup
                                                      still leaves the byte)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                (0x59B300; m_targetId stays
                                                      poisoned, m_sequence kept)
    m_targetId = local;                              (this +4)
    UTIL_ASSERT(cnt == dwSize);                      (0x4c90: 0xC == dwSize,
                                                      never fires)
    return TRUE;

The c507E20 (NumTimesTalkedTo::Unmarshal) shape verbatim -- except the
third wire item is a BYTE (m_sequence) and the exe stores it AHEAD of the
Find call, the mirror image of 0x507E20 where the LONG lands after Find.
Ours originally read m_sequence after Find, so the miss arm left the byte
poisoned; src fixed to the exe order (cnt arithmetic unchanged, still 0xC
for the hit-path assert).  Find stub scripted with 'rets' ([1] hit /
[0] miss) and a 'default.writes' out-param store through stack slot 2
(&local); on the miss arm the stored value is read by neither side (both
return FALSE before touching m_targetId), so the constant write is
harmless.  The Find receiver is seeded at the same absolute address on
both sides -- rarray = game+0x3800, game_side = rarray minus the per-side
m_cRemoteObjectArray offset resolved live from the build's PDB -- so the
unmasked Find `this` compares EQUAL (exe +0x375A / ours +0x370C per the
PDB; c5073c0 precedent).

this is poisoned 0x99 over [4,0x10) (both member slots) after seeding, so
the miss arm proves itself: exactly one compared write (the m_sequence
byte, pre-Find on both sides), FALSE return.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c506F00).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetSequence::UnmarshalMessage',
    'short': 'SetSequence::Unmarshal',
    'exe': 0x508800,
    'ours': 'CMessageSetSequence::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetSequence',
    'this_size': 0x10,                      # CMessage 0xC + BYTE, padded
    'members': ('m_targetId', 'm_sequence'),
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
    m.set_arg('dwSize', 0, struct.pack('<I', 0xC))   # 3 + 4 + 4 + 1
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_sequence'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * 0xC)          # poison both members
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')       # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, bytes([inp['seq']]))  # BYTE wire item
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
    # Find hits: m_sequence := wire byte (pre-Find), m_targetId := local, TRUE
    'set1-hit-true': dict(playerId=0xAAAA, objectId=0x3333,
                          seq=0x5A, localId=0x2222, hit=1),
    # Find misses: FALSE, m_targetId keeps 0x99; m_sequence carries the
    # wire byte on BOTH sides (the pre-Find store is the discriminator)
    'set2-find-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                           seq=0x5A, localId=0x2222, hit=0),
    # Find hits, wire seq 0xFF: the byte store flips vs set1
    'set3-hit-seq-ff': dict(playerId=0xBBBB, objectId=0x4444,
                            seq=0xFF, localId=0x2222, hit=1),
    # Find hits, local := -1: the m_targetId store carries the sentinel
    'set4-hit-negative-local': dict(playerId=-2, objectId=-3,
                                    seq=0x5A, localId=-1, hit=1),
    # extreme wire values: max pid/oid, seq 0, local 0
    'set5-extreme-values': dict(playerId=0x7FFFFFFF, objectId=0x7FFFFFFF,
                                seq=0, localId=0, hit=1),
}
