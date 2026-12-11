"""0x439A80 CBaldurMessage::AnnounceJournalUserEntry(CString, BYTE, INT,
LONG, DWORD) -> BOOLEAN.

MP journal-user-entry announce sender (ours src side: CMessage.cpp
AnnounceJournalUserEntry, evidence docs/evidence/439A80.md).  CString BY
VALUE + BYTE nCharacter + INT nChapter + LONG nTime + DWORD nIndex = five
stack dwords, `ret 0x14` both sides (thiscall, this in ECX only; the
4-byte CString object = its char* data pointer in the arg slot; the callee
destructs it).  Both sides:

    if not session open OR not hosting: (exe: bytes [g_pChitin+0x1032] /
                                          [g_pChitin+0x1033] inlined; ours:
                                          cNetwork.GetSessionOpen /
                                          cNetwork.GetSessionHosting --
                                          stubbed inline_ok, scripted to the
                                          planted flags; ours needs hosting
                                          == exactly 1, exe any non-zero --
                                          planted 1 both sides)
        destruct the by-value arg;      (exe ALSO destructs a dead
        return FALSE; (no send)          empty-CString local -- below)
    len    = [arg-8]  (CStringData::nDataLength, UNMASKED -- no & 0xFF
                        on this row, unlike SendMapWorldRevealArea);
    dwSize = len + 17;
    buf    = CreateBuffer(dwSize):      (exe: dwSize > STATICBUFFERSIZE
                                          0x4000 ? operator_new : the
                                          0x8D8FE4 static buffer; ours:
                                          STATICBUFFER unconditionally)
    buf[0..4)           = len (DWORD);
    buf[4..4+len)       = arg text;     (exe: GetBuffer(len) + rep
                                         movsd/movsb; ours: memcpy IAT)
    buf[4+len]          = nCharacter (BYTE);
    buf[5+len..9+len)   = nChapter (INT);
    buf[9+len..13+len)  = nTime (LONG);
    buf[13+len..17+len) = nIndex (DWORD);  payload = len + 17 bytes
    CNetwork::SendSpecificMessage("", 0x300, 106, 85, buf, dwSize);
    if buf != STATICBUFFER: delete buf;  (undriven -- below)
    destruct the temp ""; destruct the arg; return TRUE.

Shape divergences (exe-verified; no layout changes, values masked or
planted so the WIRE bytes are identical):
  - Dead D-local: the exe has an empty-CString local D it never uses,
    initialised inline as a bare pointer copy `mov [esp+8],[0x8C1758]`
    (no ctor call) and destructed on BOTH paths -- exe 3 dtors on the
    success path / 2 on the guard path vs ours 2 / 1 (ours has no such
    local).  Every exe call site uses the SAME dtor address (0x7FCC1A),
    so the dtor stub cannot be split per call: inline_ok on BOTH sides
    (still executes, hidden from both streams) -- the recorded streams
    become identical ([ctor, SSM] success / [] guards).
  - GetBuffer: the exe calls CString::GetBuffer(len) to get the copy
    source; ours' operator LPCTSTR is inlined (memcpy reads the arg
    slot directly).  GetBuffer stub inline_ok both sides -- scripted
    ret feeds the exe's rep movs; ours' never fires.
  - Buffer selection: ours has NO heap arm (writes length+data straight
    into STATICBUFFER) while the exe branches on dwSize >
    STATICBUFFERSIZE.  THIS row's length is unmasked so the exe heap arm
    (len > 0x3FEF) is genuinely reachable, but no driven set goes near
    it; both arms store/send/free identically, and ours' operator-new
    null bail falls into the same return-FALSE path as the exe's
    `test ebp,ebp` bail.  No new/delete stubs (c431ca0 / c436050
    "never reached" precedent).
  - Temp "" home: the exe constructs the temp ON the dead ARG1 home
    (lea ecx,[esp+0x2c] after `push 0x8c5cf8`), ours ON the dead
    nCharacter home via stale ecx -- two DIFFERENT stack slots, so the
    ctor receiver is masked; the slot VALUE is never read on either
    side (ours pushes the ctor's scripted ret as SSM arg1, exe pushes
    the lea'd temp -- SSM arg1 masked for the same reason, c436050
    pattern).
  - The ctor's literal argument: per-side RVAs of "" (exe 0x8C5CF8 vs
    ours 0xC434CB) -- masked (the exe-side literal asserted NUL live).
  - SSM buffer pointer: per-side static-buffer RVAs (0x8D8FE4 vs
    0xEDC3D8) -- masked; the payload BYTES compare through the watch.
  - Copy granularity: exe rep movsd/movsb vs ours one memcpy block --
    the copied BYTES are what the watch compares (c43dd20 precedent).
  - Guard: exe inlines both flag bytes; ours calls the two accessors
    (c4361d0 pattern) -- stubbed inline_ok ours-only, scripted to the
    planted flags.

Stub plan -- identical stub NAME per side so the recorded call streams
compare.  RECORDED (the semantic observables):
  CString::CString(const char*): the temp "" for the send (success path
    only); receiver and literal arg both masked (above); ret scripted 0.
  CNetwork::SendSpecificMessage(&s, flags, type, subtype, buf, dwSize):
    receiver chitin+0x952, flags 0x300, type 106, subtype 85 and dwSize
    compared -- the type/subtype compare IS the live verification of the
    exe's byte constants (0x84CF64 = 106 type, 0x84CF68 = 85 subtype,
    pushed arg3/arg4; ours pushes the immediates 0x6a / 0x55).
Inline_ok mechanical stubs (hidden from both streams):
  both sides: CString::GetBuffer (above), CString::~CString (dead
    D-local dtor-count divergence, above).
  ours-only: CNetwork::GetSessionOpen + CNetwork::GetSessionHosting
    (guard accessors, scripted to the planted flags) and the vcruntime140
    IAT memcpy (the text copy; exe inlines rep movsd/movsb; the copy
    lands in the watched window on both sides).
  exe-only: none.
Never reached (no stubs): both sides' operator new/delete heap arms.

Image watch 'wxbuf' (0x110 bytes): exe 0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA
(asserted to sit at ours' compiled immediate 0xEDC3D8).  Both windows
zero-planted in build() (ours' STATICBUFFER carries unrelated linker bytes
at rest).

Image constants (asserted live, never planted): exe SSM type byte
0x84CF64 = 106, subtype byte 0x84CF68 = 85, SEND_ALL_PLAYERS dword
0x85E660 = 0x100, SEND_GUARANTEED dword 0x85E664 = 0x200,
STATICBUFFERSIZE dword 0x8ABE0C = 0x4000, the empty literal at 0x8C5CF8
starts with NUL, and the dead D-local's source dword 0x8C1758 points at
a NUL byte (the "" it aliases); ours' SEND_ALL_PLAYERS / SEND_GUARANTEED
static members read at their map symbols and asserted to the same
protocol values.

Expected verdicts: every reaching set writes the watched window at
per-side RVAs with IDENTICAL bytes ({DWORD len; char text[len]; BYTE
char; INT chapter; LONG time; DWORD index}), and the recorded streams
reduce to [CString ctor, SendSpecificMessage]; the guard sets ('closed',
'not-host') do no image write at all and record nothing -> EQUAL.
Copy event granularity differs on the image lane (rep movsd/movsb vs
one memcpy block -- the copied BYTES are what the watch compares), so
the reaching sets land EQUAL(state) (c43dd20 precedent).
"""

