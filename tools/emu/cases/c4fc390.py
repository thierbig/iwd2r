"""0x4FC390 CMessageDisplayText::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                        (never fires here)
    playerId = *(int*)(pData + 3);  objectId = *(int*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) != 1)
        return FALSE;                                  (members stay poisoned)
    m_targetId = localId;                              (this +4)
    nName  = *(short*)(pData + 0xB);                   (signed SHORT)
    if (nName > dwSize - cnt)                          (P4-10 wire bound,
        nName = dwSize > cnt ? dwSize - cnt : 0;        vanilla has NO bound)
    m_name.operator=(CString(pData + cnt, nName));     (this +0xC)
    cnt += nName;
    nText  = *(short*)(pData + cnt);                   (signed SHORT)
    (same P4-10 bound as nName)
    m_text.operator=(CString(pData + cnt, nText));     (this +0x10)
    cnt += nText;
    m_nameColor = *(int*)(pData + cnt);                (this +0x14)
    m_textColor = *(int*)(pData + cnt + 4);            (this +0x18)
    m_marker    = *(int*)(pData + cnt + 8);            (this +0x1C)
    m_moveToTop = *(BYTE*)(pData + cnt + 12);          (this +0x20)
    UTIL_ASSERT(cnt == dwSize + 13);                   (never fires here)
    return TRUE;                                       (always)

Sets stay inside the agreed wire-valid domain (nameLen/textLen within
dwSize - cnt, lengths 0..8): past that the vanilla reads past the wire
block while ours clamps -- the recorded P4-10 waiver in
docs/evidence/04fc390.md, the same domain boundary c511f40 observes.

The Assign/ctor family is stubbed so the wire layout is pinned by the
compared CALL args: the CString ctor (pData+cnt, len) pairs carry the
length handling, CString::operator= carries the destination this+offset,
and the four direct color/marker/moveToTop stores land in the state
comparison.  m_name/m_text keep their poisoned bytes on both sides.

Find's out-param is a plain stack local on both sides; the hit path reads
the stub-written localId back, the miss path returns FALSE untouched.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): FALSE only on the Find miss.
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
    'name': 'CMessageDisplayText::UnmarshalMessage',
    'short': 'DisplayText::Unmarshal',
    'exe': 0x4FC390,
    'ours': 'CMessageDisplayText::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayText',
    'this_size': 0x24,
    'members': ('m_targetId', 'm_sourceId', 'm_name', 'm_text',
                'm_nameColor', 'm_textColor', 'm_marker', 'm_moveToTop'),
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
    nl, tl = len(inp['name']), len(inp['text'])
    wire_len = 0xB + 2 + nl + 2 + tl + 4 + 4 + 4 + 1
    this = blk_alloc(0x24)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.uc.mem_write(this + off['m_name'], b'\x99' * 4)     # assign is stubbed
    m.uc.mem_write(this + off['m_text'], b'\x99' * 4)     # assign is stubbed
    m.set_this(off['m_nameColor'], struct.pack('<I', 0x11111111))
    m.set_this(off['m_textColor'], struct.pack('<I', 0x22222222))
    m.set_this(off['m_marker'], struct.pack('<i', 0x33333333))
    m.set_this(off['m_moveToTop'], struct.pack('<B', 0x55))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', nl))
    m.uc.mem_write(pdata + 0xD, inp['name'])
    m.uc.mem_write(pdata + 0xD + nl, struct.pack('<h', tl))
    m.uc.mem_write(pdata + 0xF + nl, inp['text'])
    m.uc.mem_write(pdata + 0xF + nl + tl,
                   struct.pack('<IIiB', inp['nameColor'] & 0xFFFFFFFF,
                               inp['textColor'] & 0xFFFFFFFF,
                               inp['marker'], inp['moveToTop']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # temp count may differ per side
    return m


SETS = {
    # Find hit: m_targetId = localId; plain string lengths
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, name=b'GOLD', text=b'HELLO THERE',
                     nameColor=0x11, textColor=0x22, marker=-5, moveToTop=1),
    # Find miss: FALSE, every member keeps its poison
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000, localId=0x777,
                      findRet=0, name=b'GOLD', text=b'HELLO THERE',
                      nameColor=0x11, textColor=0x22, marker=-5, moveToTop=1),
    # empty strings: both SHORTs zero, assigns still happen
    'set3-empty-strings': dict(playerId=0, objectId=-1, localId=-1,
                               findRet=1, name=b'', text=b'',
                               nameColor=0, textColor=0, marker=0,
                               moveToTop=0),
    # odd lengths exercise the copy tails; negative marker, full BYTE
    'set4-odd-lengths': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                             findRet=1, name=b'ODD', text=b'FIVE5',
                             nameColor=0x80000000, textColor=0xFF,
                             marker=-0x80000000, moveToTop=0xFF),
    # boundary length 8 names/text with full-width colors
    'set5-boundary-fullwidth': dict(playerId=-5, objectId=0, localId=0,
                                    findRet=1, name=b'12345678',
                                    text=b'87654321',
                                    nameColor=0x7FFFFFFF, textColor=-1,
                                    marker=0x7FFFFFFF, moveToTop=7),
}
