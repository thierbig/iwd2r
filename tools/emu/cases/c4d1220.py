r"""0x4D1220 CGameSpy::sub_4D1220(nAddress, nPort, pChallenge)
-- GameSpy \validate\ + \final\ datagram builder.

Runs the same key/RC4/base64 pipeline as sub_4D0F40 (six key bytes from
CChitin::GetGameSpyCode virtual slot +0xF0 through g_pChitin, RC4 KSA
0x4D0520 + stream step 0x4D05A0 over the challenge, 3->4 packing via
0x4D0680 and the base64 table helper 0x4D06D0), then builds TWO datagram
buffers and appends both to m_pResponse:

  phase 1 (pChallenge != NULL): CString sValidate = "\validate\" (exe
    literal 0x8AB8A8), alloc 18 bytes (nDataLength 10 + 8), GetBuffer(10)
    0x4D13DE, copy the literal, store the 8 packed chars as two dwords at
    +10 (0x4D140E); flush when cursor+18 >= 0x546 UNSIGNED (0x4D141F cmp /
    0x4D1424 jb); append 18 bytes; delete.
  phase 2: CString sFinal = "\final\" (0x8AB8B4), new(7) 0x4D149C,
    GetBuffer(7) 0x4D14F2, copy 7 bytes; flush when cursor+7 >= 0x546
    UNSIGNED (0x4D151D / 0x4D1522); append 7 bytes; delete.
  tail: one unconditional sub_4D0C70 flush 0x4D157C (nPort pushed then
    nAddress), then the two destructors 0x4D158D (sFinal) and 0x4D15A1
    (sCode), then TRUE.  sCode is constructed at FUNCTION scope (0x4D124A,
    before `test esi,esi` 0x4D1255) and destroyed in all three exits
    (0x4D13B3 / 0x4D14D6 / 0x4D15A1).  operator new failure in either
    phase frees m_pResponse and returns FALSE; pChallenge NULL skips
    phase 1 entirely (straight into the phase-2 ctor at 0x4D147A) and
    still ends TRUE via the tail flush.

All arithmetic is real code on both sides over planted blocks; the
exe's helpers ignore their dead thiscall ECX and ours reconstructed them
as statics, so no stub touches RC4/base64 (the appended bytes are
compared, see the reply buffer below).  g_pChitin is planted both sides
(exe 0x8CF6D8 BSS, ours ?g_pChitin@@3PAVCChitin@@A) onto a fake chitin
whose self-referential vtable fills every slot with the side's own
GetGameSpyCode stub (c408720 recipe; slot +0xF0 executed).  Both sides
build SEH frames (fs:[0] writes land in the fixture's TIB).

The reply buffer is a HEAP allocation (preseed_heap, 0x578 bytes of 0xAA)
and m_pResponse points at it, so every byte this function appends --
"\validate\" + the 8 encoded chars + "\final\" -- is part of the compared
final state on both sides (exe: inlined rep movs; ours: CRT memcpy, its
stores recorded like the inlined copy -- see _memcpy).  The buffer the
function had before (blk_alloc, 'other' region) is compared only through
the write sequence, which is right for newfail: it is freed unread.

Stub roster.  GetGameSpyCode (Python action: plants the key CString data
pointer into the sCode temp and records [chitin, 'sCode'] -- compared;
the temp's address itself is a per-side local).  sub_4D0C70 flush callee
compared (K/G raw args) and, like the real 0x4D0D6C, sets m_nResponseLength
back to 0.  operator new (exe 0x7FC95B, ours ??_U@YAPAXI@Z) compared with
the raw size arg and per-set rets -> the control-flow driver (0x4D1390 /
0x4D14A6 jne).  GetBuffer (exe 0x7FCFFE, ours 0x903060) is a Python
action: records the temp's NAME, the nMin argument and the returned data
pointer, so the exe's nMin=len (0x4D13D5 / 0x4D14E9) against ours' nMin
is compared, and the data pointer still differs per call site.  The two
CString ctor-from-literal calls (exe 0x7FCC88) record the temp's name and
the literal's CONTENT; the CString destructor (exe 0x7FCC1A, ours 0x4258F1)
is compared as [name] -- the exe's three temps keep their names, so the
ORDER of the destructors against the flush and against each other is
compared.  ours-only: default CString ctor (exe inlines the shared-empty
load; inline_ok), memcpy IAT thunk (Python action, compared stores), /GS
cookie check (keep_eax); ours' operator delete is delete[]
(??_V@YAXPAX@Z) vs the exe's scalar -- inline_ok.

Second read (whole listing 0x4D1220-0x4D15C0 against src/CGameSpy.cpp:422
and our listing 0x64AB20): the old case was EQUAL on four sets and hid
three differences and two defects of its own:
  - op_new had rets [newbuf] of length ONE, which exhausts to 0: the
    second new (phase 2) returned NULL, so 'ok' and 'flush' never reached
    the ok path (they returned 0 with no flush call at all, against the
    note's "TRUE" / "3 calls").  rets now [newbuf, newbuf], and the
    phase-2 failure is its own set (newfail2).
  - the reply buffer was a blk_alloc block ('other' region: written but
    never compared), so the appended answer was never looked at.
  - the note described phase 2 as 18 bytes with the phase-1 threshold;
    the exe allocates new(7), appends 7 and compares cursor+7.
  FIXED (src): unsigned flush compares 0x4D1424 / 0x4D1522 `jb` against
  our signed `jl` (0x64AD2A / 0x64ADF2) -- set 'signed' (cursor
  0x80000000: exe flushes and appends at offset 0; ours without the fix
  skipped the flush and wrote to m_pResponse + 0x80000000 = ERROR);
  GetBuffer's length argument (exe pushes the length, ours pushed 0) --
  every set with a challenge; the sCode lifetime (exe: function scope,
  destroyed after sFinal; ours: destroyed before phase 2, never
  constructed without a challenge) -- every set with a challenge and the
  nochal sets.

Deliberate difference kept: ours pads the key with zeros when the game
code is shorter than six bytes (i < sCode.GetLength()); the exe reads
six bytes unconditionally (0x4D129B), past the terminator.  strlen stops
at the NUL either way -- sets shortkey.

Sets: ok (challenge 01..06, cursor 0 -> both appends, tail flush, TRUE),
flush (cursor 0x540 -> flush before the first append; the flush resets
the cursor, so 0x53F + 7 stays below the limit: 2 flush calls), edge52d
(0x53F after phase 1, +7 == 0x546: flush before the second append),
edge52c (+7 == 0x545: no flush before the tail), edge534 / edge533
(cursor + 18 on either side of 0x546), signed (cursor 0x80000000), noresp
(m_pResponse NULL with a challenge: no append, only the tail flush),
nochal (pChallenge NULL -> phase 2 only, tail flush, TRUE), shortkey,
ff, newfail (first new -> NULL -> m_pResponse freed, FALSE, no flush),
newfail2 (second new -> NULL), nochal-flush / nochal-edge / nochal-newfail.
16 sets EQUAL(layout), 14/15 blocks: 0x4D1321 (zero-fill of the inlined
3->4 packer's input, `cmp ebx,6 / jge` 0x4D1313 / 0x4D1316 with ebx <= 3)
is dead code in the exe.

What the sets see (one-sided changes of OURS side only, each restored):
a changed last byte of a copy -> 13 DIFF (the 3 without a copy into a
live buffer stay EQUAL); a flush that leaves the cursor at 0x540 -> 13
DIFF (the 3 sets without a flush call stay EQUAL); GetBuffer's recorded
nMin + 1 -> 14 DIFF; the sCode destructor recorded as sFinal -> 12 DIFF
(the 4 nochal sets construct no sCode).
"""

