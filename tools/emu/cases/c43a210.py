"""CASE 0x43A210 CBaldurMessage::SendAreaMapNoteToServer(CString, WORD,
WORD, CString, DWORD, STRREF) -> BOOLEAN (multiplayer area-map-note sender,
G5-NET group; the exe caller 0x47B41A lives in CGameAreaNotes::Add).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
CNetwork sits at chitin+0x952 on both sides (ours' CChitin::cNetwork rel
asserted == 0x952, live PDB read); m_bConnectionEstablished +0x6E0,
m_bIsHost +0x6E1, m_nHostPlayer +0x78E, m_psPlayerName +0x736 are planted
through the exe literals on orig (chitin+0x1032/0x1033/0x10e0/0x1088) and
the live CNetwork offsets on ours (asserted equal so layout drift fails
loudly).  The driven host name is a planted NUL-terminated buffer
("PLAYER1" or "").  sArea and sNote are BY-VALUE CString args: each pushed
dword IS m_pchData, pointing at a planted CStringData header (nRefs 1,
len == alloc) + chars + NUL, so the exe's [m_pchData-8] reads (0x43a2e6
note, 0x43a2ed area) and ours' GetLength reads agree.

Wire layout (exe, all verified in the listing): buf[0] = area length low
byte (0x43a36d), buf[1..len] = area text (copy 1, 0x43a379..0x43a390),
buf[len+1..+2] = nStartX (0x43a392..0x43a397), buf[len+3..+4] = nStartY
(0x43a3a0), buf[len+5..+8] = note length FULL dword (0x43a3a7), then the
note text (copy 2, 0x43a3bd..0x43a3d4), dwFlags (0x43a3da), strRef
(0x43a3dd); SendSpecificMessage size = (areaLen & 0xff) + noteLen + 17
(0x43a3f9..0x43a3fc).

Waivers (each verified against the listings, exe 0x43a210..0x43a468 vs
ours 0x69b0a0..0x69b230):
 1. Session gates: exe inlines the [g_pChitin]+0x1032 byte test (0x43a241)
    and the +0x1033 cmp 1 (0x43a293..0x43a29c); ours reaches the bytes
    through real GetSessionOpen (0x6ae890) and GetSessionHosting
    (0x6ae840) accessor calls (ILT-resolved, unstubbed, pure) over the
    same planted bytes -- the c43b1a0 waiver-1 mechanism split, no stub
    events either side.
 2. CString temp: the exe inlines construction from the empty-string
    static [0x8c1758] -> m_pchData at E-0x18 BEFORE the gates
    (0x43a233..0x43a238); ours calls the real default ctor
    ??0CString@@QAE@XZ BEFORE the gate (C++ scoping).  Ours-only ctor
    stub, inline_ok=True.  Every exit dtors temp + both by-value CString
    copies (exe 0x43a250..0x43a278 bail-1 / 0x43a328..0x43a34c bail-2 /
    0x43a428..0x43a450 send); ours has the same three objects but a
    different count/order -- ctd stubbed inline_ok=True (c43b1a0
    waiver-11 rule).
 3. Host name: exe calls its real operator=(LPCTSTR) 0x7fcd57 from the ""
    literal 0x8c5cf8 on the host==-1 arm (0x43a2ab) and operator=(const
    CString&) 0x7fcd07 from chitin+0x1088+host*4 (0x43a2bb..0x43a2c7),
    receiver = the temp; ours' real GetHostPlayerName
    (?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z, unstubbed, by-ref
    void; source m_nHostPlayer != -1 ? names[host] : "") calls compat
    operator= the same way.  Both stubbed under the SAME two names with
    action 'assign_ecx': the refcount dance vs alloc-copy both reduce to
    the one observable store temp.m_pchData = source, and that write
    lands on the stack (dropped) on both sides.
 4. Compare: exe CRT strcmp 0x7e7a54 runs REAL (unstubbed) over
    (sHostName.m_pchData, "" literal 0x8c5cf8) at 0x43a2d0..0x43a2de --
    the bail (je 0x43a328) fires when the HOST NAME IS EMPTY; ours'
    compare ?CStringCompare@@YAHPBD0@Z (real, unstubbed) is a pure byte
    loop over the same planted bytes.  "PLAYER1" != "" sends; "" == ""
    bails.  The exe "" literal 0x8c5cf8 is asserted NUL orig-side; ours
    folds its own "" literal (different address, masked slots).
 5. Buffer: exe threshold read [0x8abe0c] = 0x4000 (0x43a2f0,
    pefile-verified) against lea ecx,[ecx+ebp+0x11] (0x43a302) makes the
    operator-new heap arm (0x43a315..0x43a31b) DEAD on every driven set
    (max post-fix wire size 272 < the 0x110 watch); both sides take the
    static arm (exe 0x8d8fe4, ours ?STATICBUFFER@@3PAEA, both watched as
    'wxbuf').  The null-buffer bail (test ebx,ebx / je 0x43a328) is dead
    with it, and the operator-delete free (cmp ebx,0x8d8fe4 / je
    0x43a428, call 0x7fc984) never fires -- no delete stubs needed
    (c43b1a0 waiver-6 mechanism).
 6. Area-length mask: the exe masks the area length to a BYTE (and
    ebp,0xff, 0x43a2f8) before EVERY use -- threshold (lea
    [ecx+ebp+0x11], 0x43a302), GetBuffer arg (push ebp, 0x43a368), copy-1
    count (rep movsd/movsb over ebp, 0x43a379..0x43a390), the X/Y/note
    offsets (0x43a397/0x43a39c..0x43a3a0/0x43a3a7) and the wire size
    (push ebp, 0x43a3fc).  buf[0] gets al = the FULL length's low byte
    (0x43a36d), which equals the masked byte.  Ours matched only
    post-fix (BYTE cast -- fix commit 095204ae1; mask-256 / mask-300 DIFFED
    pre-fix through the compared SSM size slot).  The NOTE length stays
    FULL-width on both sides: exe reads allocNote = [sNote-8] unmasked
    (0x43a2e6), stores it as a dword (0x43a3a7), copies it in full
    (0x43a3bd..0x43a3d4) and adds it to the wire size (0x43a3c9) -- the
    area/note asymmetry is real in the exe and preserved.
 7. Copy: exe rep movsd/movsb twice (area 0x43a379..0x43a390, note
    0x43a3bd..0x43a3d4) vs ours' CRT memcpy import twice (stubbed
    'copy', c43b1a0 waiver-8 rule).  GetBuffer (exe 0x7fcffe thiscall
    ret 4 / ours ?GetBuffer@CString@@QAEPADH@Z) runs REAL on both sides
    over the planted headers (nMinBufLength <= alloc -> no realloc,
    pure); ours' compat GetBuffer additionally clamps nMinBufLength up
    to GetLength(), and EnsureCapacity returns early on nAllocLength >=
    len, so it is a no-op at capacity == len (c43b1a0 precedent) -- both
    sides pure, including GetBuffer(0) on the empty-note sets.
 8. Message constants: exe reads image bytes [0x84cf61]=0x41 (MSG_TYPE)
    and [0x84cf62]=0x6e (MSG_SUBTYPE) and dword [0x85e664]=0x200
    (SEND_GUARANTEED), all pefile-verified; ours folds 0x41/0x6e
    literals (push imm) and really loads its own SEND_GUARANTEED static
    (asserted == 0x200 on both sides).  Same push sequence, compared
    through the send event's args.
 9. SendSpecificMessage stubbed as a COMPARED call both sides (exe
    0x7a84f0, ret 24 / ours map); arg_masks exclude the &sHostName (slot
    1 -- frame pointers differ) and the buffer pointer (slot 5 -- exe
    0x8d8fe4 vs ours' map address); this, SEND_GUARANTEED, type,
    subtype and SIZE are compared for real -- the size slot is what
    catches the pre-fix area-length divergence.
10. Watch window: the 'wxbuf' image entry compares the first 0x110 bytes
    of both sides' STATICBUFFER; both are zero in the image, so bytes
    untouched by the run compare 0 == 0.  Post-fix max driven write is
    272 (mask-255, empty note) -- exactly in the window; the pre-fix
    ours-side over-writes (up to 317 bytes on mask-300) landed inside
    ours' 16KB STATICBUFFER, harmlessly outside the watch.

Undriven arm (documented, not emulated): host outside -1..21 reads
names[host] past the 22-entry array (exe would OOB-read the chitin blob;
UB).  Driven hosts are -1, 2 and 3.  All other arms are driven by the
sets below.

Sets: session closed; hosting (bail); host == -1 ("" literal arm, empty
name bail); host 3 with an empty planted name (copy arm, bail); send
("AR1000" + 8-byte note, wire 31); empty note (GetBuffer(0), wire 23);
255-byte area (mask boundary, wire 272 = window edge); 256-byte area
(mask to 0, wire 17); 300-byte area (mask to 44, wire 61).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::SendAreaMapNoteToServer',
    'short': 'SendAreaMapNoteToServer',
    'exe': 0x43A210,
    'ours': ('map',
             '?SendAreaMapNoteToServer@CBaldurMessage@@QAEEVCString@@GG0II'
             '@Z'),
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
        'emptystr': 0x8C5CF8,
        'msgtype': 0x84CF61,
        'msgsub': 0x84CF62,
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    la, nl = len(inp['res']), len(inp['note'])
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    resb = blk_alloc(12 + la + 1)          # CStringData header + chars + NUL
    noteb = blk_alloc(12 + nl + 1)
    aarea = blk_alloc(4)                   # by-value CString: holds m_pchData
    ax = blk_alloc(4)
    ay = blk_alloc(4)
    anote = blk_alloc(4)
    aflags = blk_alloc(4)
    aref = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sArea', aarea, 4, 'val'), ('nStartX', ax, 4, 'val'),
                 ('nStartY', ay, 4, 'val'), ('sNote', anote, 4, 'val'),
                 ('dwFlags', aflags, 4, 'val'), ('strRef', aref, 4, 'val')])
    # by-value CString args: the pushed dword IS m_pchData
    m.set_arg('sArea', 0, pack('<I', resb + 12))
    m.set_arg('sNote', 0, pack('<I', noteb + 12))
    m.set_arg('nStartX', 0, pack('<I', inp['x']))
    m.set_arg('nStartY', 0, pack('<I', inp['y']))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('strRef', 0, pack('<I', inp['strref']))

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x41
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 0x6e
        assert m.uc.mem_read(a('emptystr'), 1) == b'\x00'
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
    # planted CStringData: nRefs 1, len == alloc; chars at ptr+12
    m.uc.mem_write(resb, pack('<iii', 1, la, la) + inp['res'] + b'\0')
    m.uc.mem_write(noteb, pack('<iii', 1, nl, nl) + inp['note'] + b'\0')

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
        # exe inlines rep movsd/movsb twice; ours calls the CRT memcpy
        # import (c43b1a0 waiver-8 rule)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, hosting=0, host=2, name='PLAYER1', res=b'AR1000',
         note=b'NOTE0008', x=0x11, y=0x22, flags=0x3, strref=0x12345)
SETS = {
    'closed':     dict(W, open=0),          # first guard -> FALSE
    'hosting':    dict(W, hosting=1),       # second guard -> FALSE
    'no-host':    dict(W, host=-1, name=''),  # "" literal arm, empty bail
    'empty-name': dict(W, host=3, name=''),   # copy arm, empty-name bail
    'send':       dict(W),                  # area + note, wire 31
    'send-empty-note': dict(W, note=b''),     # GetBuffer(0), wire 23
    'mask-255':   dict(W, res=b'A' * 255, note=b''),  # boundary, wire 272
    'mask-256':   dict(W, res=b'B' * 256, note=b''),  # mask to 0, wire 17
    'mask-300':   dict(W, res=b'C' * 300, note=b''),  # mask to 44, wire 61
}
