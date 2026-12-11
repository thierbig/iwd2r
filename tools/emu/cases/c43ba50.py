"""CASE 0x43BA50 CBaldurMessage::MultiplayerSynchRequest() -> BOOLEAN
(multiplayer 'ask the host for a synch' helper, G5-NET group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin in each side's global (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
Session-open byte at chitin+0x1032, hosting byte at chitin+0x1033, host-player
dword at chitin+0x10E0 and the m_psPlayerName CString array base at
chitin+0x1088 are planted through the exe literals on orig and the live
CNetwork offsets on ours (0x952+0x6E0 / +0x6E1 / +0x78E / +0x736 -- asserted
equal so any layout drift fails loudly instead of silently missing the plants).
The driven player name is a planted NUL-terminated buffer ("REMOTE" or "").
The gates and GetHostPlayerName run REAL on both sides (exe reads the bytes
inline; ours calls its real GetSessionOpen/GetSessionHosting/GetHostPlayerName
-- all pure, import-free), so no stub event fires for the gates and the
host-name selection (-1 -> "" literal, else names[host]) is made by real code.

Waivers (each verified against the listings, exe 0x43ba50..0x43bb50 vs ours
0x6857a0..0x685813):
 1. Session gates: exe inlines the [g_pChitin]+0x1032 byte test and the
    +0x1033 cmp 1 (0x43ba74/0x43ba8a); ours calls real GetSessionOpen
    (ILT 0x40f06a) and GetSessionHosting (ILT 0x418dc2) over the same planted
    bytes.  No stub events either side; call lists stay symmetric.
 2. Host read: both sides read the same dword [chitin+0x10E0] and compare
    against -1 (exe 0x43ba9f, ours inside real GetHostPlayerName 0x6adaf9).
    No BYTE-vs-DWORD deviation in this row (unlike KickOutWaitingForSignal).
 3. CString temp: the exe inlines construction from the empty-string static
    [0x8c1758] -> m_pchData 0x8c176c (image byte 0x00, pefile-verified;
    0x43ba66..0x43ba6b); ours calls the real default ctor (ILT 0x4163bf)
    BEFORE the gate.  Ours-only ctor stub, inline_ok=True.
 4. Assign: exe calls its real operator=(LPCTSTR) 0x7fcd57 from the "" literal
    0x8c5cf8 (image byte 0x00, pefile-verified) on the host==-1 arm
    (0x43baa4) and operator=(const CString&) 0x7fcd07 from names[host]
    (0x43bab4..0x43bac0); ours' real GetHostPlayerName (0x6adaf0, unstubbed)
    calls compat operator= 0x8fae10 / 0x8fadc0 the same way.  All four are
    stubbed under the SAME two names with action 'assign_ecx': the exe's
    refcount dance and ours' alloc-copy both reduce to the one observable
    store temp.m_pchData = source (the -1-vs-array choice is real code on
    both sides; the string CONTENT flows through the compares below).
 5. Compare: exe CRT strcmp 0x7e7a54 runs REAL (unstubbed) over the planted
    NUL-terminated bytes (c430dc0 precedent); ours' compare 0x8fb360 (ILT
    0x417427) also runs REAL -- a pure byte loop, no imports.  The branch
    each side takes comes off the real byte contents: "REMOTE" != "" sends,
    "" == "" bails.
 6. SendSpecificMessage stubbed as a compared call both sides (exe
    0x7a84f0 / ours 0x6b0060); arg_masks exclude the &CString (slot 1) and
    the NULL buffer (slot 5) -- flags/type/subtype are compared for real.
 7. Message constants: exe reads image bytes [0x84cfc8]=0x73 (type) and
    [0x84cfc9]=0x52 (subtype) and dword [0x85e664]=0x200 (SEND_GUARANTEED),
    all pefile-verified; ours compiles literals 0x73/0x52 and reads its own
    SEND_GUARANTEED static [0xc5d19c]=0x200 (pefile-verified).  Same push
    sequence, compared through the send event's args.
 8. Dtor: both sides dtor the temp on every exit (exe 0x7fcc1a at
    0x43bb11/0x43bb3b, ours 0x42058b); stubbed inline_ok=True.

Undriven arm (documented, not emulated): host outside 0..21 reads
names[host] past the 22-entry array (exe would OOB-read the chitin blob; UB).
Driven hosts are -1, 1 and 2.

Sets: session closed; hosting (bail); host == -1 ("" literal arm, empty name
bail); host 2 with name "REMOTE" (send, TRUE); host 1 with an empty planted
name (copy arm, bail).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::MultiplayerSynchRequest',
    'short': 'MultiplayerSynchRequest',
    'exe': 0x43BA50,
    'ours': ('map', '?MultiplayerSynchRequest@CBaldurMessage@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ssm': 0x7A84F0,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'ctol': 0x7FCD57,
        'ctol_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctc': 0x7FCD07,
        'ctc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])
    m.uc.mem_write(a('chitin') if side == 'ours' else 0x8CF6D8, pack('<I', chitin))

    # CNetwork lives at chitin+0x952 on both sides; m_bConnectionEstablished
    # 0x6E0 / m_bIsHost 0x6E1 / m_nHostPlayer 0x78E / m_psPlayerName 0x736 are
    # exe literals, read live for ours and asserted equal (drift = loud).
    net_open, net_hosting, net_host, net_names = (0x6E0, 0x6E1, 0x78E, 0x736)
    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == net_open
        assert net['m_bIsHost'][0] == net_hosting
        assert net['m_nHostPlayer'][0] == net_host
        assert net['m_psPlayerName'][0] == net_names
    netbase = chitin + 0x952
    m.uc.mem_write(netbase + net_open, pack('<B', inp['open']))
    m.uc.mem_write(netbase + net_hosting, pack('<B', inp['hosting']))
    m.uc.mem_write(netbase + net_host, pack('<I', inp['host'] & 0xFFFFFFFF))
    if inp['host'] >= 0:
        nameblk = blk_alloc(8)
        m.uc.mem_write(nameblk, inp['name'].encode() + b'\0')
        m.uc.mem_write(netbase + net_names + 4 * inp['host'],
                       pack('<I', nameblk))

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
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code', 'addr': a('cto'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(open=1, hosting=0, host=2, name='REMOTE')
SETS = {
    'closed': dict(W, open=0),
    'hosting': dict(W, hosting=1),
    'host-empty': dict(W, host=-1, name=''),
    'send': dict(W),
    'empty-name': dict(W, host=1, name=''),
}