CASE = {
    'name': 'CGameSpy::sub_4D1220',
    'short': 'GameSpyValidateFinal',
    'exe': 0x4D1220,
    'ours': 'CGameSpy::sub_4D1220',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_hQuerySocket', 'm_nResponseLength', 'm_nQueryId',
                'm_nQueryCounter', 'm_pResponse'),
    'field_mapped': True,
    # no vptr_norm: this function stores no vtable pointer, and the zap would
    # zero a memcpy'd dword whose four ASCII bytes happen to fall inside our
    # image span ("al\\"\0 = 0x005C6C61, set ok) -- the exe writes the same
    # bytes with single-byte stores, which the zap never touches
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
    fincstr = blk_alloc(0x18)
    newbuf = blk_alloc(0x20)           # operator new result (both phases:
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
        ('pChallenge', a_chal, 8,
         'val' if inp.get('nochal') else 'ref'),
    ])
    # m_pResponse: a HEAP allocation, so the appended answer is compared
    respbuf = m.preseed_heap(0x578, b'\xAA' * 0x578, 0)
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    key = inp.get('key', b'IWDTST')
    chal = inp.get('chal', bytes([1, 2, 3, 4, 5, 6]))
    keydata = keycstr + 12
    valdata = valcstr + 12
    findata = fincstr + 12
    m.uc.mem_write(a_addr, p('<I', 0x7F000001))
    m.uc.mem_write(a_port, p('<I', 0x1F90))
    # key CString: GetGameSpyCode's answer + NUL; the bodies read the bytes
    # and nDataLength at [ptr-8].
    m.uc.mem_write(keycstr, p('<III', 1, len(key), 8) + key + b'\x00')
    # the two literal CStrings the ctor stubs plant; [ptr-8] = nDataLength
    # drives each new[] size (10+8 = 18 phase 1, 7 phase 2) on both sides.
    m.uc.mem_write(valcstr, p('<III', 1, 10, 11) + b'\\validate\\\x00')
    m.uc.mem_write(fincstr, p('<III', 1, 7, 8) + b'\\final\\\x00')
    if inp.get('nochal'):
        m.uc.mem_write(a_chal, b'\x00' * 8)   # dword read as pChallenge = NULL
    else:
        m.uc.mem_write(a_chal, bytes(chal).ljust(8, b'\x00'))
    m.uc.mem_write(newbuf, b'\xAA' * 0x20)     # scratch: copy overwrites it

    # g_pChitin -> fake chitin whose self-referential vtable fills every
    # slot with the side's own GetGameSpyCode stub address; the indirect
    # call [vtable+0xF0] (exe 0x4D1275, ours 0x611EA2) lands on it.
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
    m.uc.mem_write(this + o_rlen, p('<I', inp.get('rlen', 0)))
    m.uc.mem_write(this + o_pres, p('<I', 0 if inp.get('noresp') else respbuf))

    # names of the three CString stack temps; a temp's address is a
    # per-side local, so the call records carry the NAME instead
    lab = {}
    lits = {b'\\validate\\': (valdata, 'sValidate'),
            b'\\final\\': (findata, 'sFinal')}

    def _ggc(mm, raw):                # raw = [chitin, &sCode]
        mm.uc.mem_write(raw[1], p('<I', keydata))
        lab[raw[1]] = 'sCode'
        return keydata, [mm._norm(raw[0]), 'sCode']

    def _ctorpbd(mm, raw):            # raw = [&temp, literal]
        lit = bytes(mm.uc.mem_read(raw[1], 12)).split(b'\0')[0]
        data, name = lits[lit]
        mm.uc.mem_write(raw[0], p('<I', data))
        lab[raw[0]] = name
        return raw[0], [name, 'cstr:' + lit.decode('latin-1')]

    def _getbuf(mm, raw):             # raw = [&temp, nMin]
        dptr = struct.unpack('<I', mm.uc.mem_read(raw[0], 4))[0]
        return dptr, [lab.get(raw[0], 'STACK*'),
                      '0x%08x' % raw[1], mm._norm(dptr)]

    def _dtor(mm, raw):               # raw = [&temp]
        return 0, [lab.get(raw[0], 'STACK*')]

    def _memcpy(mm, raw):             # raw = [dst, src, n] (ours' memcpy)
        dst, src, n = raw             # the exe inlines memcpy as an intrinsic
        data = bytes(mm.uc.mem_read(src, n)) if n else b''   # (rep movs dword,
        if n:                         # then rep movs byte for n & 3:
            mm.uc.mem_write(dst, data)   # 0x4D13F0 / 0x4D13FB); ours calls
            for i in range(0, n & ~3, 4):   # the CRT.  The CRT body is not
                mm._rec_write(dst + i, 4,          # ours' code, so its stores
                              int.from_bytes(data[i:i + 4], 'little'))   # are
            for i in range(n & ~3, n):     # recorded the way the inlined copy
                mm._rec_write(dst + i, 1, data[i])   # stores them.  Bytes,
        return dst, None              # order against the other stores and the
                                      # call arguments stay compared.  (The
                                      # built-in 'copy' pads the last chunk to a
                                      # dword with zeros; the replay would
                                      # zero bytes the copy never touches.)


    # compared stubs
    m.add_stub({'name': 'CChitin::GetGameSpyCode', 'kind': 'code',
                'addr': a('ggc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': _ggc})
    m.add_stub({'name': 'CGameSpy::sub_4D0C70', 'kind': 'code',
                'addr': a('flush'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None],
                'action': 'store_this', 'stores': [(o_rlen, 4, 0)],
                'default': {'ret': 1}})
    m.add_stub({'name': 'op_new', 'kind': 'code',
                'addr': a('new'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None],             # size equal both sides
                'rets': [0] if inp.get('newfail') else
                        ([newbuf, 0] if inp.get('newfail2') else [newbuf, newbuf])})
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
    'flush': {'rlen': 0x540},
    'edge52d': {'rlen': 0x52D},
    'edge52c': {'rlen': 0x52C},
    'edge534': {'rlen': 0x534},
    'edge533': {'rlen': 0x533},
    'signed': {'rlen': 0x80000000},
    'noresp': {'noresp': True},
    'nochal': {'nochal': True},
    'shortkey': {'key': b'AB'},
    'ff': {'chal': bytes([0xFF, 0xFF, 0xFF, 0, 0, 0])},
    'newfail': {'newfail': True},
    'newfail2': {'newfail2': True},
    'nochal-flush': {'nochal': True, 'rlen': 0x540},
    'nochal-edge': {'nochal': True, 'rlen': 0x53F},
    'nochal-newfail': {'nochal': True, 'newfail': True},
}
