"""0x4FAC10 CMessageColorUpdate::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    rangeSize = *(ULONG*)(pData + 0xB);
    m_appliedColorRanges.Unmarshal(pData + 0xF, rangeSize);   (0x442EA0,
        stubbed -- list-rebuild boundary, own case c442ea0)
    effectSize = *(ULONG*)(pData + 0xF + rangeSize);
    m_appliedColorEffects.Unmarshal(pData + 0x13 + rangeSize, effectSize);
        (0x4430A0, stubbed -- own case c4430a0)
    if (Find(playerId, objectId, &local) != 1)         (0x59B300)
        return FALSE;                                  (members stay poisoned)
    m_targetId = local;                                (this +4)
    UTIL_ASSERT(rangeSize + effectSize + 0x13 == dwSize);   (never fires)
    return TRUE;                                       (mov eax,1)

The whole callee family (both Unmarshals, Find, UtilAssert) is stubbed, so
the wire layout is pinned by the compared call cursors (the two Unmarshal
(arg0 = wire pointer, arg1 = size) pairs) and the Find out-param write
feeds the m_targetId copy that the state compare sees.  m_targetId is
seeded 0xDEADBEEF so the hit sets prove the copy overwrites it and the
miss sets prove it stays poisoned.  Wire blobs are poison-free filler
bytes: the stubbed Unmarshals never read them.

Sets stay inside the wire-valid domain (dwSize = 0x13 + rangeSize +
effectSize, so the closing assert never fires); UtilAssert stays a
noreturn tripwire on both sides.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE only on the Find miss.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c4fb060 doctrine).  ours side:
# resolved live from the build's PDB in build() -- never pinned numbers.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageColorUpdate::UnmarshalMessage',
    'short': 'ColorUpdate::Unmarshal',
    'exe': 0x4FAC10,
    'ours': 'CMessageColorUpdate::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageColorUpdate',
    'this_size': 0x100,          # vptr + 2 ids + lists; poison tail covers
                                 # any exe/ours size drift
    'members': ('m_targetId',),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'ranges_orig': 0x442EA0,
              'ranges_ours': ('map', '?Unmarshal@CColorRanges@@QAEXPAEI@Z'),
              'effects_orig': 0x4430A0,
              'effects_ours': ('map', '?Unmarshal@CColorEffects@@QAEXPAEI@Z'),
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
    rs, es = inp['rangeSize'], inp['effectSize']
    wire_len = 0x13 + rs + es
    this = blk_alloc(0x100)
    pdata = blk_alloc(wire_len)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('pData', pdata, wire_len, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3,
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7,
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', rs))
    m.uc.mem_write(pdata + 0xF, bytes((0x11 + i) & 0xFF for i in range(rs)))
    m.uc.mem_write(pdata + 0xF + rs, struct.pack('<I', es))
    m.uc.mem_write(pdata + 0x13 + rs,
                   bytes((0x51 + i) & 0xFF for i in range(es)))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # list-rebuild boundaries: the stubbed bodies own every store into the
    # two embedded lists, so only the (wire ptr, size) cursors compare.
    m.add_stub({'name': 'CColorRanges::Unmarshal', 'kind': 'code',
                'addr': addrs['ranges_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CColorEffects::Unmarshal', 'kind': 'code',
                'addr': addrs['effects_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # Find hit: full decode, both blobs non-empty
    'set1-hit-full': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                          findRet=1, rangeSize=8, effectSize=12),
    # Find miss: FALSE, m_targetId keeps its 0xDEADBEEF poison
    'set2-first-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x777, findRet=0, rangeSize=8,
                            effectSize=12),
    # empty blobs: both sizes 0, cnt closes at exactly 0x13
    'set3-zero-sizes': dict(playerId=0x1234, objectId=-1, localId=-1,
                            findRet=1, rangeSize=0, effectSize=0),
    # full-width extreme ids, larger blobs
    'set4-extremes': dict(playerId=0x7FFFFFFF, objectId=0x80000001,
                          localId=-2, findRet=1, rangeSize=0x18,
                          effectSize=0x28),
    # zero/negative ids, effect blob empty
    'set5-empty-effects': dict(playerId=0, objectId=-1, localId=0,
                               findRet=1, rangeSize=4, effectSize=0),
}
