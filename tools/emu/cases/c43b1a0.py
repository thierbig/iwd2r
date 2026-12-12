"""CASE 0x43B1A0 CBaldurMessage::SendDeleteAreaVote(CString, BOOLEAN) -> BOOLEAN
(multiplayer 'host a delete-area vote' helper, G5-NET group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
CNetwork sits at chitin+0x952 on both sides (ours' CChitin::cNetwork rel
asserted == 0x952, live PDB read); m_bConnectionEstablished +0x6E0,
m_bIsHost +0x6E1, m_nHostPlayer +0x78E, m_psPlayerName +0x736 are planted
through the exe literals on orig and the live CNetwork offsets on ours
(asserted equal so layout drift fails loudly instead of silently missing
the plants).  The driven host name is a planted NUL-terminated buffer
("PLAYER1" or "").  sArea is a BY-VALUE CString arg: the pushed dword IS
m_pchData, pointing at a planted CStringData header (nRefs 1, len == alloc
== la) + chars + NUL, so the exe's [m_pchData-8] alloc read (0x43b256) and
ours' GetLength read agree.

Waivers (each verified against the listings, exe 0x43b1a0..0x43b37b vs
ours 0x69c270..0x69c3a4, sibling-build ILT preview):
 1. Session gates: exe inlines the [g_pChitin]+0x1032 byte test (0x43b1f0)
    and the +0x1033 cmp 1 (0x43b201); ours also inlines the gate branch but
    reaches the bytes through real GetSessionOpen (0x6ae8d0) and
    GetSessionHosting (0x6ae880) accessor calls (ILT-resolved, unstubbed,
    pure) over the same planted bytes -- the c43ba50/c436d40 mechanism
    split, no stub events either side.
 2. Vote char: exe reads image bytes [0x84cf78]='y' / [0x84cf79]='n'
    (0x43b1d5/0x43b1e1, pefile-verified) and stores the chosen char BACK
    into its bVote arg slot (a stack write, dropped by keep()); ours folds
    'y'/'n' literals.  Same byte either way, compared through the SSM
    event args and the buffer content.
 3. CString temp: the exe inlines construction from the empty-string static
    [0x8c1758] -> m_pchData at E-0x14 BEFORE the gates (0x43b1b8..0x43b1c5);
    ours calls the real default ctor ??0CString@@QAE@XZ.  Ours-only ctor
    stub, inline_ok=True.
 4. Assign: exe calls its real operator=(LPCTSTR) 0x7fcd57 from the ""
    literal 0x8c5cf8 on the host==-1 arm (0x43b21b..0x43b224) and
    operator=(const CString&) 0x7fcd07 from names[host]
    (0x43b22b..0x43b237), receiver = the temp at E-0x14; ours' real
    GetHostPlayerName (?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z,
    unstubbed, by-ref void) calls compat operator= the same way.  Both
    stubbed under the SAME two names with action 'assign_ecx': the
    refcount dance vs alloc-copy both reduce to the one observable store
    temp.m_pchData = source, and that write lands on the stack (dropped)
    on both sides; the -1-vs-array choice is real code on both sides and
    the string CONTENT flows through the compares below.
 5. Compare: exe CRT strcmp 0x7e7a54 runs REAL (unstubbed) over
    (sHostName.m_pchData, "" literal 0x8c5cf8) at 0x43b23c..0x43b246 --
    the bail (je 0x43b28c) fires when the HOST NAME IS EMPTY; ours'
    compare ?CStringCompare@@YAHPBD0@Z (real, unstubbed) is a pure byte
    loop over the same planted bytes.  "PLAYER1" != "" sends; "" == ""
    bails.
 6. Buffer: exe threshold read [0x8abe0c] = 0x4000 (0x43b259,
    pefile-verified) makes the operator-new heap arm (0x43b279) DEAD on
    every driven set (max wire size 257 < the 0x110 watch); both sides
    take the static arm (exe 0x8d8fe4, ours ?STATICBUFFER@@3PAEA, both
    watched as 'wxbuf').  CreateBuffer/DestroyBuffer are inlined on BOTH
    sides (no map symbols ours-side; ours' operator new[]/delete[] calls
    sit behind the same live threshold and never fire under these sets).
    The buffer POINTER flows into SSM masked (slot 5) and memcpy
    unrecorded; buffer CONTENT equality rides the image watch (c4297c0
    shape: the byte writes land in image regions, so verdicts are
    EQUAL(state), accepted by sweep).
 7. Length mask: the exe masks the length to a BYTE (and ebx,0xff,
    0x43b261) before every use -- threshold (lea eax,[ebx+2], 0x43b267),
    GetBuffer arg (0x43b2a7), copy count (rep movsd/movsb over ebx,
    0x43b2b3..0x43b2c4), vote index (0x43b2ca) and wire size (push ebx).
    buf[0] gets cl = the FULL length's low byte (0x43b2a4), which equals
    the masked byte.  Ours matches post-fix commit 4827c690b (BYTE cast).
    Sets send-256 (mask to 0: buf[0]=0, zero-length copy, vote at buf[1],
    wire size 2) and send-long (300 -> 44, wire size 46) pin it.
 8. Copy: exe rep movsd/movsb (0x43b2b3..0x43b2c4) vs ours' CRT memcpy
    import (stubbed 'copy', c43b4e0/c4297c0 rule); GetBuffer
    (exe 0x7fcffe / ours 0x8fc5c0) runs REAL on both sides over the
    planted header (nMinBufLength <= alloc -> no realloc, pure).
 9. Message constants: exe reads image bytes [0x84cf72]=0x6b (type) and
    [0x84cf74]=0x72 (subtype) and dword [0x85e664]=0x200 (SEND_GUARANTEED),
    all pefile-verified; ours folds 0x6b/0x72 and really loads its own
    SEND_GUARANTEED static (asserted == 0x200 on both sides).  Same push
    sequence, compared through the send event's args.
10. SendSpecificMessage stubbed as a COMPARED call both sides (exe
    0x7a84f0, ret 24 / ours 0x6b0ba0); arg_masks exclude the &CString
    (slot 1 -- stack pointers, 'STACK*' on both sides) and the buffer
    pointer (slot 5) -- this, flags, type, subtype and size are compared
    for real.
11. Dtor asymmetry: ret 8 (0x43b343/0x43b378) -> the exe dtors the temp
    AND the by-value sArea copy on every exit (0x43b295+0x43b360 bail /
    0x43b31a+0x43b32b send / 0x43b34f+0x43b360 gates), ours has the same
    two objects but a different count/order; ctd stubbed inline_ok=True.

Undriven arm (documented, not emulated): host outside 0..21 reads
names[host] past the 22-entry array (exe would OOB-read the chitin blob;
UB).  Driven hosts are -1, 1 and 2.  The null-buffer arm (0x43b288/
0x43b28a) and operator-delete (0x43b309) are dead under the live 0x4000
threshold.

Sets: session closed; hosting (bail); host == -1 ("" literal arm, empty
name bail); host 1 with an empty planted name (copy arm, bail); host 2
"AR1000" vote yes (send, TRUE); vote no; 255-byte area (mask boundary,
wire 257); 256-byte area (mask to 0); 300-byte area (mask to 44, wire 46).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::SendDeleteAreaVote',
    'short': 'SendDeleteAreaVote',
    'exe': 0x43B1A0,
    'ours': ('map', '?SendDeleteAreaVote@CBaldurMessage@@QAEEVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString'
                     '@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        # image constants: exe-only asserts (ours folds the literals),
        # except guar which ours really loads
        'staticsize': 0x8ABE0C,
        'msgtype': 0x84CF72,
        'msgsub': 0x84CF74,
        'votey': 0x84CF78,
        'voten': 0x84CF79,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    la = len(inp['res'])
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    resb = blk_alloc(12 + la + 1)          # CStringData header + chars + NUL
    aarea = blk_alloc(4)                   # by-value CString: holds m_pchData
    avote = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sArea', aarea, 4, 'val'), ('bVote', avote, 4, 'val')])
    # by-value CString arg: the pushed dword IS m_pchData
    m.set_arg('sArea', 0, pack('<I', resb + 12))
    m.set_arg('bVote', 0, pack('<I', inp['vote']))

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x6b
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 0x72
        assert struct.unpack('<B', m.uc.mem_read(a('votey'), 1))[0] == 0x79
        assert struct.unpack('<B', m.uc.mem_read(a('voten'), 1))[0] == 0x6e
    # SEND_GUARANTEED: real out-of-line load on BOTH sides (send arm)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # CNetwork lives at chitin+0x952 on both sides; m_bConnectionEstablished
    # 0x6E0 / m_bIsHost 0x6E1 / m_nHostPlayer 0x78E / m_psPlayerName 0x736
    # are exe literals, read live for ours and asserted equal (drift = loud).
    net_open, net_hosting, net_host, net_names = (0x6E0, 0x6E1, 0x78E, 0x736)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == net_open
        assert net['m_bIsHost'][0] == net_hosting
        assert net['m_nHostPlayer'][0] == net_host
        assert net['m_psPlayerName'][0] == net_names
    netbase = chitin + 0x952
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(netbase + net_open, bytes([inp['open']]))
    m.uc.mem_write(netbase + net_hosting, bytes([inp['hosting']]))
    m.uc.mem_write(netbase + net_host, pack('<I', inp['host'] & 0xFFFFFFFF))
    if inp['host'] >= 0:
        nameblk = blk_alloc(8)
        m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
        m.uc.mem_write(netbase + net_names + 4 * inp['host'],
                       pack('<I', nameblk))
    # planted CStringData: nRefs 1, len == alloc == la; chars at ptr
    m.uc.mem_write(resb, pack('<iii', 1, la, la) + inp['res'] + b'\0')

    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
        # exe inlines rep movsd/movsb; ours calls the CRT memcpy import
        # (c4297c0 rule)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, hosting=0, host=2, name='PLAYER1', vote=1, res=b'AR1000')
SETS = {
    'closed':     dict(W, open=0),          # first guard -> FALSE
    'hosting':    dict(W, hosting=1),       # second guard -> FALSE
    'no-host':    dict(W, host=-1, name=''),  # "" literal arm, empty bail
    'empty-name': dict(W, host=1, name=''),   # copy arm, empty-name bail
    'send':       dict(W),                  # vote yes, "AR1000"
    'send-n':     dict(W, vote=0),          # vote no
    'send-255':   dict(W, res=b'A' * 255),    # mask boundary, wire 257
    'send-256':   dict(W, res=b'B' * 256),    # mask to 0, wire size 2
    'send-long':  dict(W, res=b'C' * 300),    # mask to 44, wire size 46
}
