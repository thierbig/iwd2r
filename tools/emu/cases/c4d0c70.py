r"""0x4D0C70 CGameSpy::sub_4D0C70(nAddress, nPort) -- GameSpy query-send.

Builds the "\queryid\<id>.<counter>\n" line into a local CString, appends
it to m_pResponse via memcpy, sends the whole buffer to nAddress:nPort
with a fresh sockaddr_in, then zeroes the 0x578-byte response buffer and
resets m_nResponseLength.  Returns FALSE when m_pResponse is NULL, TRUE
otherwise.

The exe inlines the CString ctor (shared-empty-string pointer load), the
memcpy (rep movs) and the final memset (rep stosd); ours calls the real
CString ctor, IAT memcpy/memset import thunks -- one-sided inline_ok and
the write-sequence tolerance (row-2 sub_4D0B80 precedent) keep those
aligned.  CString::Format differs in shape (exe: cdecl wrapper 0x7FAEE8
with caller add esp,0x10; ours: FormatPrintf member reached as a 4-arg
cdecl-shaped call through an ILink thunk) but both take &obj, fmt,
m_nQueryId, m_nQueryCounter in that order; both sides stub it with
action 'store_arg' writing the planted cstr data pointer through the
masked object-ptr arg.  GetBuffer (exe 0x7FCFFE, thiscall, nMin = the
length read at [ptr-8]) is stubbed to return the planted data pointer
and its nMin argument IS compared: the exe pushes the length (0x4D0CF2
`push ebp`), ours pushed 0 until the fix (GetBuffer(nLength)).  The
CString dtor runs once per side on the ok path (exe also on the null
path) -- inline_ok drops the one-sided null-path call.

Winsock: exe htons/sendto are IAT slots (stdcall pop 4/24); ours' sendto
(win32_stubs 0x954730) loads g_gameSpySockets and tail-jmps through slot
+0x14 (cdecl pop 0, outer caller cleans) -- plant the table self-pointing
and hook that slot.  ours' htons (win32_stubs 0x9544C0: read the WORD
argument, swap its bytes, ret) never uses the table, so the table slot
+0x0C is hooked for nothing on our side and the exe-side htons stub
answers the byte-swapped port.  (CASE DEFECT, task 259: the stub answered
the constant 0x901F, which is the swap of the default port 0x1F90 only;
the note also claimed ours went through slot +0x0C.  Set zeroaddr, port
0: exe 901F0002, ours 00000002.)  sendto args are identical (socket
handle, m_pResponse, length, 0, &sockaddr, 16); the sockaddr pointer is
masked and its first two dwords compared (arg_dwords): family |
port<<16, address.  The exe never
zeroes sin_zero (no store to +8..+15 of the local before sendto: it
sends stack bytes); ours memsets the sockaddr_in.  Not compared, not
copied.

The 0x578-byte reply buffer is a preseeded 0xAA block: the append (write
sequence: dest = m_pResponse + m_nResponseLength) and the final zero
fill (0x4D0D61..0x4D0D66 `mov ecx,0x15e; rep stosd`) are compared in the
final state.  The exe's memcpy is rep movsd + a 1-byte rep movsb tail,
ours one memcpy: the write-seq lane differs in granularity only
(EQUAL(state)).

Sets: nullbuf (m_pResponse = NULL -> FALSE, no winsock calls), sendfail
(sendto -> SOCKET_ERROR; the function ignores it and still returns TRUE),
ok (sendto -> 13 -> TRUE).  nullbuf vs ok differ ONLY in the receiver
m_pResponse preseed, which drives the branch on both sides.
Second read (task 259): tail545 (length 0x545: the line is appended
after a full reply, sent length 0x552), fits (length 0x56B: 0x578
exactly, the last byte of the buffer), sendfail-tail (a failed send of a
long reply still zeroes the buffer and the length), wrap (counter
0xFFFFFFFF -> 0, id 0xFFFFFFFF), zeroaddr (address 0, port 0, length
0x534).  Read start to end again = same (counter ++ before Format, both
length reads [ptr-8] 0x4D0CEC / 0x4D0D1C around GetBuffer, m_nResponseLength
re-read 0x4D0D1F, sockaddr stores family 2 / htons / nAddress 0x4D0D34,
0x4D0D47, 0x4D0D3B, rep stosd 0x15E, length 0); one src fix: GetBuffer
hands the length over.

NOT TESTED: the real CString::Format body (stubbed: only the argument
order id, counter is compared, never the formatted text), the real
GetBuffer, sin_zero, the sendto return value beyond 13 / SOCKET_ERROR.
"""

CASE = {
    'name': 'CGameSpy::sub_4D0C70',
    'short': 'GameSpyQuerySend',
    'exe': 0x4D0C70,
    'ours': 'CGameSpy::sub_4D0C70',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_hQuerySocket', 'm_nResponseLength', 'm_nQueryId',
                'm_nQueryCounter', 'm_pResponse'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'gspy_ours': ('map', '?g_gameSpySockets@?A0xb8fa35dc@@3PBUIWD2R_GameSpySockets@@B'),
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'getbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours' CRT import-thunk calls (0xbcb0c5 memcpy / 0xbcb0b9 memset);
        # exe inlines rep movs / rep stosd -- inline_ok keeps call lists aligned
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
        # exe VC6 CString helpers + winsock IAT slots (pefile-confirmed)
        'fmt_orig': 0x7FAEE8,
        'getbuf_orig': 0x7FCFFE,
        'dtor_orig': 0x7FCC1A,
        'htons_orig': 0x847578,
        'sendto_orig': 0x84757C,
    },
}

_TBL_SLOTS = (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24)

