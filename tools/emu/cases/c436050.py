"""0x436050 CBaldurMessage::SendMapWorldRevealArea(CString) -> BOOLEAN.

The MP map-world reveal-area sender (callers 0x466030 RevealAreaOnMap at
0x4660EC and 0x699760 CScreenWorldMap::EngineActivated at 0x699C18; ours
src side: CMessage.cpp SendMapWorldRevealArea, evidence
docs/evidence/436050.md).  CString BY VALUE on both sides (ABI: the 4-byte
object = its char* data pointer lands in the arg slot; the callee
destructs it before returning; both sides `ret 4` -- the FIXME in the
evidence stays).  Both sides:

    if not session open:                (exe: byte [g_pChitin+0x1032]
                                          inline; ours:
                                          cNetwork.GetSessionOpen --
                                          c4361d0 pattern, stubbed
                                          inline_ok, same planted flag)
        destruct the arg; return FALSE; (no send)
    nLength = nDataLength & 0xFF;       (exe: and ebx,0xff of the full
                                          [CString-8] dword; ours: movzx
                                          of the low byte -- same value)
    dwSize   = nLength + 1;
    buf      = CreateBuffer(dwSize):    (exe: dwSize > STATICBUFFERSIZE
                                          0x4000 ? operator_new : the
                                          0x8D8FE4 static buffer; ours:
                                          STATICBUFFER unconditionally)
    buf[0]   = nLength;                 (payload = {BYTE length;
                                          char resref[length]})
    copy arg.GetBuffer(nLength)[0..nLength) to buf+1;
                                        (exe: rep movsd/movsb inline;
                                          ours: memcpy IAT thunk)
    CNetwork::SendSpecificMessage("", SEND_ALL_PLAYERS | SEND_GUARANTEED
                                   = 0x300, 109, 82, buf, dwSize);
    if buf != STATICBUFFER: delete buf; (never runs -- see below)
    destruct the temp "";
    destruct the arg; return TRUE.

Shape divergences (exe-verified; no layout changes, values masked or
planted so the WIRE bytes are identical):
  - Buffer selection: ours has NO heap arm (writes length+data straight
    into STATICBUFFER) while the exe branches on dwSize >
    STATICBUFFERSIZE.  The branch is UNREACHABLE BY ANY INPUT on the exe
    side: nLength = GetLength() & 0xFF caps dwSize at 256 < 0x4000, so
    the exe always takes the static arm too -- the two shapes are
    semantically identical and NEITHER side's allocator runs (the
    post-send `cmp ebp,0x8d8fe4` free and the ebp==0 null-check bail are
    on the same dead arm).  No operator new/delete stubs (c431ca0
    "never reached" precedent).
  - Guard: exe inlines the session flag byte read; ours calls the
    GetSessionOpen accessor (c4361d0 GetObjectGame pattern) -- stubbed
    inline_ok on ours only, scripted to the planted flag.
  - Temp "" CString for the send: the exe constructs it at a frame temp
    and pushes the temp's ADDRESS (lea) as SSM arg1; ours pushes the
    ctor's EAX return instead.  Arg masked; the temp slot VALUE is never
    read on either side, so the stub's scripted ret (0 both sides) is
    cosmetic.
  - The ctor's literal argument: exe 0x8C5CF8 vs ours 0xC434CB per-side
    RVAs of "" -- masked (the exe-side literal asserted NUL live).
  - SSM buffer pointer: per-side static-buffer RVAs (0x8D8FE4 vs
    0xEDC3D8) -- masked; the payload BYTES compare through the watch.
  - Copy granularity: exe rep movsd/movsb vs ours one memcpy block -- the
    copied BYTES are what the watch compares (c43dd20 precedent).

Stub plan -- identical stub NAME per side so the recorded call streams
compare.  RECORDED (the semantic observables):
  CString::GetBuffer(nLength): receiver = the by-value arg slot on both
    sides ('STACK*' after normalisation, compare); nLength compared;
    ret scripted = the planted CString data pointer (identical blob
    addresses -- identical allocation order).
  CString::CString(const char*): receiver = the per-side frame temp
    ('STACK*', compares); literal arg masked (above); ret scripted 0.
  CString::~CString: receiver 'STACK*' (temp then arg on the success
    path, arg only when closed -- the streams match).
  CNetwork::SendSpecificMessage(&s, flags, type, subtype, buf, dwSize):
    receiver chitin+0x952, flags 0x300, type 109, subtype 82 and dwSize
    compared; &s and buf masked (above).
Inline_ok mechanical stubs (hidden from both streams):
  ours-only: CNetwork::GetSessionOpen (guard accessor, scripted to the
    planted flag) and the vcruntime140 IAT memcpy (the resref copy; the
    exe inlines rep movsd/movsd, c43dd20 pattern; the copy lands in the
    watched window).
  exe-only: none.
Never reached (no stubs): both sides' operator new heap arm, the exe's
  null-check bail and post-send delete (all on the >0x4000 arm, above).

Image watch 'wxbuf' (0x110 bytes = max driven payload 256+1... 0x100):
exe 0x8D8FE4 vs ours ?STATICBUFFER@@3PAEA (asserted to sit at ours'
compiled immediate 0xEDC3D8).  Both windows zero-planted in build()
(ours' STATICBUFFER carries unrelated linker bytes at rest).

Image constants (asserted live, never planted): exe SSM type byte
0x84CF8B = 109 (0x6d MAPWORLD), subtype byte 0x84CF91 = 82 (0x52
REVEAL_AREA), SEND_ALL_PLAYERS dword 0x85E660 = 0x100, SEND_GUARANTEED
dword 0x85E664 = 0x200, STATICBUFFERSIZE dword 0x8ABE0C = 0x4000, the
empty literal at 0x8C5CF8 starts with NUL; ours' SEND_ALL_PLAYERS /
SEND_GUARANTEED static members read at their map symbols and asserted
to the same protocol values.

Expected verdicts: every reaching set writes the watched window at
per-side RVAs with IDENTICAL bytes (length byte + copied resref), and
the recorded streams reduce to [GetBuffer, ctor, SendSpecificMessage,
~CString, ~CString] (just [~CString] when the session is closed).
Copy event granularity differs on the image lane (rep movsd/movsb vs
one memcpy block -- the copied BYTES are what the watch compares), so
the reaching sets land EQUAL(state) (c43dd20 precedent); 'closed' does
no image write at all and lands EQUAL.
"""