import struct

EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_SSM_TYPE = 0x84CF64        # byte: 106 (0x6a MSG_TYPE_JOURNAL)
EXE_SSM_SUBTYPE = 0x84CF68     # byte: 85 (0x55 ANNOUNCE_USER_ENTRY)
EXE_SAP = 0x85E660             # dword: SEND_ALL_PLAYERS = 0x100
EXE_SGA = 0x85E664             # dword: SEND_GUARANTEED = 0x200
EXE_BUFSIZE = 0x8ABE0C         # dword: STATICBUFFERSIZE = 0x4000
EXE_STATICBUF = 0x8D8FE4       # STATICBUFFER
EXE_EMPTYSTR = 0x8C5CF8        # "" literal (ctor arg)
EXE_DGLOBAL = 0x8C1758         # the dead D-local's source pointer (-> "")
EXE_GETBUFFER = 0x7FCFFE
EXE_CTOR = 0x7FCC88
EXE_DTOR = 0x7FCC1A
EXE_SSM = 0x7A84F0

CASE = {
    'name': 'CBaldurMessage::AnnounceJournalUserEntry',
    'short': 'announce a journal user entry: open+hosting guard, '
             '{len, text, char, chapter, time, index} payload, all-players '
             'guaranteed send',
    'exe': 0x439A80,
    'ours': ('map',
             '?AnnounceJournalUserEntry@CBaldurMessage@@'
             'QAEEVCString@@EHHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [{'name': 'wxbuf', 'orig': EXE_STATICBUF,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getbuf_orig': EXE_GETBUFFER,
        'getbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ctor_orig': EXE_CTOR,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@'
                     'IEEPAXI@Z'),
        # ours-only mechanical calls (exe runs these inline / has none)
        'getsession_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gethost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        # image constants: asserted live, never planted
        'ty_orig': EXE_SSM_TYPE,
        'st_orig': EXE_SSM_SUBTYPE,
        'sap_orig': EXE_SAP,
        'sap_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': EXE_SGA,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'bufsize_orig': EXE_BUFSIZE,
        'emptystr_orig': EXE_EMPTYSTR,
        'dglobal_orig': EXE_DGLOBAL,
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
    },
}

