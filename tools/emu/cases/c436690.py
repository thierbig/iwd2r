"""0x436690 CBaldurMessage::SendMovieRequestToServer(CResRef sResMovie)
-> BOOLEAN.

The MP movie-request builder (the client half of the movie-announce pair;
0x4369E0 AnnounceJournalEntryChange / 0x439A80 AnnounceJournalUserEntry are
the server-side siblings already ported).  Both sides:

    if (!g_pChitin->GetSessionOpen()) return FALSE;        (chitin+0x1032)
    if (g_pChitin->GetSessionHosting()) return FALSE;      (chitin+0x1033)
    sHostName = hp != -1 ? nameArray[hp] : "";             (stubbed shapes)
    if (sHostName == "") return FALSE;                     (compare)
    sResMovie.CopyToString(&sTemp);
    len = sTemp.GetLength();
    buf = (len & 0xff) + 1 > STATIC_MESSAGE_BUFFER_SIZE(0x4000)
          ? operator new : 0x8D8FE4;      (alloc gate dead at len <= 8)
    if (!buf) return FALSE;               (dead: static arm non-null)
    buf[0] = len & 0xff;
    memcpy(buf + 1, sTemp.GetBuffer(len), len);
    CNetwork::SendSpecificMessage(sHostName, SEND_GUARANTEED(0x200), 78,
                                  82, buf, len + 1);
    if (buf != 0x8D8FE4) delete buf;      (dead)
    2x ~CString;  return TRUE.

CResRef arrives BY VALUE (`ret 0x8`, two stack dwords): the fixture plants
two 4-byte arg blobs ('res0'/'res1' val-mode, pushed in reverse so the stack
holds the 8 raw resref bytes).  Neither side reads the stack copy -- the
receiver goes straight into stubbed CopyToString -- so both blobs exist to
keep the frame shape honest; receiver masked.

The c431ca0 idiom drives the string: recorded CopyToString stubs BOTH sides
write a fake CString data pointer through the out-param slot
(`default: {'writes': [(0, [data_ptr])], 'ret': 0}`), the fake header
[data_ptr-8] = len + chars at data_ptr (strb blob) feed the REAL length
read, alloc gate, flag byte, copy count and dwSize on both sides.

Compiler-shape divergences (all masked or inline_ok, none wire-visible):
- Host-name machinery: exe materializes BOTH locals by copying the dead
  D-global CString 0x8C1758's data pointer (real movs at 0x4366A8-0x4366BC,
  no ctor calls), then operator=(CString&) 0x7FCD07 / operator=(LPCSTR
  "") 0x7FCD57 on the hp branch; ours default-ctors its two locals (ILT
  0x4163bf, hidden) and calls CNetwork::GetHostPlayerName unconditionally.
  Every one of those shapes is stubbed inline_ok with no writes, so neither
  side's sHostName home is ever dereferenced and the hp branch choice is
  stream-invisible.
- The "" guard: exe CRT strcmp 0x7E7A54, ours compat
  ?CStringCompare@@YAHPBD0@Z 0x8FB370 -- both cdecl caller-cleans (pop 0),
  both inline_ok with ONE set-dependent scripted ret
  (`0 if inp['name'] == '' else 1`): the decision is proven observably by
  the branch it drives (bail vs SSM), not by stream entries.
- Guard polarity on hosting: exe bails only on ==1 (`cmp byte,1; je`),
  ours on ANY non-zero (`test al; jne`) -- identical at the planted 0/1;
  a non-0/1 hosting value is never planted.
- Dtor order: exe ~sResMovie then ~sHostName, ours reversed -- identical
  name/masked-arg entries, counts equal (2 on every path), invisible.
- Payload copy: exe inline rep movsd/movsb from GetBuffer's ret, ours
  memcpy through the vcruntime140 IAT thunk 0xBC34C5 (inline_ok 'copy'
  action performs the copy but stays out of the stream).  This is the ONLY
  compared divergence: write-event granularity on the image lane -> all
  reaching sets land EQUAL(state).
- GetBuffer is called on BOTH sides here (exe 0x7FCFFE, ours compat
  0x8FB810 via ILT 0x40652D), so it is a RECORDED stub both sides
  (this masked, len arg pinned, ret = data_ptr).  Ours pushes len twice
  (the first push pre-stages memcpy's n at [esp+0xC] under the call);
  nargs 1 reads only the true arg slot, so the double push is invisible.
- Alloc arm: exe masks the length to a BYTE in the gate
  ((len & 0xff) + 1 vs 0x8ABE0C, 0x436746), ours compares the full
  len + 1 (0x716A35) -- unreachable divergence at len <= 8; both static
  arms non-null, so both NULL-buffer bails and both delete arms are dead
  (no new/delete stubs).
- Constants: exe reads type/subtype live from bytes 0x84CF92/0x84CF93 and
  flags from dword 0x85E664; ours pushes immediates 0x4E/0x52 and reads
  ?SEND_GUARANTEED@CNetwork@@2HB (ds:0xC5D06C).  All asserted live in
  build(), and the flags dword is COMPARED at SSM arg1, so a wrong
  ours-side push target fails loudly.

Chitin blob (0x1100, ONE blob both sides, g_pChitin planted per side):
+0x1032 session-open byte, +0x1033 hosting byte, +0x10E0 m_nHostPlayer
dword.  Ours reads the guards through its REAL leaf accessors
(GetSessionOpen ILT 0x40F06A -> [cNetwork+0x6E0], GetSessionHosting ILT
0x418DC2 -> [cNetwork+0x6E1]; cNetwork embed at chitin+0x952 asserted from
the live PDB), the exe reads the same bytes inline.  The name-array entry
at chitin+0x1088+4*hp is NOT planted: it is only ever pushed as the
inline_ok operator= argument, never read.

Image watch 'wxbuf' (16 bytes = max payload 9): exe 0x8D8FE4 vs ours
?STATICBUFFER@@3PAEA (asserted == ours' compiled immediate 0xEDC3D8), both
windows zero-planted in build().

Masks: CopyToString receiver (exe ARG1 slot vs ours ebp+0x8 -- same wire
bytes, per-side frame) and out-param, GetBuffer this, SSM name pointer
(per-side frame) and buffer pointer (per-side image RVA).  Pinned: SSM
receiver (chitin+0x952 both sides -- same blob address), SEND_GUARANTEED
0x200, type 78, subtype 82, dwSize len+1, GetBuffer's len arg, the fake
CString length, and every wire byte in the watched window.

Never reached (no stubs): operator new 0x7FC95B / delete 0x7FC984 and
ours' ILT'd new/delete (alloc gate needs > 0x4000, dead at len <= 8),
both NULL-buffer bail arms, ours' /GS security check (real cmp-only code
over the intact cookie, c42adf0 lesson).

Expected verdicts: movie / short / len8 reach SSM and write the watched
window at per-side RVAs (copy granularity differs: exe rep-movsd/movsb
per-dword + tail-byte vs ours' single memcpy block) -> EQUAL(state);
closed / hosting / empty bail before any buffer write -> EQUAL.
"""