_FMT = b'\\\\queryid\\\\5.1\\n\x00'
_LEN = 13                              # nDataLength of the formatted line

# sendto rets per set
_SENDTO = {'nullbuf': [], 'sendfail': [0xFFFFFFFF], 'ok': [_LEN]}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a_addr = blk_alloc(4)              # nAddress (ULONG)
    a_port = blk_alloc(4)              # nPort (u_short, pushed as dword)
    cstr = blk_alloc(0x20)             # planted CString header + buffer
    pdata = blk_alloc(0x578)           # m_pResponse response buffer
    tbl = blk_alloc(0x28)              # ours' winsock dispatch table
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
    ])
    m.uc.mem_write(a_addr, p('<I', inp.get('addr', 0x7F000001) & 0xFFFFFFFF))
    port = inp.get('port', 0x1F90) & 0xFFFF
    m.uc.mem_write(a_port, p('<I', port))
    cstr_data = cstr + 12
    # CString header at [ptr-12..]: nRefs=1 (no COW), nDataLength=13,
    # nAllocLength=13; GetBuffer/Format are stubbed so only the [ptr-8]
    # length read by both bodies matters.
    m.uc.mem_write(cstr, p('<III', 1, _LEN, _LEN) + _FMT)
    # preseed the response buffer with a pattern so the final-state compare
    # proves the trailing memset zeroed all 0x578 bytes
    m.uc.mem_write(pdata, b'\xAA' * 0x578)  # scratch buffer fill

    setname = ('nullbuf' if inp.get('null') else
               'sendfail' if inp.get('sfail') else 'ok')
    n_rlen = inp.get('rlen', 0)

    # receiver preseed: live offsets ours-side, exe literals verified against
    # src/CGameSpy.h (000E/0016/001A/001E/0022, identical both sides)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CGameSpy')
        o_sock = off['m_hQuerySocket'][0]
        o_rlen = off['m_nResponseLength'][0]
        o_qid = off['m_nQueryId'][0]
        o_qctr = off['m_nQueryCounter'][0]
        o_pres = off['m_pResponse'][0]
    else:
        o_sock = 0x0E
        o_rlen = 0x16
        o_qid = 0x1A
        o_qctr = 0x1E
        o_pres = 0x22
    m.uc.mem_write(this + o_sock, p('<I', 0x01B3))
    m.uc.mem_write(this + o_rlen, p('<I', n_rlen))
    m.uc.mem_write(this + o_qid, p('<I', inp.get('qid', 5) & 0xFFFFFFFF))
    m.uc.mem_write(this + o_qctr, p('<I', inp.get('qctr', 0) & 0xFFFFFFFF))
    m.uc.mem_write(this + o_pres, p('<I', 0 if inp.get('null') else pdata))

    fmt_spec = {'name': 'CString_Format', 'kind': 'code',
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, None, None, None],
                'arg_cstr': [False, True, False, False],
                'action': 'store_arg', 'val': cstr_data}
    getbuf_spec = {'name': 'CString_GetBuffer', 'kind': 'code',
                   'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                   'arg_masks': [0, None], 'rets': [cstr_data]}
    dtor_spec = {'name': 'CString_Destruct', 'kind': 'code',
                 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                 'inline_ok': True, 'default': {'ret': 0}}
    htons_spec = {'name': 'htons', 'conv': 'cdecl' if side == 'ours' else 'stdcall',
                  'nargs': 1, 'pop': 0 if side == 'ours' else 4,
                  'arg_masks': [None],
                  'rets': [((port & 0xFF) << 8) | (port >> 8)],
                  'kind': 'code' if side == 'ours' else 'iat',
                  'addr': tbl + 0x0C if side == 'ours' else addrs['htons_orig'],
                  'inline_ok': side != 'ours'}
    sendto_spec = {'name': 'sendto', 'kind': 'code' if side == 'ours' else 'iat',
                   'addr': tbl + 0x14 if side == 'ours' else addrs['sendto_orig'],
                   'conv': 'cdecl' if side == 'ours' else 'stdcall',
                   'nargs': 6, 'pop': 0 if side == 'ours' else 24,
                   'arg_masks': [None, None, None, None, 0, None],
                   'arg_dwords': {4: [0, 4]},
                   'rets': _SENDTO[setname]}

    if side == 'ours':
        # Plant the winsock dispatch table (all slots self-point; slots
        # +0x0C htons and +0x14 sendto are additionally hooked as code
        # stubs via the spec addrs above).
        m.uc.mem_write(addrs['gspy_ours'], p('<I', tbl))
        for k in _TBL_SLOTS:
            m.uc.mem_write(tbl + k, p('<I', tbl + k))
        m.add_stub(dict(fmt_spec, addr=addrs['fmt_ours']))
        m.add_stub(dict(getbuf_spec, addr=addrs['getbuf_ours']))
        m.add_stub(dict(dtor_spec, addr=addrs['dtor_ours']))
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    else:
        m.add_stub(dict(fmt_spec, addr=addrs['fmt_orig']))
        m.add_stub(dict(getbuf_spec, addr=addrs['getbuf_orig']))
        m.add_stub(dict(dtor_spec, addr=addrs['dtor_orig']))
    m.add_stub(htons_spec)
    m.add_stub(sendto_spec)
    return m


SETS = {
    'nullbuf': {'null': True},
    'sendfail': {'sfail': True},
    'ok': {},
    'tail545': {'rlen': 0x545},
    'fits': {'rlen': 0x56B},
    'sendfail-tail': {'sfail': True, 'rlen': 0x100},
    'wrap': {'qctr': 0xFFFFFFFF, 'qid': 0xFFFFFFFF},
    'zeroaddr': {'addr': 0, 'port': 0, 'rlen': 0x534},
}
