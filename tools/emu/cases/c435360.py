"""0x435360 CBaldurMessage::SendMapWorldCancelRequestToServer() -> BOOLEAN.

The client's map-world cancel request (survey 125 lineage; ours
src/CMessage.cpp:7040, evidence docs/evidence/435360.md).  The
GetHostPlayerName shape of 0x437240 TimeChangeToServer (c437240) with
the payload cut away -- SSM(sHostName, SEND_GUARANTEED, 109, 99, NULL,
0), no buffer at all:

    `this` never touched either side.  CLIENT gate (inverse of
        0x434EB0's host gate): if (!GetSessionOpen()
        [byte chitin+0x1032] || GetSessionHosting() == 1
        [+0x1033]): return FALSE.  exe inlines the byte reads; ours
        calls its out-of-line one-liners -- no stubs, c43ba50 rule
        (pure reads over the same planted bytes).
    sHostName temp: exe INLINES construction from the empty-CString
        global [0x8c1758]; ours calls the real default ctor first --
        ours-only ctor stub, inline_ok (c43ba50 waiver 3).
    GetHostPlayerName: exe inlines it -- m_nHostPlayer
        [chitin+0x10e0], -1 -> operator=(LPCTSTR) from the "" literal
        0x8c5cf8, else operator=(const CString&) from names[n]
        (chitin+0x1088+4*n); ours calls its REAL GetHostPlayerName
        (unstubbed, pure) making the same -1-vs-array choice -- all
        four op= sites stubbed under the SAME two names, action
        'assign_ecx': exe refcount dance vs ours alloc-copy reduce to
        the one observable store temp.m_pchData = source (c43ba50
        waiver 4).
    if (sHostName == ""): return FALSE -- exe CRT strcmp 0x7e7a54 runs
        REAL; ours' compat equality also REAL (pure byte loop,
        c437240 rule).  The branch comes off the planted bytes.
    SendSpecificMessage(&sHostName, 0x200, 109, 99, NULL, 0):
        buffer NULL and dwSize 0 compared UNMASKED (no STATICBUFFER,
        no payload lane at all -- nothing to watch); flags exe dword
        [0x85e664] vs ours' named SEND_GUARANTEED global (both
        asserted 0x200 live); type 109 / subtype 99: exe reads .data
        bytes [0x84cf8b]/[0x84cf8d] (asserted live), ours compiles
        immediates -- compared UNMASKED through the send event.
    ~CString on the temp on EVERY exit -- 1v1 comparable.
    return TRUE (bails FALSE).

Masks (c437240 verbatim): ctor/dtor this (per-side temp slot); op=
arg0 = the source pointer (per-image "" literal / per-side refcount
shapes); SSM name& (temp slot).  Every other stream field -- SSM
this/flags/type/subtype/buf/dwSize, op= this -- compares for real.

Layout (asserted against ours' PDB per side, drift loud): CChitin
embeds cNetwork +0x952; CNetwork m_bConnectionEstablished +0x6e0 /
m_bIsHost +0x6e1 / m_nHostPlayer +0x78e / m_psPlayerName +0x736 --
exe literals, ours asserted equal (guards chitin+0x1032/+0x1033 match
the exe too).  Image constants asserted live, never planted.

Expected verdicts: bail sets (`closed`/`hosting`/`host-empty`/
`empty-name`) EQUAL (empty stream, FALSE); send set (`send`) EQUAL --
SSM with buf NULL dwSize 0, no image writes anywhere.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
NET_OPEN = 0x6E0         # + CNetwork::m_bConnectionEstablished
NET_HOSTING = 0x6E1      # + CNetwork::m_bIsHost
NET_HOST = 0x78E         # + CNetwork::m_nHostPlayer
NET_NAMES = 0x736        # + CNetwork::m_psPlayerName
GUARD_OPEN = 0x1032      # chitin + NET_REL + NET_OPEN
GUARD_HOST = 0x1033      # chitin + NET_REL + NET_HOSTING

CASE = {
    'name': 'CBaldurMessage::SendMapWorldCancelRequestToServer',
    'short': 'map-world cancel: client send to host player name, no payload',
    'exe': 0x435360,
    'ours': ('map',
             '?SendMapWorldCancelRequestToServer@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@'
                     'QAEEABVCString@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # image constants (asserted, never planted)
        'msgtype': 0x84CF8B,
        'msgsub': 0x84CF8D,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    # CNetwork embed + member offsets agree per side (asserted; drift loud)
    if side == 'ours':
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        net = layout.our_offsets(pdb, 'CNetwork')
        assert ch['cNetwork'][0] == NET_REL
        assert NET_REL + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert NET_REL + net['m_bIsHost'][0] == GUARD_HOST
        assert net['m_nHostPlayer'][0] == NET_HOST
        assert net['m_psPlayerName'][0] == NET_NAMES

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)   # covers the guards +0x1032/0x1033 and
                                 # names +0x1088+4*21
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    # -- image constants (asserted, never planted) --------------------------
    if side == 'orig':
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 109
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 99
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # -- plants -------------------------------------------------------------
    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8,
                   pack('<I', chitin))
    netbase = chitin + NET_REL
    m.uc.mem_write(netbase + NET_OPEN, pack('<B', inp['open']))
    m.uc.mem_write(netbase + NET_HOSTING, pack('<B', inp['hosting']))
    m.uc.mem_write(netbase + NET_HOST, pack('<I', inp['host'] & 0xFFFFFFFF))
    if inp['host'] >= 0:
        nameblk = blk_alloc(8)
        m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
        m.uc.mem_write(netbase + NET_NAMES + 4 * inp['host'],
                       pack('<I', nameblk))

    # -- stubs --------------------------------------------------------------
    # SSM: name& (per-side temp slot) masked; this/flags/type/subtype/buf
    # (NULL)/dwSize (0) compare for real
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6,
                'pop': 24,
                'arg_masks': [None, 0, None, None, None, None, None],
                'default': {'ret': 0}})
    # the four op= sites under TWO names; assign_ecx = the one observable
    # store temp.m_pchData = source (refcount dance vs alloc-copy)
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    # ours-only: exe inlines the default ctor (empty-CString global seed)
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, hosting=0, host=2, name='REMOTE')

SETS = {
    # session closed -> return, no temps
    'closed': dict(W, open=0),
    # hosting -> return (client-only send)
    'hosting': dict(W, hosting=1),
    # host == -1 -> "" literal arm, empty name bail
    'host-empty': dict(W, host=-1, name=''),
    # the send: SSM("REMOTE", 0x200, 109, 99, NULL, 0), TRUE
    'send': dict(W),
    # names[1] = "" -> copy arm, bail
    'empty-name': dict(W, host=1, name=''),
}
