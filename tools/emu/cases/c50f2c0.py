"""0x50F2C0 CMessageStartScroll::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData);                                (never fires)
    rpID = *(int*)(pData+3); roID = *(int*)(pData+7);  (header 3 bytes skipped)
    len = pData[0xB];                                  (BYTE)
    copy len bytes -> 9-byte stack scratch             (exe inline movsd+movsb
                                                        loops; ours memcpy via
                                                        CRT IAT -- iat stub
                                                        action 'copy')
    CString sTempString(scratch, len);                 (exe CString_
                                                        ConstructWithLength
                                                        0x7FA7F5; ours
                                                        ??0CString@@QAE@PBDH@Z)
    m_sAreaString.operator=(temp);                     (this+0xC; exe 0x7FCD07,
                                                        ours ??4CString;
                                                        compared live both
                                                        sides -- receiver ECX
                                                        is this+0xC on both)
    m_src.x/.y, m_dest.x/.y, m_speed <- pData+0x10..   (direct stores,
                                                        this+0x10/14/18/1c/20)
    rc = Find(rpID, roID, &localObjectID);             (game+0x375A receiver)
    if (rc != 1) { ~temp; return FALSE; }              (m_targetId NOT stored)
    m_targetId = localObjectID;                        (this+4)
    ~temp;                                             (exe Destruct 0x7FCC1A
                                                        once; ours may inline
                                                        -- inline_ok)
    return rc == 1;                                    (BOOL)

Evidence 50F2C0.md.  Unmarshal chassis is c508ba0 (CMessageStartTextScreen::
UnmarshalMessage, committed passing): same wire (header 3, ids +3/+7, len
+0xB, bytes +0xC), same Find on the embedded remote object array, same
ctor/assign/dtor stub family so no allocation fires on either side (the
ctor's `ret: 'ecx'` hands back the temp's this-pointer, c508ba0 pattern).
Differences: m_sAreaString is a real CString member (assign IS called on
both sides -- c508ba0's assign was vanilla-absent and inline_ok'd), the
point/speed stores land in the compared state, and the Find miss returns
FALSE early (StartTextScreen stored INVALID_INDEX and kept decoding; ours
carries the same early-out, NOTE: Missing trailing guard == the exe's
absent len+0x1A dwSize assert, a deliberate port note, not a gap).

The 9-byte stack scratch caps the copy domain: sets stay at len <= 9 (both
sides share the latent scratch overflow for longer names -- exe movsd+movsb
loops and ours memcpy are equally unbounded; the emu stack frame is small,
so the fixtures exercise the real contract domain, not the overflow).

this is 0x24 on both sides (vptr 0, m_targetId 4, m_sAreaString 0xC,
m_src 0x10, m_dest 0x18, m_speed 0x20 -- ours offsets resolved live from
the build PDB, c467a80 pattern; remote-array ours offset likewise).
field_mapped resolves every member per side live.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE hit, FALSE miss.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c508ba0/c50f100 constants).
# ours side: resolved live from the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54    # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A    # embedded CGameRemoteObjectArray (exe constant)

CASE = {
    'name': 'CMessageStartScroll::UnmarshalMessage',
    'short': 'CMessageStartScroll::Unmarshal',
    'exe': 0x50F2C0,
    'ours': 'CMessageStartScroll::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStartScroll',
    'this_size': 0x24,
    'members': ('m_targetId', 'm_sAreaString', 'm_src', 'm_dest', 'm_speed'),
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
              'memcpyiat_ours': ('import', 'memcpy'),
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
    rl = len(inp['area'])
    wire_len = 0x1A + rl          # Marshal's *dwSize; Unmarshal ignores it
    this = blk_alloc(0x24)
    pdata = blk_alloc(0x40)       # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    rarray = game + 0x3800        # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    m.set_this(off['m_sAreaString'], b'\x99' * 4)   # assign is stubbed
    m.set_this(off['m_src'], b'\xCC' * 8)
    m.set_this(off['m_dest'], b'\xCC' * 8)
    m.set_this(off['m_speed'], b'\xDD')
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')      # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', rl))
    m.uc.mem_write(pdata + 0xC, inp['area'].encode('latin-1'))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # a real CString ctor returns `this`; both call sites then hand that
    # retval on as the operator= source arg (c508ba0 ret-ecx pattern).
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})   # vanilla dtor count may differ from ours
    if side == 'ours':
        # the wire->scratch copy vanilla inlines (movsd+movsb loops)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # Find hit: m_targetId = localId; plain 6-byte area name
    'set1-hit-ar1000': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                            findRet=1, area='AR1000',
                            srcx=100, srcy=200, destx=300, desty=400,
                            speed=30),
    # Find miss: early FALSE, m_targetId keeps its poison seed, points and
    # string still land (they precede the Find on both sides)
    'set2-miss-false': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x777, findRet=0, area='AR1000',
                            srcx=0, srcy=0, destx=0, desty=0, speed=0),
    # empty string: length byte 0, ctor(...,0), no copy iterations
    'set3-empty-string': dict(playerId=0, objectId=-1, localId=-1,
                              findRet=1, area='',
                              srcx=7, srcy=8, destx=9, desty=10, speed=1),
    # odd length exercises the movsb tail (vanilla); extreme ids/points
    'set4-odd-tail': dict(playerId=0x99, objectId=0x7F001, localId=-2,
                          findRet=1, area='ODD',
                          srcx=-1, srcy=-2, destx=0x7F000000,
                          desty=-0x80000000, speed=255),
    # boundary length 9: exactly fills the 9-byte stack scratch, dword loop
    # + 1 tail byte, negative localId stored on hit
    'set5-boundary-9': dict(playerId=-5, objectId=0, localId=0,
                            findRet=1, area='AREANAME9',
                            srcx=1, srcy=2, destx=3, desty=4, speed=6),
}