W = dict(open=1, host=1, nlen=6, text=b'AR1000', nchar=5, nchap=2,
         ntime=3, nidx=0x2A)
SETS = {
    # happy path: session open + hosting, one journal user entry announced
    'announce': dict(W),
    # session closed: guard bails, destruct the arg, return FALSE
    'closed':   dict(W, open=0),
    # open but not hosting: the second guard byte, same bail
    'not-host': dict(W, host=0),
    # empty text: payload is the len dword 0 + the four tail fields
    'empty':    dict(W, nlen=0, text=b'', nchar=1, nchap=2, ntime=3,
                     nidx=4),
    # field extremes: char fills its byte, chapter/time/index full dwords,
    # all four tail values mutually distinct (proves each lands in its
    # own payload slot)
    'fields':   dict(W, nlen=4, text=b'abcd', nchar=0xFF, nchap=0x41424344,
                     ntime=0x51525354, nidx=0x61626364),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    nlen = inp['nlen']
    text = inp['text']

    BLK_PTR[0] = BLK_LO
    # identical allocation order both sides -> identical blob addresses.
    # Blobs are kept MINIMAL: every callee here is stubbed, so receiver
    # values (chitin+0x952, the arg slots) are only COMPARED, never
    # dereferenced -- the real reads are the two flag bytes at
    # chitin+0x1032 / +0x1033 and the CString length header at [data-8].
    this = blk_alloc(CASE['this_size'])
    b_name = blk_alloc(4)
    b_char = blk_alloc(4)
    b_chap = blk_alloc(4)
    b_time = blk_alloc(4)
    b_idx = blk_alloc(4)
    chit = blk_alloc(0x1100)     # g_pChitin slot value + the REAL reads of
                                 # the flag bytes at +0x1032 / +0x1033
    strblob = blk_alloc(0x300)   # CString data blob: header at -8/-12,
                                 # payload from +0x10
    strb_data = strblob + 0x10
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', b_name, 4, 'val'), ('nchar', b_char, 4, 'val'),
                 ('nchap', b_chap, 4, 'val'), ('ntime', b_time, 4, 'val'),
                 ('nidx', b_idx, 4, 'val')])

    # -- image constants (asserted, never planted; exe-verified literals:
    # type 106 = 0x6a, subtype 85 = 0x55, SEND_ALL_PLAYERS 0x100 |
    # SEND_GUARANTEED 0x200 = 0x300, STATICBUFFERSIZE 0x4000, "" literals)
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1)[0] == 106    # SSM arg3
        assert m.uc.mem_read(addrs['st_orig'], 1)[0] == 85     # SSM arg4
        assert m.uc.mem_read(addrs['sap_orig'], 4) == \
            struct.pack('<I', 0x100)                            # ALL_PLAYERS
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)                            # GUARANTEED
        assert m.uc.mem_read(addrs['bufsize_orig'], 4) == \
            struct.pack('<I', 0x4000)                           # alloc gate
        assert m.uc.mem_read(addrs['emptystr_orig'], 1)[0] == 0  # ""
        dptr = struct.unpack('<I', m.uc.mem_read(addrs['dglobal_orig'],
                                                 4))[0]
        assert m.uc.mem_read(dptr, 1)[0] == 0   # dead D-local's "" source
    else:
        assert m.uc.mem_read(addrs['sap_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        assert addrs['staticbuf_ours'] == 0xEDC3D8  # ours' compiled immediate

    # -- plants ------------------------------------------------------------
    m.set_arg('name', 0, struct.pack('<I', strb_data))  # by-value CString
    # BYTE nCharacter: only the LOW byte is read on both sides (exe
    # `mov al,[esp+0x28]` / ours `mov al,[ebp+0xc]`) -- plant high garbage
    # to prove it (identical dword both sides, so the stored byte compares)
    m.set_arg('nchar', 0, struct.pack('<I', 0xAB000000 | inp['nchar']))
    m.set_arg('nchap', 0, struct.pack('<I', inp['nchap']))
    m.set_arg('ntime', 0, struct.pack('<I', inp['ntime']))
    m.set_arg('nidx', 0, struct.pack('<I', inp['nidx']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))  # session open
    m.uc.mem_write(chit + 0x1033, bytes([inp['host']]))  # hosting
    # CString header: nAllocLength cosmetic, nDataLength READ inline both
    # sides (exe [ecx-8] / ours [eax-8])
    m.uc.mem_write(strblob + 4, struct.pack('<I', 0x1000))
    m.uc.mem_write(strblob + 8, struct.pack('<I', nlen))
    m.uc.mem_write(strb_data, text + b'\x00')
    # zero the watched static-buffer windows BEFORE the run (ours'
    # STATICBUFFER carries linker bytes at rest)
    if side == 'orig':
        m.uc.mem_write(EXE_STATICBUF, b'\x00' * 0x110)
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00' * 0x110)

    # -- stubs -------------------------------------------------------------
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'ours':
        # ours-only guard accessors -- the exe inlines the flag byte reads
        # at g_pChitin+0x1032/+0x1033 (c4361d0 GetObjectGame pattern);
        # scripted to the planted flags so the branches agree
        stub('CNetwork::GetSessionOpen', addrs['getsession_ours'],
             'thiscall', 0, 0, default={'ret': inp['open']}, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gethost_ours'],
             'thiscall', 0, 0, default={'ret': inp['host']}, inline_ok=True)
        # ours' copy goes through the vcruntime140 IAT; the exe inlines
        # rep movsd/movsb (c43dd20 pattern; the copy lands in the watched
        # window on both sides)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})

    # both sides, hidden: exe calls GetBuffer(len) for the copy source,
    # ours' LPCTSTR operator is inlined (scripted ret feeds the exe's
    # rep movs; ours' never fires)
    stub('CString::GetBuffer', addrs['getbuf_' + side], 'thiscall',
         1, 4, default={'ret': strb_data}, inline_ok=True)
    # both sides, hidden: the exe destructs an extra DEAD empty-CString
    # local on BOTH paths (3 dtors success / 2 guards) vs ours (2 / 1) --
    # every exe call site uses the same dtor address, so the streams can
    # only be reconciled by hiding the dtor; recorded streams stay
    # [ctor, SSM] success / [] guards
    stub('CString::~CString', addrs['dtor_' + side], 'thiscall',
         0, 0, default={'ret': 0}, inline_ok=True)

    # THE recorded call chain -- identical names both sides:
    # CString(const char*) -> SendSpecificMessage (success path only)
    stub('CString::CString(const char*)', addrs['ctor_' + side],
         'thiscall', 1, 4,
         arg_masks=[0, 0],                # receiver = a DEAD arg home on
                                          # both sides but a DIFFERENT one
                                          # (exe reuses the ARG1 home, ours
                                          # the nCharacter home); the ""
                                          # literal is a per-side RVA
                                          # (0x8C5CF8 vs 0xC434CB).  The
                                          # temp slot VALUE is never read
                                          # on either side -- ours pushes
                                          # this scripted ret as SSM arg1
                                          # while the exe pushes the lea'd
                                          # temp (SSM arg1 masked too)
         default={'ret': 0})
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side], 'thiscall',
         6, 24,
         arg_masks=[None, 0, None, None, None, 0, None],
         # receiver chitin+0x952, flags 0x300, type 106, subtype 85 and
         # dwSize compared (type/subtype = the live verification of the
         # exe's byte constants 0x84CF64 / 0x84CF68 vs ours' immediates
         # 0x6a / 0x55); &s masked (exe lea'd temp vs ours' push of the
         # ctor ret, above); buf ptr masked (per-side static RVAs
         # 0x8D8FE4 vs 0xEDC3D8 -- the PAYLOAD bytes compare through
         # the watch)
         default={'ret': 1})
    return m
