r"""0x4D0F40 CGameSpy::sub_4D0F40(nAddress, nPort, pChallenge)
-- GameSpy \validate\ answer builder.

Copies the six key bytes that CChitin::GetGameSpyCode (virtual slot +0xF0
through g_pChitin) wrote into a local CString, runs the RC4 key schedule
(0x4D0520) and stream step (0x4D05A0) over the challenge, packs the two
groups of three encrypted bytes into four 6-bit characters each via the
base64 table helper (0x4D06D0), and appends "\validate\<8 chars>" (18
bytes: operator new[len+8] off temp2's nDataLength, GetBuffer + inline
rep movs copy, then the two base64 dword stores) to m_pResponse at
m_nResponseLength -- flushing through sub_4D0C70 first when the UNSIGNED
sum cursor+18 is at least 0x546 (`add eax,edx; cmp eax,0x546; jb`,
0x4D116B..0x4D1172; ours compared signed until 98bebe4d0), and always
flushing with the query id at the end.
Returns FALSE only when operator new fails (frees m_pResponse), TRUE
otherwise (pChallenge NULL takes the same flush tail immediately).

All the arithmetic (6-byte key copy, inline strlen, RC4, 3->4 packing,
base64 lookup, append bookkeeping) runs as REAL code on both sides over
planted blocks; the exe's RC4/base64 helpers (0x4d0520/0x4d05a0/0x4d06d0)
ignore their dead thiscall ECX and ours reconstructed them as static
helpers with the state on the stack, so no stub touches them.  g_pChitin
is planted on both sides (exe 0x8CF6D8 BSS, ours ?g_pChitin@@3PAVCChitin@@A)
pointing at a planted fake-chitin block whose self-referential vtable
fills every slot with the side's own GetGameSpyCode stub address
(c408720 vcall precedent; slot +0xF0 is the one executed).

Stub roster: GetGameSpyCode (thiscall; the Python action plants the key
CString data pointer into the sCode temp and records [chitin, 'sCode'])
is compared -- it is the virtual-call witness; sub_4D0C70 flush callee compared (K/G raw,
called 1x ok/edge533/noresp/newfail/nochal, 2x flush/edge534/signed; its
stub keeps the one thing the caller reads back -- m_nResponseLength := 0,
as the real one does at 0x4D0D6C -- via 'store_this'); operator new (exe 0x7FC95B
cdecl pop 0; ours ??_U@YAPAXI@Z -- new BYTE[]) compared with raw size
arg and per-set rets -> the control-flow driver (0x4D10DE / 0x611c89
jne).  GetBuffer (exe 0x7FCFFE, ours 0x903060) is a Python action that
records the temp's NAME, the nMin argument and the returned data
pointer; the ctor-PBD call (exe 0x7FCC88) records the temp's name and
the literal's CONTENT (it plants the "\validate\" header
nDataLength=10 read at exe 0x4D10BF / ours [eax-8]); the CString
destructor (exe 0x7FCC1A, ours 0x4258F1) is compared as [name] (the
sCode temp has no stubbed ctor: it is the unnamed 'STACK*' temp).
ours-only: the default CString ctor (exe inlines the shared-empty
pointer load; inline_ok), memcpy IAT thunk (Python action, compared
stores), and the /GS cookie check (keep_eax, c408720 precedent).
ours' operator delete is delete[] (??_V@YAXPAX@Z) vs the exe's scalar
0x7FC984 -- inline_ok.

m_pResponse's buffer is the first preseed_heap allocation: in the heap
region the bytes of the append are replayed into the compared end state.
A blk_alloc block is the 'other' region, which the end state never sees --
until 2026-12-29 the appended answer was not compared at all (a different
key on our side stayed EQUAL; now six sets DIFF).

Sets: ok (challenge 01..06, cursor 0 -> append 18 bytes, TRUE), flush
(cursor 0x540 so 0x540+18 >= 0x546 -> the extra sub_4D0C70 call before
the append), edge534 (0x534+18 == 0x546: flushes first; the compare is
`cmp eax,0x546 / jb`, unsigned, 0x4D116D), edge533 (0x545: no flush),
noresp (m_pResponse NULL with a challenge: 0x4D1160 skips the append and
the first flush, tail flush, TRUE), shortkey (code "AB": strlen 2, the
schedule divides by 2 at 0x4D0585, key bytes 2..5 unused), ff (challenge
FF FF FF 00 00 00), newfail (operator new -> NULL -> m_pResponse freed,
FALSE), nochal (pChallenge NULL -> straight to the tail flush, TRUE, no
virtual call and no new[]), signed (cursor 0x80000000: the unsigned sum
0x80000012 flushes, the stub's reset puts the append at 0 and the cursor
at 18; with the signed compare ours skipped the flush and wrote to
m_pResponse + 0x80000000: ERROR UC_ERR_WRITE_UNMAPPED before 98bebe4d0).

Third read (2026-12-29, found at the row of the twin 0x4D1220): the
roster used to mask GetBuffer's arguments and inline_ok the destructor,
and said so ("nMin=len exe vs 0 ours").  Both are FIXED:
  - GetBuffer's length argument: the exe pushes sValidate's nDataLength
    (mov ebx,[eax-8] 0x4D1120, push ebx 0x4D1123, call 0x7FCFFE
    0x4D1128); ours pushed 0 (GetBuffer()) -- ee2b118d6.
  - the sCode lifetime: the exe builds it at FUNCTION scope (mov
    [esp+0x20],eax 0x4D0F68, before test esi,esi 0x4D0F73) and destroys
    it in both exits, after sValidate on the failed-new return
    (0x4D1110) and after the tail flush (0x4D11F3); ours had it inside
    the if block: destroyed before the tail flush, never built without
    a challenge -- e9dc0e16b.
With this case's records every challenge set that reaches GetBuffer
DIFFed on its argument before the first fix, and 9 sets on the missing
destructor before the second.  One-sided changes of OURS side (each
restored): GetBuffer's recorded nMin + 1 -> 8 DIFF; the sCode
destructor not recorded -> 9 DIFF by name, the nochal set by the
unnamed temp; the sValidate destructor not recorded -> 9 DIFF.
10 sets EQUAL(layout), 36/37 blocks.

Not tested: 0x4D103F (zero fill for a third group: ebp is at most 5
there, dead in the exe); the bodies of GetGameSpyCode and sub_4D0C70
(stubbed both sides); the stack locals (RC4 state, XORed data) are not
part of the compared state, only the appended bytes are; a code shorter
than six is read as six bytes by the exe and padded with zeros by ours
(NOTE in the source); the flush stub only resets the length (the real
one also sends and zeroes the 0x578 bytes); no caller can produce a
cursor with the sign bit set (every append flushes at 0x546), the signed
set is exactness only.
"""

