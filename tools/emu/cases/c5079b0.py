"""0x5079B0 CMessageSetLastObject::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                  (members stay poisoned)
    m_targetId = local;                                (this +4)
    nameLen = *(short*)(pData + 0xB);                  (signed SHORT)
    m_lAttacker.m_sName.operator=                      (this +0xC)
        (CString(pData + 0xD, nameLen));
    m_lAttacker.{m_nEnemyAlly..m_nClass}               (this +0x10..0x14,
        = pData[0xD+len .. 0x11+len];                   five selector BYTEs)
    m_lAttacker.{m_nSpecific..m_nAvClass}              (this +0x1F..0x22,
        = pData[0x12+len .. 0x15+len];                  four selector BYTEs)
    m_lAttacker.m_nClassMask                           (this +0x24)
        = *(int*)(pData + 0x16 + len);
    m_type = *(word*)(pData + 0x1A + len);             (this +0x48)
    instPid = *(int*)(pData + 0x1C + len);
    instOid = *(int*)(pData + 0x20 + len);
    if (Find(instPid, instOid, &local) == 1
        || (instPid == 0 && instOid == -1))            (then local := -1)
        m_lAttacker.m_nInstance = local;               (this +0x16)
    else
        m_lAttacker.m_nInstance = -1;                  (asymmetric store)
        return FALSE;
    m_lAttacker.SetSpecialCase(pData + 0x24 + len);    (five BYTEs, stubbed)
    UTIL_ASSERT(len + 0x29 == dwSize);                 (never fires: dwSize
                                                        is set to len + 0x29)
    return TRUE;                                       (mov eax,1)

Same shape as c5073c0 (SetLastAttacker) plus the WORD m_type read between
the class mask and the instance pair -- a different order from this row's
MarshalMessage (0x507640, see 507640.md); this function reads as the exe
reads.  The late-refusal arm stores INVALID_INDEX into m_nInstance before
returning FALSE, unlike SetLastAttacker which returns without the store.

The same Find stub serves both calls via `rets`; the constant out-param
write is harmless on every miss arm (discarded or overwritten by -1).
The CString family and SetSpecialCase are stubbed -- ECX/arg comparisons
pin the wire cursor; m_lAttacker/m_type keep their poisoned bytes where
the stubs stand in.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE on the first-Find miss and on the late refusal.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cRemoteObjectArray 0x36D4) were
# right for the 2026-12-03 build but rotted when main landed the CChitin
# pack(2) (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real
# offsets moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cRemoteObjectArray to 0x370C) and the stale seeds zeroed ours' game
# pointer, so the Find arg came out the bare immediate.  layout.our_offsets
# with the max-index-wins PDB pick (c552f532a) returns exactly the linked
# codegen's immediates and self-heals future layout work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageSetLastObject::UnmarshalMessage',
    'short': 'SetLastObject::Unmarshal',
    'exe': 0x5079B0,
    'ours': 'CMessageSetLastObject::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetLastObject',
    'this_size': 0x4C,                      # vptr + m_targetId + CAIObjectType
                                            # + WORD m_type
    'members': ('m_targetId', 'm_lAttacker', 'm_type'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'spcase_orig': 0x40D430,
              'spcase_ours': ('map',
                              '?SetSpecialCase@CAIObjectType@@QAEXPBE@Z'),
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
    nl = len(inp['name'])
    wire_len = 0x29 + nl                   # closing assert: len + 0x29 == dwSize
    this = blk_alloc(0x4C)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x4C,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(this + off['m_lAttacker'], b'\x99' * 0x3C)  # stubbed ops
    m.set_this(off['m_type'], struct.pack('<H', 0xBEEF))       # read, not stubbed
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', nl))
    m.uc.mem_write(pdata + 0xD, inp['name'])
    sel = struct.pack('<9B', inp['enemyAlly'], inp['general'], inp['race'],
                      inp['subRace'], inp['cls'], inp['specific'],
                      inp['gender'], inp['alignment'], inp['avClass'])
    m.uc.mem_write(pdata + 0xD + nl, sel)                 # +0x10..0x14, 0x1F..0x22
    m.uc.mem_write(pdata + 0x16 + nl,
                   struct.pack('<I', inp['classMask'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0x1A + nl, struct.pack('<H', inp['mtype']))
    m.uc.mem_write(pdata + 0x1C + nl, struct.pack('<i', inp['instPid']))
    m.uc.mem_write(pdata + 0x20 + nl, struct.pack('<i', inp['instOid']))
    m.uc.mem_write(pdata + 0x24 + nl, inp['special'])
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])], 'ret': 0},
                'rets': [inp['find1'], inp['find2']]})
    # ret 'ecx': a real CString ctor returns `this` (the temp's stack
    # address); both call sites push that retval as the operator= SOURCE arg.
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::SetSpecialCase', 'kind': 'code',
                'addr': addrs['spcase_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # temp dtor count may differ per side
    return m


SETS = {
    # both Finds hit: full decode, plain 4-byte name
    'set1-hit-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                         find1=1, find2=1, name=b'GOLD',
                         enemyAlly=1, general=2, race=3, subRace=4, cls=5,
                         specific=6, gender=7, alignment=8, avClass=9,
                         classMask=0x2A, mtype=0x0102,
                         instPid=0xBEEF, instOid=0x4444,
                         special=b'\x11\x22\x33\x44\x55'),
    # first Find misses: FALSE, every member keeps its poison
    'set2-first-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x777, find1=0, find2=1, name=b'GOLD',
                            enemyAlly=1, general=2, race=3, subRace=4, cls=5,
                            specific=6, gender=7, alignment=8, avClass=9,
                            classMask=0x2A, mtype=0x0102,
                            instPid=0xBEEF, instOid=0x4444,
                            special=b'\x11\x22\x33\x44\x55'),
    # second Find misses with the (0, -1) sentinel pair: instance := -1,
    # SetSpecialCase still runs, TRUE
    'set3-instance-fallback': dict(playerId=0xAAAA, objectId=0x3333,
                                   localId=0x777, find1=1, find2=0,
                                   name=b'GOLD', enemyAlly=0xFF, general=0,
                                   race=0x80, subRace=7, cls=0xFE,
                                   specific=1, gender=2, alignment=3,
                                   avClass=4, classMask=0xFFFFFFFF,
                                   mtype=0xFFFF, instPid=0, instOid=-1,
                                   special=b'\x00\xFF\x7F\x80\x01'),
    # second Find misses with a real pair: m_nInstance := -1 THEN FALSE
    # (name/selectors/m_type already stored)
    'set4-late-refusal': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                              find1=1, find2=0, name=b'ODD',
                              enemyAlly=2, general=0, race=1, subRace=0,
                              cls=9, specific=8, gender=7, alignment=6,
                              avClass=5, classMask=0x80000000, mtype=0,
                              instPid=7, instOid=-2,
                              special=b'\xAA\xBB\xCC\xDD\xEE'),
    # empty name (length SHORT 0) with both Finds hitting and full-width
    # selectors: boundary copy length, max cursor
    'set5-empty-name-fullwidth': dict(playerId=-5, objectId=0, localId=0,
                                      find1=1, find2=1, name=b'',
                                      enemyAlly=0xFF, general=0xFF,
                                      race=0xFF, subRace=0xFF, cls=0xFF,
                                      specific=0xFF, gender=0xFF,
                                      alignment=0xFF, avClass=0xFF,
                                      classMask=0xFFFFFFFF, mtype=0x7FFF,
                                      instPid=-1, instOid=0x7FFFFFFF,
                                      special=b'\x80' * 5),
}