CASE = {
    'name': 'CBaldurMessage_SendMovieRequestToServer',
    'short': 'moviereq',
    'exe': 0x436690,
    'ours': ('map', '?SendMovieRequestToServer@CBaldurMessage@@QAEEVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 16}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cts_orig': 0x78A9F0,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'gbuf_orig': 0x7FCFFE,
        'gbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-side inline_ok compiler shapes
        'eqcstr_orig': 0x7FCD07,   # CString::operator=(CString const&)
        'eqstr_orig': 0x7FCD57,    # CString::operator=(LPCSTR)
        'strcmp_orig': 0x7E7A54,   # CRT strcmp (the "" guard)
        # ours-side inline_ok compiler shapes
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'ghpn_ours': ('map', '?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z'),
        'cmpstr_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF92,        # MSG_TYPE_MOVIE (78)
        'st_orig': 0x84CF93,        # MSG_SUBTYPE_MOVIE_REQUEST (82)
        'smbuf_orig': 0x8ABE0C,     # STATIC_MESSAGE_BUFFER_SIZE (0x4000)
        'sga_orig': 0x85E664,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'empty_orig': 0x8C5CF8,     # the "" literal byte
        'deadg_orig': 0x8C1758,     # dead D-global the exe inline-inits from
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    res_bytes = inp['res'].encode('ascii')
    assert 1 <= len(res_bytes) <= 8   # CResRef capacity

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical blob addresses.
    this = blk_alloc(CASE['this_size'])
    r0 = blk_alloc(4)        # CResRef by value, low dword
    r1 = blk_alloc(4)        # CResRef by value, high dword
    strb = blk_alloc(0x20)   # fake CStringData + chars
    chit = blk_alloc(0x1100)  # covers CNetwork embed at chitin+0x952
    data_ptr = strb + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('res0', r0, 4, 'val'), ('res1', r1, 4, 'val')])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x4e'   # type 78
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x52'   # subtype 82
        assert m.uc.mem_read(addrs['smbuf_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATIC_MESSAGE_BUFFER_SIZE
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
        assert m.uc.mem_read(addrs['empty_orig'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['deadg_orig'], 4) != b'\x00' * 4
    else:
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        assert addrs['staticbuf_ours'] == 0xEDC3D8   # ours' compiled immediates
        # ours reads the guards through real leaf accessors off cNetwork
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952

    # -- plants ------------------------------------------------------------
    m.set_arg('res0', 0, res_bytes[:4].ljust(4, b'\0'))
    m.set_arg('res1', 0, res_bytes[4:].ljust(4, b'\0'))
    # fake CStringData: [ptr-8] = length (GetLength reads), chars at ptr
    m.uc.mem_write(data_ptr - 8, struct.pack('<i', len(res_bytes)))
    m.uc.mem_write(data_ptr, res_bytes)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
    m.uc.mem_write(chit + 0x10E0, struct.pack('<i', inp['hp']))
    # zero the watched static-buffer windows on both sides BEFORE the run
    if side == 'orig':
        m.uc.mem_write(0x8D8FE4, b'\x00' * 16)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 16)

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['cts_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # receiver: the by-value ARG1 home (per-side frame); the
                # out-param write feeds both sides' real length reads
                'arg_masks': [0, 0],
                'default': {'writes': [(0, [data_ptr])], 'ret': 0}})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['gbuf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # this per-side frame; the len arg pins the copy count
                # (ours pushes len twice -- memcpy's n pre-staged under the
                # call -- nargs 1 never reads the second slot)
                'arg_masks': [0, None],
                'rets': [data_ptr]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, SEND_GUARANTEED, type 78, subtype
                # 82, dwSize len+1 pinned; name temp ptr + buffer ptr masked
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    # the "" guard: exe CRT strcmp vs ours compat CStringCompare -- both
    # cdecl caller-cleans, one set-dependent scripted ret drives the branch
    cmp_addr = addrs['strcmp_orig'] if side == 'orig' else addrs['cmpstr_ours']
    m.add_stub({'name': 'CompareHostName', 'kind': 'code', 'addr': cmp_addr,
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_masks': [0, 0],
                'default': {'ret': 0 if inp['name'] == '' else 1},
                'inline_ok': True})
    if side == 'ours':
        # ours default-ctors its 2 locals and fills sHostName through
        # GetHostPlayerName -- shapes the exe does not have (its locals are
        # inline movs from the dead D-global).  Hidden, no writes: neither
        # side's sHostName home is ever dereferenced.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetHostPlayerName', 'kind': 'code',
                    'addr': addrs['ghpn_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # vanilla inlines the payload copy (rep movsd + movsb); ours imports
        # memcpy through the vcruntime140 IAT (call -> jmp [slot])
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    else:
        # the exe's host-name assignment pair (hp branch) is compiler shape
        # ours does not have -- hidden, no writes, branch-invisible
        m.add_stub({'name': 'CString::operator=(CString const&)',
                    'kind': 'code', 'addr': addrs['eqcstr_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::operator=(LPCSTR)',
                    'kind': 'code', 'addr': addrs['eqstr_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'default': {'ret': 0},
                    'inline_ok': True})
    return m


W = dict(open=1, host=0, hp=0, name='HOSTNAME', res='AR1000')

SETS = {
    # reaching: dwSize len+1, full payload copy into the watched window
    'movie': dict(W),                     # len 6, dwSize 7
    'short': dict(W, res='AR1'),          # len 3, movsb-only tail
    'len8': dict(W, res='AAAAAAAA'),      # len 8, exact movsd pair, dwSize 9
    # session-closed guard: no name machinery, no SSM, no write
    'closed': dict(W, open=0),
    # already-hosting guard (exe ==1 bail, ours any-non-zero)
    'hosting': dict(W, host=1),
    # empty host name: hp=-1 (exe operator=("") arm), compare ret 0 -> bail
    'empty': dict(W, hp=-1, name=''),
}