import struct

EXE_G_CHITIN = 0x8CF6D8        # g_pChitin
EXE_SSM_TYPE = 0x84CF8B        # byte: 109 (0x6d MSG_TYPE_MAPWORLD)
EXE_SSM_SUBTYPE = 0x84CF91     # byte: 82 (0x52 REVEAL_AREA)
EXE_SAP = 0x85E660             # dword: SEND_ALL_PLAYERS = 0x100
EXE_SGA = 0x85E664             # dword: SEND_GUARANTEED = 0x200
EXE_BUFSIZE = 0x8ABE0C         # dword: STATICBUFFERSIZE = 0x4000
EXE_STATICBUF = 0x8D8FE4       # STATICBUFFER
EXE_EMPTYSTR = 0x8C5CF8        # "" literal (ctor arg)
EXE_GETBUFFER = 0x7FCFFE
EXE_CTOR = 0x7FCC88
EXE_DTOR = 0x7FCC1A
EXE_SSM = 0x7A84F0

CASE = {
    'name': 'CBaldurMessage::SendMapWorldRevealArea',
    'short': 'send map-world reveal area: session guard, length-prefixed '
             'resref payload, all-players guaranteed send',
    'exe': 0x436050,
    'ours': ('map', '?SendMapWorldRevealArea@CBaldurMessage@@QAEEVCString@@@Z'),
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
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        # ours-only mechanical calls (exe runs these inline / has none)
        'getsession_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        # image constants: asserted live, never planted
        'ty_orig': EXE_SSM_TYPE,
        'st_orig': EXE_SSM_SUBTYPE,
        'sap_orig': EXE_SAP,
        'sap_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'sga_orig': EXE_SGA,
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
    },
}

RES_PAT = bytes((i * 7 + 0x13) & 0xFF for i in range(0x140))

