"""0x508F30 CMessageMoveGlobal::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                      (0x4dfd, never fires)
    playerId  = *(int*)(pData + 3);                  (SPEC_MSG_HEADER_LENGTH 3)
    objectId  = *(int*)(pData + 7);
    nAreaLength = *(BYTE*)(pData + 0xB);
    m_sArea   = CString((char*)pData + 0xC, nAreaLength);  (this +0xC,
                                                      CString OBJECT --
                                                      both sides' string
                                                      machinery stubbed
                                                      no-op so the seeded
                                                      poison stays what is
                                                      compared)
    m_ptStart = {*(int*)(pData + 0xC + n),                 stored BEFORE the
                 *(int*)(pData + 0x10 + n)};         Find call -- exe
                                                     0x508FCE-0x508FD8
                                                     precede 0x508FFB; a
                                                     failed lookup still
                                                     moves the point
    if (game->remoteObjectArray.Find(playerId, objectId, &local) != 1)
        return FALSE;                                (0x59B300; m_targetId
                                                      keeps its poison)
    m_targetId = local;                              (this +4, 0x509013)
    UTIL_ASSERT(0x14 + nAreaLength == dwSize);       (0x4E20 line 20000,
                                                      never fires: dwSize
                                                      planted = 0x14 + n)
    return TRUE;

The c508800 (SetSequence::Unmarshal) shape grown by a CString wire item:
the third item's length rides the wire as a BYTE and the tail CPOINT is
read at +0xC+n / +0x10+n.  CString ops (exe ctor 0x7FA7F5 / operator=
0x7FCD07 / dtor 0x7FCC1A; ours' map PBDH ctor / ABV operator= / XZ dtor)
are stubbed no-op on BOTH sides -- the exe's versions allocate from its
static-CRT heap (uninitialized in emu) and ours' from the compat heap, so
letting either run would plant per-side allocation pointers into
this+0xC; with the stubs both sides leave the seeded poison and the
compared members stay the three the message semantics own (m_targetId,
m_sArea sentinel, m_ptStart).  All inline_ok so one-sided firing is
tolerated.

this is poisoned 0x99 over [4,0x18) after seeding, so the miss arm proves
itself: two compared writes (the m_ptStart pair, pre-Find on both sides),
FALSE return; the hit arm adds m_targetId := local and TRUE.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (same seeds as c508800).  ours
# side: resolved live from the build's PDB in build() (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageMoveGlobal::UnmarshalMessage',
    'short': 'MoveGlobal::Unmarshal',
    'exe': 0x508F30,
    'ours': 'CMessageMoveGlobal::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageMoveGlobal',
    'this_size': 0x18,                      # CMessage 0xC + CString + CPoint
    'members': ('m_targetId', 'm_sArea', 'm_ptStart'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'ctordef_orig': 0x7FA7F5,
              'ctordef_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'opassign_orig': 0x7FCD07,
              'opassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'dtor_orig': 0x7FCC1A,
              'dtor_ours': ('map', '??1CString@@QAE@XZ')},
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
    this = blk_alloc(0x18)
    pdata = blk_alloc(0x120)                # header +0..0xB, wire +0xC..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    rarray = game + 0x3800                  # fixed both sides
    game_side = rarray - game_rarray
    area = inp['area']
    n = len(area)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pData', pdata, 0x120, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', 0x14 + n))
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_sArea'] == 0xC
        assert off['m_ptStart'] == 0x10
    m.uc.mem_write(this + 4, b'\x99' * 0x14)         # poison all members
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')       # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, bytes([n]))          # BYTE wire length
    m.uc.mem_write(pdata + 0xC, area.encode('latin-1'))
    m.uc.mem_write(pdata + 0xC + n, struct.pack('<i', inp['pt'][0]))
    m.uc.mem_write(pdata + 0x10 + n, struct.pack('<i', inp['pt'][1]))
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
    # CString machinery no-op both sides (see docstring): exe ctor takes
    # (this, char*, int), operator= (this, const CString&), dtor (this).
    m.add_stub({'name': 'CString::CString(LPCTSTR,int)', 'kind': 'code',
                'addr': addrs['ctordef_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['opassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True})
    return m


SETS = {
    # Find hits: m_ptStart := wire pair (pre-Find), m_targetId := local, TRUE
    'set1-hit-true': dict(playerId=0xAAAA, objectId=0x3333,
                          area='AR0001', pt=(100, -200),
                          localId=0x2222, hit=1),
    # Find misses: FALSE, m_targetId keeps 0x99; m_ptStart carries the wire
    # pair on BOTH sides (the pre-Find stores are the discriminator)
    'set2-find-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                           area='AR0001', pt=(100, -200),
                           localId=0x2222, hit=0),
    # Find hits, zero-length area: the +0xC/+0x10 tail reads collapse onto
    # the char origin, dwSize := 0x14 exactly
    'set3-hit-zero-len': dict(playerId=0xBBBB, objectId=0x4444,
                              area='', pt=(0x5555, 0x6666),
                              localId=0x2222, hit=1),
    # Find hits, extreme tail: negative / INT_MIN point, single-char area
    'set4-hit-extreme-pt': dict(playerId=-2, objectId=-3,
                                area='X', pt=(-1, -0x80000000),
                                localId=0x2222, hit=1),
    # Find hits, max BYTE length 255 'A's, local := -1 sentinel
    'set5-hit-max-area': dict(playerId=0x7FFFFFFF, objectId=0x7FFFFFFF,
                              area='A' * 255, pt=(0x7FFFFFFF, 1),
                              localId=-1, hit=1),
}
