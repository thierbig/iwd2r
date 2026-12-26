"""0x50AE20 CMessageSpawnPtActivate::UnmarshalMessage(BYTE*, DWORD).

Shape clone of c508f30 (MoveGlobal::Unmarshal) minus the CString/point
wire, grown by the trailing m_bActivate BYTE.  Exe (0x50AE20 disasm,
/tmp/task189/50ae20-dis.txt):

    UTIL_ASSERT(pData && dwSize == 0xC)              (0x50AE27-0x50AE3B:
                                                      cmp vs [0x85e670]+9;
                                                      never fires here)
    playerId  = *(int*)(pData + 3);                  (0x50AE5F, header 3)
    objectId  = *(int*)(pData + 7);                  (0x50AE69)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) == 1) {
        m_targetId  = local;                         (0x50AE9A [ebx+4])
        m_bActivate = *(BYTE*)(pData + 0xB);         (0x50AE9D/0x50AEA2)
        return 1;                                    (0x50AEA5)
    }
    return 0;                                        (0x50AEAE xor eax,eax,
                                                      NO member writes)

FIX PROVEN HERE (ours 0d2617071): ours used to take the miss arm with
m_targetId := INVALID_INDEX AND an unconditional m_bActivate wire store,
returning TRUE -- the sibling MoveGlobal::Unmarshal (row 15, exe-verified
EQUAL in c508f30) returns FALSE on miss, so this was ours' outlier, not
an annotated deviation (no NOTE covers it; the only NOTEs are the
trailing-guard ones, which stay -- the exe has no trailing assert
either).  this is poisoned 0x99 over [4,0x10) and NOTHING is seeded, so
the miss arm must prove itself by leaving the poison untouched on both
sides; the hit arm adds m_targetId := Find's out-param and the act BYTE.

The Find out-param write is explicit rets_writes lockstep (stack slot 2
= the LONG&localObjectID ref), so `local` is never uninitialized stack
garbage.  set4 drives Find ret 2: exe `cmp eax,1/jne` and ours
`!= TRUE` both treat it as a miss -- an `!= FALSE` body would take it
as a hit and DIFF on the poison.

Sets flip: Find result (1 / 0 / 2), the out-param local id, and the
act BYTE (1 / 0 / 0xFF).

Expected verdicts: all sets EQUAL.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c508f30).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSpawnPtActivate::UnmarshalMessage',
    'short': 'SpawnPtActivate::Unmarshal',
    'exe': 0x50AE20,
    'ours': 'CMessageSpawnPtActivate::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpawnPtActivate',
    'this_size': 0x10,                      # CMessage 0xC + BOOLEAN 1
    'members': ('m_targetId', 'm_bActivate'),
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
    pdata = blk_alloc(0x40)                 # header +0..2, wire +3..0xB
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    rarray = game + 0x3800                  # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0xC))
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_bActivate'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * 0xC)          # poison, NO seeds
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')       # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, bytes([inp['act']]))  # trailing act BYTE
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': [inp['hit']],
                # lockstep: the LONG& out-param store, hit or miss (the
                # miss arms ignore it on both sides)
                'rets_writes': [[(2, [inp['localId']])] for _ in [0]]})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # Find hits: m_targetId := 0x2222, m_bActivate := wire 1, TRUE
    'set1-hit-true': dict(playerId=0xAAAA, objectId=0x3333,
                          localId=0x2222, act=1, hit=1),
    # Find misses: FALSE, poison 0x99 untouched on BOTH sides (the fix's
    # core proof -- pre-fix ours wrote INVALID_INDEX + act here)
    'set2-find-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                           localId=0x2222, act=1, hit=0),
    # Find hits, act BYTE 0, negative ids, local := -1 sentinel
    'set3-hit-act-zero': dict(playerId=-2, objectId=-3,
                              localId=-1, act=0, hit=1),
    # Find rets 2: `== 1` / `!= TRUE` both miss -- an `!= FALSE` body
    # would take it as a hit and DIFF against the poison
    'set4-find-two-miss': dict(playerId=0x1234, objectId=0x4321,
                               localId=0x2222, act=1, hit=2),
    # Find hits, act BYTE 0xFF, INT_MAX local
    'set5-hit-act-ff': dict(playerId=0x5678, objectId=0x8765,
                            localId=0x7FFFFFFF, act=0xFF, hit=1),
}