W = dict(open=1, nlen=6, text=b'AR1000')
SETS = {
    # happy path: session open, one resref revealed
    'reveal':      dict(W),
    # session closed: destruct the arg, return FALSE, no send
    'closed':      dict(W, open=0),
    # empty resref: payload is the bare length byte 0
    'empty':       dict(W, nlen=0, text=b''),
    # nDataLength 300 -> nLength 0x2C: drives the & 0xFF on both sides
    # (exe masks the full [CString-8] dword, ours movzx'es the low byte)
    'masked-long': dict(W, nlen=300, text=RES_PAT[:300]),
    # the & 0xFF boundary itself: nLength 255, dwSize 256
    'mask-max':    dict(W, nlen=255, text=RES_PAT[:255]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    nlen = inp['nlen'] & 0xFF
    text = inp['text']

    BLK_PTR[0] = BLK_LO
    # identical allocation order both sides -> identical blob addresses.
    # Blobs are kept MINIMAL: every callee here is stubbed, so receiver
    # values (chitin+0x952, the CString arg slot) are only COMPARED,
    # never dereferenced -- the only real reads are the session flag
    # byte at chitin+0x1032 (exe inlines it) and the CString length
    # header at [data-8].
    this = blk_alloc(CASE['this_size'])
    b_name = blk_alloc(4)
    chit = blk_alloc(0x1100)     # g_pChitin slot value + the REAL read of
                                 # the flag byte at +0x1032
    strblob = blk_alloc(0x300)   # CString data blob: header at -8/-12,
                                 # payload from +0x10 (>= 301 bytes left)
    strb_data = strblob + 0x10
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('name', b_name, 4, 'val')])

    # -- image constants (asserted, never planted; exe-verified literals:
    # type 109 = 0x6d, subtype 82 = 0x52, SEND_ALL_PLAYERS 0x100 |
    # SEND_GUARANTEED 0x200 = 0x300, STATICBUFFERSIZE 0x4000, "" literal)
    if side == 'orig':
        assert m.uc.mem_read(addrs['ty_orig'], 1)[0] == 109     # 0x6d
        assert m.uc.mem_read(addrs['st_orig'], 1)[0] == 82      # 0x52
        assert m.uc.mem_read(addrs['sap_orig'], 4) == \
            struct.pack('<I', 0x100)                            # ALL_PLAYERS
        assert m.uc.mem_read(addrs['sga_orig'], 4) == \
            struct.pack('<I', 0x200)                            # GUARANTEED
        assert m.uc.mem_read(EXE_BUFSIZE, 4) == \
            struct.pack('<I', 0x4000)                           # alloc gate
        assert m.uc.mem_read(EXE_EMPTYSTR, 1)[0] == 0           # ""
    else:
        assert m.uc.mem_read(addrs['sap_ours'], 4) == \
            struct.pack('<I', 0x100)
        assert m.uc.mem_read(addrs['sga_ours'], 4) == \
            struct.pack('<I', 0x200)
        assert addrs['staticbuf_ours'] == 0xEDC3D8  # ours' compiled immediate

    # -- plants ------------------------------------------------------------
    m.set_arg('name', 0, struct.pack('<I', strb_data))  # by-value CString
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, bytes([inp['open']]))  # session flag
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
        # ours-only guard accessor -- the exe inlines the flag byte read
        # at g_pChitin+0x1032 (c4361d0 GetObjectGame pattern); scripted
        # to the planted flag so the branches agree
        stub('CNetwork::GetSessionOpen', addrs['getsession_ours'],
             'thiscall', 0, 0, default={'ret': inp['open']}, inline_ok=True)
        # ours' resref copy goes through the vcruntime140 IAT; the exe
        # inlines rep movsd/movsb (c43dd20 pattern; the copy lands in
        # the watched window on both sides)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})

    # THE recorded call chain -- identical names both sides:
    # GetBuffer -> CString(const char*) -> SendSpecificMessage
    #   -> ~CString (temp) -> ~CString (arg);  just [~CString (arg)]
    # when the session is closed.
    # NB: machine nargs counts STACK args (thiscall raw = [ECX] + nargs
    # stack dwords) -- 1 for GetBuffer/ctor (ret 4), 0 for the dtor.
    stub('CString::GetBuffer', addrs['getbuf_' + side], 'thiscall',
         1, 4,
         arg_masks=[None, None],          # receiver = the by-value arg
                                          # slot, 'STACK*' both sides;
                                          # nLength compared
         default={'ret': strb_data})
    stub('CString::CString(const char*)', addrs['ctor_' + side],
         'thiscall', 1, 4,
         arg_masks=[None, 0],             # receiver = per-side frame temp
                                          # ('STACK*', compares); the ""
                                          # literal is a per-side RVA
                                          # (0x8C5CF8 vs 0xC434CB).  The
                                          # temp slot VALUE is never read
                                          # on either side, so the
                                          # scripted ret is cosmetic --
                                          # ours pushes this ret as SSM
                                          # arg1 while the exe pushes the
                                          # lea'd temp (arg masked there)
         default={'ret': 0})
    stub('CString::~CString', addrs['dtor_' + side], 'thiscall',
         0, 0,
         arg_masks=[None],                # receiver 'STACK*' both sides
         default={'ret': 0})
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side], 'thiscall',
         6, 24,
         arg_masks=[None, 0, None, None, None, 0, None],
         # receiver chitin+0x952, flags 0x300, type 109, subtype 82 and
         # dwSize compared; &s masked (exe lea'd frame temp vs ours' push
         # of the ctor ret, above); buf ptr masked (per-side static
         # RVAs 0x8D8FE4 vs 0xEDC3D8 -- the PAYLOAD bytes compare
         # through the watch)
         default={'ret': 1})
    return m