CASE = {
    'name': 'CGameSpy::sub_4D0F40',
    'short': 'GameSpyValidateAnswer',
    'exe': 0x4D0F40,
    'ours': 'CGameSpy::sub_4D0F40',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_hQuerySocket', 'm_nResponseLength', 'm_nQueryId',
                'm_nQueryCounter', 'm_pResponse'),
    'field_mapped': True,
    # no vptr_norm: this function stores no vtable pointer, and the zap would
    # zero a memcpy'd dword whose four ASCII bytes happen to fall inside our
    # image span ("ate\\" = 0x005C6574) -- the exe writes the same bytes with
    # a single-byte store for the last two, which the zap never touches
    'vptr_norm': False,
    'returns': 'u8',
    'extra': {
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ggc_ours': ('map', '?GetGameSpyCode@CChitin@@UAEXAAVCString@@@Z'),
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'getbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ctorpbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'flush_ours': ('map', '?sub_4D0C70@CGameSpy@@QAEEKG@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memcpy_ours': ('import', 'memcpy'),
        # exe VC6 CString helpers + CRT operator new/delete (pefile-confirmed)
        'gchitin_orig': 0x8CF6D8,   # g_pChitin (BSS, runtime-initialized)
        'ggc_orig': 0x4D1215,       # never-executed nop pad after ret 0xC
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        'getbuf_orig': 0x7FCFFE,
        'ctorpbd_orig': 0x7FCC88,
        'dtor_orig': 0x7FCC1A,
        'flush_orig': 0x4D0C70,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a_addr = blk_alloc(4)              # nAddress (ULONG)
    a_port = blk_alloc(4)              # nPort (u_short, pushed as dword)
    a_chal = blk_alloc(8)              # pChallenge bytes (or NULL via 'val')
    chitin = blk_alloc(0x2400)         # fake CChitin (exe walks +0x1900 in
    keycstr = blk_alloc(0x18)          #   dead ECX -- block covers it)
    valcstr = blk_alloc(0x20)
    newbuf = blk_alloc(0x20)           # operator new result
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
        ('pChallenge', a_chal, 8,
         'val' if inp.get('nochal') else 'ref'),
    ])
    # m_pResponse reply buffer, the first heap allocation so both sides get
    # the same address: in the heap region the bytes the append writes are
    # replayed into the compared end state (a blk_alloc block is the 'other'
    # region, which the end state never sees -- the appended answer was not
    # compared at all before)
    respbuf = m.preseed_heap(0x578, b'\xAA' * 0x578, 0)
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    keydata = keycstr + 12
    valdata = valcstr + 12
    m.uc.mem_write(a_addr, p('<I', 0x7F000001))
    m.uc.mem_write(a_port, p('<I', 0x1F90))
    # key CString: GetGameSpyCode's answer "IWDTST" + NUL; the bodies read
    # the bytes and nDataLength at [ptr-8] (ours bounds the copy by it).
    key = inp.get('key', b'IWDTST')     # GetGameSpyCode's answer
    m.uc.mem_write(keycstr, p('<III', 1, len(key), 8) + key + b'\x00')
    # "\validate\" CString planted by the ctor stubs; [ptr-8] = 10 drives
    # the new[] size (10+8 = 18) on both sides.
    m.uc.mem_write(valcstr, p('<III', 1, 10, 11) + b'\\validate\\\x00')
    if inp.get('nochal'):
        m.uc.mem_write(a_chal, b'\x00' * 8)   # dword read as pChallenge = NULL
    else:
        m.uc.mem_write(a_chal, inp.get('chal', bytes([1, 2, 3, 4, 5, 6])) + b'\x00\x00')
    m.uc.mem_write(newbuf, b'\xAA' * 0x20)     # scratch: copy overwrites it

    # g_pChitin -> fake chitin whose self-referential vtable fills every
    # slot with the side's own GetGameSpyCode stub address; the indirect
    # call [vtable+0xF0] (exe 0x4D0F93, ours 0x611b42) lands on it.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin, p('<64I', *([chitin] + [a('ggc')] * 63)))

    # receiver preseed: live offsets ours-side, exe literals verified
    # against src/CGameSpy.h in c4d0c70 (m_nResponseLength 0x16 /
    # m_pResponse 0x22, identical both sides)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CGameSpy')
        o_rlen = off['m_nResponseLength'][0]
        o_pres = off['m_pResponse'][0]
    else:
        o_rlen, o_pres = 0x16, 0x22
    m.uc.mem_write(this + o_rlen, p('<I', inp.get('rlen', 0x540 if inp.get('flush') else 0)))
    m.uc.mem_write(this + o_pres, p('<I', 0 if inp.get('noresp') else respbuf))

    # the CString temps are stack locals whose address differs per side: the
    # stubs record each temp under a NAME instead (lab: address -> name)
    lab = {}
    lits = {b'\\validate\\': (valdata, 'sValidate')}

    def _ggc(mm, raw):                 # raw = [chitin, &sCode]
        mm.uc.mem_write(raw[1], p('<I', keydata))
        lab[raw[1]] = 'sCode'
        return keydata, [mm._norm(raw[0]), 'sCode']

    def _ctorpbd(mm, raw):             # raw = [&temp, literal]
        lit = bytes(mm.uc.mem_read(raw[1], 12)).split(b'\0')[0]
        data, name = lits[lit]
        mm.uc.mem_write(raw[0], p('<I', data))
        lab[raw[0]] = name
        return raw[0], [name, 'cstr:' + lit.decode('latin-1')]

    def _getbuf(mm, raw):              # raw = [&temp, nMin]
        dptr = struct.unpack('<I', mm.uc.mem_read(raw[0], 4))[0]
        return dptr, [lab.get(raw[0], 'STACK*'), '0x%08x' % raw[1],
                      mm._norm(dptr)]

    def _dtor(mm, raw):                # raw = [&temp]
        return 0, [lab.get(raw[0], 'STACK*')]

    def _memcpy(mm, raw):              # raw = [dst, src, n] (ours' memcpy)
        dst, src, n = raw              # the exe inlines memcpy as an intrinsic
        data = bytes(mm.uc.mem_read(src, n)) if n else b''   # (rep movs dword,
        if n:                          # then rep movs byte for n & 3:
            mm.uc.mem_write(dst, data)   # 0x4D113C / 0x4D1147); ours calls the
            for i in range(0, n & ~3, 4):   # CRT.  The CRT body is not ours'
                mm._rec_write(dst + i, 4,          # code, so its stores are
                              int.from_bytes(data[i:i + 4], 'little'))   # recorded
            for i in range(n & ~3, n):     # the way the inlined copy stores
                mm._rec_write(dst + i, 1, data[i])   # them: bytes, order
        return dst, None               # against the other stores and the call
                                       # arguments stay compared.  (The built-in
                                       # 'copy' pads the last chunk to a dword
                                       # with zeros.)

    # compared stubs
    m.add_stub({'name': 'CChitin::GetGameSpyCode', 'kind': 'code',
                'addr': a('ggc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': _ggc})
    # the real flush (0x4D0D6C) sends the buffer, then sets m_nResponseLength
    # back to 0 -- the stub keeps that part: the caller re-reads the length
    # after the call (0x4D118B) to place the append
    m.add_stub({'name': 'CGameSpy::sub_4D0C70', 'kind': 'code',
                'addr': a('flush'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None],
                'action': 'store_this', 'stores': [(o_rlen, 4, 0)],
                'default': {'ret': 1}})
    m.add_stub({'name': 'op_new', 'kind': 'code',
                'addr': a('new'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None],             # size equal both sides
                'rets': [0] if inp.get('newfail') else [newbuf]})
    m.add_stub({'name': 'CString_GetBuffer', 'kind': 'code',
                'addr': a('getbuf'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': _getbuf})
    m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                'addr': a('ctorpbd'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': _ctorpbd})
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'action': _dtor})

    # inline_ok helpers -- decomposition differs, never compared
    m.add_stub({'name': 'op_delete', 'kind': 'code',
                'addr': a('del'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the shared-empty-ctor pointer load; ours calls the
        # real CString default ctor -- one-sided inline_ok
        m.add_stub({'name': 'CString_CtorDef', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': _memcpy})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True})
    return m


SETS = {
    'ok': {},
    'flush': {'flush': True},
    # 0x534 + 18 == 0x546: the unsigned `cmp eax,0x546 / jb` (0x4D116D) flushes first
    'edge534': {'rlen': 0x534},
    # 0x533 + 18 == 0x545: one less does not flush, the append ends at 0x545
    'edge533': {'rlen': 0x533},
    # m_pResponse == NULL with a challenge: 0x4D1160 je skips the append and
    # the first flush, the tail flush still runs
    'noresp': {'noresp': True},
    # a two-byte game code: strlen(key) = 2 (0x4D0FE2 loop stops at the NUL),
    # key bytes 2..5 are never used by the schedule (idiv by 2 at 0x4D0585)
    'shortkey': {'key': b'AB'},
    # challenge with the high bits set: the 3->4 split's shifts over 0xFF
    'ff': {'chal': bytes([0xFF, 0xFF, 0xFF, 0x00, 0x00, 0x00])},
    # the cursor with its sign bit set: the exe's compare is unsigned, so the
    # flush runs and the append lands at 0; a signed compare would skip the
    # flush and append at +0x80000000
    'signed': {'rlen': 0x80000000},
    'newfail': {'newfail': True},
    'nochal': {'nochal': True},
}
