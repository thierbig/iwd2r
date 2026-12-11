"""0x43A5C0 CBaldurMessage::AnnounceAreaMapNote(CString sNote, WORD wX,
WORD wY, CString sCoords, UINT u1, UINT u2) -> BOOLEAN.

The SERVER half of the area-map-note pair (host -> clients): the sibling
0x436690 SendMovieRequestToServer is the client direction and bails when
hosting; THIS row has the OPPOSITE guard polarity and both sides agree on
it (proceed when chitin+0x1033 hosting != 0 -- exe `test cl,cl; je` at
0x43a605, ours `test al,al; je` at 0x67365b through the real leaf
accessor).  Both sides:

    if (!GetSessionOpen()) return FALSE;                    (chitin+0x1032)
    if (!GetSessionHosting()) return FALSE;                 (chitin+0x1033)
    len1 = sNote.GetLength(); len4 = sCoords.GetLength();   ([ptr-8] reads)
    total = (len1 & 0xff) + len4 + 0x11                     (exe)
          = len1 + len4 + 0x11                              (ours; see D1)
    buf = total > 0x4000 ? operator new(total) : STATICBUFFER;
    if (!buf) return FALSE;
    buf[0] = len1 & 0xff;
    memcpy(buf + 1, sNote.GetBuffer(len1), len1);
    buf[1+len1..+2] = wX;  buf[3+len1..+2] = wY;
    buf[5+len1..+4] = len4;
    memcpy(buf + 9 + len1, sCoords.GetBuffer(len4), len4);
    buf[9+len1+len4..+4] = u1;  buf[13+len1+len4..+4] = u2;
    sTempName = "";                          ("" literal 0x8C5CF8)
    SendSpecificMessage(sTempName, SEND_ALL_PLAYERS|SEND_GUARANTEED,
                        0x41, 0x61, buf, len1 + len4 + 0x11);
    if (buf != STATICBUFFER) delete buf;
    ~sTempName, ~sNote, ~sCoords, ~dead-local;  return TRUE.

Payload layout (cursor d = len1' = len1 & 0xff, equal to len1 at <= 255):
[flag len1&0xff][sNote len1' bytes][wX u16][wY u16][len4 u32][sCoords
len4 bytes][u1 u32][u2 u32]; dwSize = len1' + len4 + 0x11 == the alloc-gate
total (cross-checked on both sides).

KEPT DIVERGENCE D1 -- len1 byte mask: the exe masks len1 to a BYTE
everywhere (`and ebp,0xff` at 0x43a61f feeds the alloc gate, the copy
count, every payload offset and dwSize); ours uses the full dword len1
(0x673670 gate `lea eax,[ecx+0x11]; add eax,edi; cmp 0x4000` -- immediate
0x4000, exe reads ds:0x8ABE0C).  The two builds agree for every len1
<= 255 and diverge only at len1 >= 256 (exe wraps the note length, ours
does not).  EVERY fixture set keeps len1 <= 255 -- the divergence is
deliberately NOT exercised and NOT stepped around; it is a real
behavioral difference at pathological input (a >= 256-byte map note),
documented here and in the report per the 0x436690 alloc-gate precedent.

D2 -- exe GetBuffer#1 has NO len argument pushed (0x43a69a calls 0x7FCFFE
right after the three register pushes): the callee is thiscall ret-4, so
it eats the saved-ebp slot pushed at 0x43a693 as a phantom arg and the
frame self-heals (the subsequent `pop edi; pop esi` at 0x43a76f/0x43a770
still restore the right slots; after the call all [esp+X] offsets are
+4 vs pre-call, which is how ARG2/ARG3/ARG4 reads at 0x43a6bd/0x43a69f/
0x43a6d6 resolve).  Ours pushes the true len TWICE (memcpy-n pre-stage +
arg, 0x673a64-0x673a66) and pops it normally.  Both sides end at the same
esp, so the divergence is a stub-arg-only artifact: GetBuffer's stub
arg_masks mask index 1 on BOTH sides (exe phantom slot holds the saved
register, ours holds len1) while 'pop': 4 matches the real ABI on both.

D3 -- dtor delta: the exe inline-inits a dead local CString A from the
D-global 0x8C1758 (pure pointer copy, 0x43a5e2) and destructs it on every
path -> exe 4 dtors on success / 3 on bail, ours 3 / 2 (no such local).
All ~CString stubs are inline_ok HIDDEN on both sides (0x439FB0
precedent), so the count difference never reaches the recorded streams;
the dead D-global is asserted non-null live and never dereferenced.

D4 -- SSM name temp: exe operator=(LPCSTR "") 0x7FCC88 onto the dead ARG2
home; ours CString default ctor (ILT 0x4163bf -> real
??0CString@@QAE@XZ) onto the dead ARG3 home with ecx set at 0x6736e8 and
no call in between.  Both hidden inline_ok, neither home dereferenced,
SSM arg1 (the temp ptr) masked on both sides (exe's edx-lea temp vs ours'
ctor-eax ret -- different slots, same wire meaning).

D5 -- payload copy granularity: exe inline rep movsd/movsb from each
GetBuffer ret (REAL emulated writes, per-dword + tail byte); ours memcpy
through the vcruntime140 IAT thunk 0xBC34C5 (inline_ok 'copy' action,
single block).  Write-event granularity on the image lane differs ->
every reaching set lands EQUAL(state) (0x431CA0 / 0x436690 precedent).

Constants, asserted live in build() and COMPARED at the SSM call where
possible: type byte ds:0x84CF61 == 0x41 and subtype byte ds:0x84CF63 ==
0x61 (ours pushes immediates 0x41/0x61 at 0x67372b/0x673729; the exe's
subtype push carries garbage in edx's upper 24 bits -- 43a743 pushes edx
after only `mov dl,[0x84cf63]` -- so the subtype ARG is masked while its
SOURCE byte is asserted); flags = ds:0x85E660 | ds:0x85E664 (== 0|0x200)
vs ours ds:0xC5D068 | ds:0xC5D06C (?SEND_ALL_PLAYERS / ?SEND_GUARANTEED,
both asserted live) -> the flags ARG is compared (0x200 exact both
sides); type arg compared (exe `xor eax,eax; mov al` = exact dword);
dwSize compared (equal at len1 <= 255); alloc threshold ds:0x8ABE0C ==
0x4000 asserted; "" literal byte 0x8C5CF8 asserted zero.

operator new / delete are RECORDED both sides (the alloc arm is
reachable here, unlike 0x436690 where it was dead): exe new 0x7FC95B and
1-arg delete 0x7FC984 (caller `add esp,4`, cdecl); ours operator new[]
??_U@YAPAXI@Z (ILT 0x40c68a) and SIZED operator delete(void*,unsigned)
??3@YAXPAXI@Z called as (ptr, 1) (ILT 0x404bc4, `add esp,8`) -- 1 vs 2
stack args, both cdecl caller-cleans -> pop 0 on both, ours' second arg
masked.  The new SIZE arg and the deleted POINTER are COMPARED (identical
blobs both sides: same alloc order, new stubs ret the same heap blob).
'long' is the only set that reaches them; both bail arms and both
static-vs-heap delete guards agree on every set.

The wX/wY arg dwords are planted with garbage upper halves
(0xABCD1234/0x98765678): both sides read only the low WORD into the
payload, and the watched payload bytes prove it.

Image watch 'wxbuf' = the STATIC message buffer window, 32 bytes (max
watched payload 27): exe 0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA (asserted
== ours' compiled immediate 0xEDC3D8), zero-planted in build().  'long'
writes to the heap blob instead, so its static window stays zero on both
sides and its parity rides on the recorded new/SSM/delete stream (pinned
dwSize 0x4215, compared size/ptr args).

Sets: note (len1 4 / len4 6, static arm, full 27-byte payload watched) /
empty1 (len1 0) / empty4 (len4 0) / bound (gate total == 0x4000 EXACTLY:
exe `ja` not taken, ours `jbe` taken -> same static arm, boundary parity)
/ long (total 0x4215 -> new arm + delete arm both sides, unwatched heap)
/ closed (session closed) / nothost (hosting == 0 -- this row's guards
BAIL on zero, opposite the client-side sibling).

Expected verdicts: note / empty1 / empty4 / bound / long reach SSM
(D5 granularity) -> EQUAL(state); closed / nothost bail before any
buffer write -> EQUAL.
"""

CASE = {
    'name': 'CBaldurMessage_AnnounceAreaMapNote',
    'short': 'areanote',
    'exe': 0x43A5C0,
    'ours': ('map', '?AnnounceAreaMapNote@CBaldurMessage@@QAEEVCString@@GG0II@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 32}],
    'extra': {
        'gbuf_orig': 0x7FCFFE,
        'gbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ssm_orig': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        # exe-side inline_ok compiler shapes
        'eqstr_orig': 0x7FCC88,    # CString::operator=(LPCSTR) -- the "" name
        # ours-side inline_ok compiler shapes
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        # image constants: asserted live, never planted
        'ty_orig': 0x84CF61,        # MSG_SUBTYPE-ish type byte (0x41)
        'st_orig': 0x84CF63,        # subtype byte (0x61)
        'smbuf_orig': 0x8ABE0C,     # STATIC_MESSAGE_BUFFER_SIZE (0x4000)
        'sap_orig': 0x85E660,       # SEND_ALL_PLAYERS (0x100)
        'sga_orig': 0x85E664,       # SEND_GUARANTEED (0x200)
        'sap_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'empty_orig': 0x8C5CF8,     # the "" literal byte
        'deadg_orig': 0x8C1758,     # dead D-global the exe inline-inits from
        'chitin_orig': 0x8CF6D8,    # g_pChitin (ds: reads in both shapes)
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    s1 = inp['s1'].encode('ascii')
    s2 = inp['s2'].encode('ascii')
    assert len(s1) <= 255   # fixture stays inside the D1 byte-mask agreement

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical blob addresses.
    this = blk_alloc(CASE['this_size'])
    a1 = blk_alloc(4)        # CString sNote by value: object = data ptr
    wx = blk_alloc(4)
    wy = blk_alloc(4)
    a4 = blk_alloc(4)        # CString sCoords by value
    u1 = blk_alloc(4)
    u2 = blk_alloc(4)
    strb1 = blk_alloc(len(s1) + 0x20)   # fake CStringData + chars, sNote
    strb2 = blk_alloc(len(s2) + 0x20)   # fake CStringData + chars, sCoords
    chit = blk_alloc(0x1100)            # covers CNetwork embed at +0x952
    data1 = strb1 + 12
    data4 = strb2 + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', a1, 4, 'val'), ('wx', wx, 4, 'val'),
                 ('wy', wy, 4, 'val'), ('a4', a4, 4, 'val'),
                 ('u1', u1, 4, 'val'), ('u2', u2, 4, 'val')])
    # new-arm buffer ('long' requests 0x4215 from operator new) lives in its
    # own mem_map'ed region OUTSIDE the 32KB block area (which strb2's
    # ~0x4200 blob would overflow together with a heap blob -- precedent
    # c578ab0: build() may mem_map; an extra region reads back as 'other'
    # and is exempt from state comparison, right for an unwatched scratch
    # buffer).  Fresh unicorn pages are zero.
    heap = 0x13000000
    m.uc.mem_map(heap, 0x8000)

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1) == b'\x41'   # type 0x41
        assert m.uc.mem_read(addrs['st_orig'], 1) == b'\x61'   # subtype 0x61
        assert m.uc.mem_read(addrs['smbuf_orig'], 4) == \
            struct.pack('<I', 0x4000)   # STATIC_MESSAGE_BUFFER_SIZE
        assert m.uc.mem_read(addrs['sap_orig'], 4) == \
            struct.pack('<I', 0x100)    # SEND_ALL_PLAYERS
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)    # SEND_GUARANTEED
        assert m.uc.mem_read(addrs['empty_orig'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['deadg_orig'], 4) != b'\x00' * 4
    else:
        assert m.uc.mem_read(addrs['sap_ours'], 4) == \
            struct.pack('<I', 0x100)    # ours: same flag dword, ORed equal
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        assert addrs['staticbuf_ours'] == 0xEDC3D8   # ours' compiled immediate
        # ours reads the guards through real leaf accessors off cNetwork
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert net_rel == 0x952

    # -- plants ------------------------------------------------------------
    # CString ARG homes hold the OBJECT VALUE (data ptr); the fake
    # CStringData headers [ptr-8] = len feed both sides' real length reads.
    m.set_arg('a1', 0, struct.pack('<I', data1))
    m.set_arg('a4', 0, struct.pack('<I', data4))
    m.set_arg('wx', 0, struct.pack('<I', inp['wx']))
    m.set_arg('wy', 0, struct.pack('<I', inp['wy']))
    m.set_arg('u1', 0, struct.pack('<I', inp['u1']))
    m.set_arg('u2', 0, struct.pack('<I', inp['u2']))
    m.uc.mem_write(data1 - 8, struct.pack('<i', len(s1)))
    m.uc.mem_write(data1, s1)
    m.uc.mem_write(data4 - 8, struct.pack('<i', len(s2)))
    m.uc.mem_write(data4, s2)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, struct.pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, struct.pack('<B', inp['host']))
    # zero the watched static-buffer window on both sides BEFORE the run
    if side == 'orig':
        m.uc.mem_write(0x8D8FE4, b'\x00' * 32)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 32)

    # -- stubs -------------------------------------------------------------
    # D2: the exe's first GetBuffer push is a PHANTOM (saved-ebp slot) --
    # mask the len arg on BOTH sides; 'pop': 4 keeps both frames honest.
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['gbuf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'rets': [data1, data4]})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': addrs['ssm_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # receiver chitin+0x952, flags 0x200, type 0x41 (exe exact
                # dword), dwSize len1+len4+0x11 pinned; name temp ptr,
                # subtype dword (exe edx upper bits garbage -- byte
                # asserted live instead) and buffer ptr masked
                'arg_masks': [None, 0, None, None, 0, 0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                # alloc size compared (identical totals at len1 <= 255)
                'arg_masks': [None], 'default': {'ret': heap}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                # exe 1-arg delete vs ours sized (ptr, 1): both caller-
                # cleans; recorded call = pointer only on BOTH sides (the
                # size flag is compiler traffic, not source semantics --
                # c432a10 records delete[] at nargs 1 the same way)
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    # D3: all dtors hidden both sides (exe 4/3 vs ours 3/2 counts, dead
    # D-global local); D4: the SSM name-temp shapes hidden
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # vanilla inlines the payload copy (rep movsd + movsb); ours imports
        # memcpy through the vcruntime140 IAT (call -> jmp [slot])
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::operator=(LPCSTR)',
                    'kind': 'code', 'addr': addrs['eqstr_orig'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0], 'default': {'ret': 0},
                    'inline_ok': True})
    return m


W = dict(open=1, host=1, s1='NOTE', s2='COORDS',
         wx=0xABCD1234, wy=0x98765678, u1=0xA1B2C3D4, u2=0x5A5A5A5A)

SETS = {
    # reaching: full payload, dwSize = 4+6+0x11 = 27
    'note': dict(W),
    'empty1': dict(W, s1=''),            # len1 0, dwSize 0x17
    'empty4': dict(W, s2=''),            # len4 0, dwSize 0x15
    # alloc gate EXACTLY 0x4000: exe ja / ours jbe both take the static arm
    'bound': dict(W, s2='C' * 0x3FEB),
    # gate 0x4215 > 0x4000: new arm + delete arm both sides, heap (unwatched)
    'long': dict(W, s2='C' * 0x4200),
    # session-closed guard: no SSM, no write
    'closed': dict(W, open=0),
    # hosting == 0 BAILS this row (server half; opposite the client sibling)
    'nothost': dict(W, host=0),
}
