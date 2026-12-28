r"""0x4D15D0 CGameSpy::sub_4D15D0(nAddress, nPort, pData, nLength)
-- GameSpy query dispatcher: parses \secure\ \basic\ \info\ \rules\
\players\ \status\ \echo\ keys out of the datagram and assembles the
master-server reply in m_pResponse.

Per key block: CString key temp (exe ctor 0x7FCC88 over a frame temp,
three leftover pushes become sub_4D0DA0's sKey/&ppValue/&pValueLength
slots), sub_4D0DA0 (0x4D0DA0, thiscall pop 20) extracts the value;
on success:
  secure: m_nResponseLength = 0, pSecure = new BYTE[6], 6-byte copy,
    delete value.
  basic:  g_pChitin->GetGameSpyResponse(0, ...) (virtual [vtable+0x8C]);
    on success append (flush when cursor+len >= 0x546 via sub_4D0C70,
    0x4D0C70 pop 8), delete returned buffer; then delete value.
  info/rules/players: guarded sub_4D0F40 (0x4D0F40 pop 12, only when
    m_nResponseLength != 0) then GetGameSpyResponse(1/2/3), append,
    delete, delete value.
  status: guarded sub_4D0F40 + fan-out of GetGameSpyResponse 0,1,2,3
    with guarded sub_4D0F40 between each append, then delete value.
  echo:   guarded sub_4D0F40; "\echo\" temp (0x8AB8BC; both sides read
    its length from the [ptr-8] CString header); if value len < 0x546
    build combined new BYTE[len+6], copy prefix (GetBuffer) + value,
    append, delete, delete value; >= 0x546 frees m_pResponse, FALSE.
Tail: m_nResponseLength != 0 -> sub_4D1220(nAddress, nPort, pSecure)
(0x4D1220 pop 12); delete pSecure, delete m_pResponse, TRUE.  operator
new failure at the top (0x4D161A je 0x4D1D96) frees nothing and returns
FALSE -- THE control-flow flip (op_new rets [0]).

Stub roster: sub_4D0DA0 compared (arg_masks [None,None,0,0,0] -- sKey&
and the out-pair are per-side frame locals) with rets_writes planting
(value ptr, 6) through the caller's &pValue/&nValueLength slots;
GetGameSpyResponse compared with rets_writes [(1, data ptr), (2, len)]
through &pResponse/&nResponseLength (exe pushes &out_len, &out_ptr,
type right-to-left; ours (BYTE type, BYTE**, DWORD*)); sub_4D0F40 /
sub_4D1220 / sub_4D0C70 compared, default ret 1 (returns never read --
default rets avoid the skipped-callsite trap); operator new compared,
per-set rets -> the flip driver; ctor-PBD stubs keyed by the pushed
literal's CONTENT (init_cstr 'cstr_vals': seven keys + "\echo\");
GetBuffer ret 'ecx_deref' (the ctor stub plants each temp's data
pointer); dtors / operator delete inline_ok.  g_pChitin planted both
sides (exe 0x8CF6D8 BSS, ours ?g_pChitin@@3PAVCChitin@@A) onto a fake
chitin whose self-referential vtable fills every slot with the side's
own GetGameSpyResponse stub (exe vtable immediate unfindable: VC6
/GR-, no C7 06 -- hook at the fresh nop pad 0x4D1EB4 after ret 0x10,
c4d1220 recipe).  ours-only: CString default ctor, memcpy IAT thunk
('copy'), /GS cookie check (keep_eax).

Sets: ok (all 7 keys hit: 7 sub_4D0DA0, 8 GetGameSpyResponse, 8
appends = 0x900 + 12 echo bytes, 5 flushes, 7 sub_4D0F40, tail
sub_4D1220, TRUE), status (secure+status only: 4 GetGameSpyResponse,
3 sub_4D0F40, 0 flushes), echo (secure+echo only: no GetGameSpyResponse,
combined 12-byte append, tail sub_4D1220, TRUE), newfail (operator new
-> NULL -> immediate FALSE, no other stub runs).

Round 2 (task 259) -- whole function read again, exe 0x4D15D0..0x4D1EB1
against ours 0x63B7A0: the query-id wrap, every key block, guard, append
and the tail are the same; three instruction-level gaps the old sets could
not see, each now decided by its own set.  The first two were DIFF before
their src fixes and are EQUAL after (da0-ret2 + gresp-ret2: 9c9c868fa,
flush-signed: edfda848e); the third was EQUAL all along:
  cmp al,1 vs test al,al: the exe tests every BOOLEAN answer with
    `cmp al,1; jne` (sub_4D0DA0 0x4D164F/0x4D1795/0x4D187F/0x4D1969/
    0x4D1A53/0x4D1D14, GetGameSpyResponse 0x4D16C9/0x4D17D4/0x4D18BE/
    0x4D19A8/0x4D1A92/0x4D1B2F/0x4D1BCC/0x4D1C69); ours had a
    bare `if (fn())` (test al,al) -- FIXED 9c9c868fa (`== TRUE`, all 15
    sites).  A callee answering 2 is FALSE to the exe; ours ran the key
    block (da0-ret2: the "basic" block, call list 32 against 30;
    gresp-ret2: the first append and the sub_4D0F40 behind it, 32
    against 29).
  flush compare: the exe adds cursor+length and branches UNSIGNED
    (`add ecx,ebp; cmp ecx,0x546; jb`, 0x4D1702/0x4D17EC/0x4D18D6/
    0x4D19C0/0x4D1AAA/0x4D1B47/0x4D1BE4/0x4D1C81); ours cast
    the length to INT and compared signed (jl) -- FIXED edfda848e
    (DWORD cast, now jb too).  Sets flush-545 / flush-546 sit on the
    boundary itself (sum 0x545 no flush, 0x546 flush); flush-signed
    plants a 0x80000000 length with the flush stub noreturn (exe stops
    at the flush) and ours' memcpy a no-op: before the fix ours skipped
    the flush and ran on to the end (DIFF `terminated: orig
    CGameSpy::sub_4D0C70 ... ours (returned)`, calls 9 against 73).
  allocation arms: newfail-secure / newfail-echo = NULL from the 2nd
    (0x4D1669 jne) / 3rd (0x4D1D77 jne) operator new -> delete[]
    m_pResponse, FALSE; id99 / idmax = m_nQueryId 99 -> 0 and 0x7FFFFFFF
    -> 0x80000000 (signed jl 0x4D1605); echo-len-545 / echo-len-546 =
    the echo value on the `cmp ecx,0x546; jae` edge (0x4D1D4B: 0x545
    builds the reply, 0x546 frees m_pResponse and returns FALSE).  The
    long echo value lives in its own block (valbig) and operator new
    answers with echobig, so no copy overlaps its source on either side.
Left as is (unreachable, both sides): the `m_nResponseLength != 0`
guards are `test; jbe` (unsigned > 0) in the exe (0x4D17A2, 0x4D188C,
0x4D1976, 0x4D1A60, 0x4D1AFD, 0x4D1B9A, 0x4D1C37, 0x4D1D21, tail
0x4D1E70) and `cmp; je` in ours -- a negative cursor needs a >= 2 GB
response, which the flush above now stops.  Same for the echo append
(0x4D1DFC, unsigned in the exe, signed in ours): its length is 6 + a
value length that 0x4D1D4B already cut to below 0x546, so the two
compares cannot part.
"""

CASE = {
    'name': 'CGameSpy::sub_4D15D0',
    'short': 'GameSpyQueryDispatch',
    'exe': 0x4D15D0,
    'ours': 'CGameSpy::sub_4D15D0',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_hQuerySocket', 'm_nResponseLength', 'm_nQueryId',
                'm_nQueryCounter', 'm_pResponse'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gresp_ours': ('map', '?GetGameSpyResponse@CChitin@@UAEEEPAPAEPAI@Z'),
        'da0_ours': ('map', '?sub_4D0DA0@CGameSpy@@QAEEPBDIABVCString@@PAPAEPAI@Z'),
        'f40_ours': ('map', '?sub_4D0F40@CGameSpy@@QAEEKGPBE@Z'),
        'v1220_ours': ('map', '?sub_4D1220@CGameSpy@@QAEEKGPBE@Z'),
        'flush_ours': ('map', '?sub_4D0C70@CGameSpy@@QAEEKG@Z'),
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'getbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'ctorpbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memcpy_ours': ('import', 'memcpy'),
        # exe side: VC6 CString helpers + CRT op new/delete + GameSpy
        # callees (pefile-confirmed addresses)
        'gchitin_orig': 0x8CF6D8,   # g_pChitin (BSS, runtime-initialized)
        'gresp_orig': 0x4D1EB4,     # nop pad after 4D15D0's ret 0x10
        'da0_orig': 0x4D0DA0,
        'f40_orig': 0x4D0F40,
        'v1220_orig': 0x4D1220,
        'flush_orig': 0x4D0C70,
        'new_orig': 0x7FC95B,
        'del_orig': 0x7FC984,
        'getbuf_orig': 0x7FCFFE,
        'ctorpbd_orig': 0x7FCC88,
        'dtor_orig': 0x7FCC1A,
    },
}

SETS = {
    'ok': {},
    'status': {'status': True},
    'echo': {'echo': True},
    'newfail': {'newfail': True},
    # task 259
    'id99': {'id': 99},
    'idmax': {'id': 0x7FFFFFFF},
    'newfail-secure': {'newfail_at': 2},
    'newfail-echo': {'echo': True, 'newfail_at': 3},
    'da0-ret2': {'da0_ret2_at': 1},        # key "basic" answers 2
    'gresp-ret2': {'gresp_ret2_at': 0},    # first GetGameSpyResponse answers 2
    'flush-546': {'glens': [0x120, 0x120, 0x120, 0x120, 0xC6]},
    'flush-545': {'glens': [0x120, 0x120, 0x120, 0x120, 0xC5]},
    'echo-len-546': {'echo': True, 'echo_len': 0x546},
    'echo-len-545': {'echo': True, 'echo_len': 0x545},
    'flush-signed': {'hugelen': True},
}

GLEN = 0x120        # GetGameSpyResponse blob length per call


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a_addr = blk_alloc(4)              # nAddress (ULONG)
    a_port = blk_alloc(4)              # nPort (u_short, pushed as dword)
    a_query = blk_alloc(0x40)          # pData bytes ('ref')
    a_nlen = blk_alloc(4)              # nLength (DWORD, 'val')
    chitin = blk_alloc(0x2400)         # fake CChitin
    keycstr = blk_alloc(0x18)          # data ptr planted for the 7 key temps
    valcstr = blk_alloc(0x20)          # sub_4D0DA0 out VALUE bytes
    epcstr = blk_alloc(0x18)           # "\echo\" prefix CString buffer
    grespbuf = blk_alloc(0x140)        # GetGameSpyResponse blob (0x120 used)
    chalbuf = blk_alloc(0x20)          # op_new #2: pSecure (6 used)
    echobuf = blk_alloc(0x20)          # op_new #3: combined prefix+value
    respbuf = blk_alloc(0x578)         # m_pResponse reply buffer
    valbig = blk_alloc(0x600)          # long echo value (echo_len sets)
    echobig = blk_alloc(0x600)         # long echo buffer op_new answers
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
        ('pData', a_query, 0x40, 'ref'),
        ('nLength', a_nlen, 4, 'val'),
    ])
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    keydata = keycstr + 12
    valdata = valcstr + 12
    epdata = epcstr + 12
    m.uc.mem_write(a_addr, p('<I', 0x7F000001))
    m.uc.mem_write(a_port, p('<I', 0x1F90))
    m.uc.mem_write(a_nlen, p('<I', 0x40))
    m.uc.mem_write(a_query, b'\\secure\\secure\\basic\\basicval\\'
                            b'info\\infoval\\echo\\echoval\\\x00\x00\x00')
    # key temp data (content never read -- sub_4D0DA0 is stubbed and its
    # sKey arg masked); "\echo\" prefix carries the real CString header:
    # both sides read its nDataLength at [ptr-8] (exe 0x4D1D89, ours
    # CString::GetLength).
    m.uc.mem_write(keycstr, p('<III', 1, 6, 8) + b'KEYDATA\x00\x00')
    m.uc.mem_write(valcstr, b'SECUREVALUE\x00' * 2)
    m.uc.mem_write(epcstr, p('<III', 1, 6, 8) + b'\\echo\\\x00')
    blob = bytes((0x40 + (i & 0x3F)) for i in range(0x140))
    m.uc.mem_write(grespbuf, blob)
    m.uc.mem_write(respbuf, b'\xAA' * 0x578)
    m.uc.mem_write(valbig, bytes((0x80 + (i & 0x7F)) for i in range(0x600)))
    if 'id' in inp:                   # m_nQueryId seed (+0x1A both sides)
        m.uc.mem_write(this + 0x1A, p('<I', inp['id']))

    # g_pChitin -> fake chitin whose self-referential vtable fills every
    # slot with the side's own GetGameSpyResponse stub address; the
    # indirect call [vtable+0x8C] (exe 0x4D16A4 etc.) lands on it.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin, p('<64I', *([chitin] + [a('gresp')] * 63)))

    # sub_4D0DA0 rets_writes: plant (value ptr, 6) through the caller's
    # &pValue / &nValueLength slots every call (slots 3/4; the writes
    # land on stack and drop from comparison, the caller reads them back).
    rw_da0 = [[(3, [valdata]), (4, [6])]] * 7
    rets_da0 = ([1, 0, 0, 0, 0, 1, 0] if inp.get('status') else
                [1, 0, 0, 0, 0, 0, 1] if inp.get('echo') else [1] * 7)
    if 'echo_len' in inp:             # the echo key's out length
        rw_da0[6] = [(3, [valbig]), (4, [inp['echo_len']])]
    if 'da0_ret2_at' in inp:          # nonzero but not TRUE
        rets_da0[inp['da0_ret2_at']] = 2
    # GetGameSpyResponse rets_writes: (&pResponse <- blob ptr,
    #  &nResponseLength <- 0x120) per call
    if inp.get('status'):
        n_gresp = 4
    elif inp.get('echo') or inp.get('newfail'):
        n_gresp = 0
    else:
        n_gresp = 8

    rets_g = [1] * n_gresp
    if 'gresp_ret2_at' in inp:        # nonzero but not TRUE
        rets_g[inp['gresp_ret2_at']] = 2
    lens = [GLEN] * n_gresp
    for i, n in enumerate(inp.get('glens', ())):
        lens[i] = n
    if inp.get('hugelen'):            # cursor + 0x80000000
        lens[0] = 0x80000000
    rw_g = [[(1, [grespbuf]), (2, [n])] for n in lens]
    new_rets = ([0] if inp.get('newfail') else
                [respbuf, chalbuf] if inp.get('status') else
                [respbuf, chalbuf, echobig if 'echo_len' in inp else echobuf])
    if 'newfail_at' in inp:           # 2nd / 3rd allocation -> NULL
        new_rets[inp['newfail_at'] - 1] = 0

    # compared stubs
    m.add_stub({'name': 'CGameSpy::sub_4D0DA0', 'kind': 'code',
                'addr': a('da0'), 'conv': 'thiscall', 'nargs': 5,
                'pop': 20, 'arg_masks': [None, None, 0, 0, 0],
                'rets': rets_da0,
                'rets_writes': rw_da0})
    m.add_stub({'name': 'CGameSpy::sub_4D0F40', 'kind': 'code',
                'addr': a('f40'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, None, None],
                'default': {'ret': 1}})   # return never read (0x4D177C+)
    m.add_stub({'name': 'CChitin::GetGameSpyResponse', 'kind': 'code',
                'addr': a('gresp'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, 0, 0],
                'rets': rets_g,
                'rets_writes': rw_g,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSpy::sub_4D1220', 'kind': 'code',
                'addr': a('v1220'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, None, None],
                'default': {'ret': 1}})   # return never read
    m.add_stub({'name': 'CGameSpy::sub_4D0C70', 'kind': 'code',
                'addr': a('flush'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None],
                'default': {'ret': 1},
                # flush-signed: the run ends at the flush (both sides)
                'noreturn': bool(inp.get('hugelen'))})
    m.add_stub({'name': 'op_new', 'kind': 'code',
                'addr': a('new'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None],     # 0x578 / 6 / 12 equal both sides
                'rets': new_rets})

    # inline_ok helpers -- decomposition differs, never compared
    m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                'addr': a('ctorpbd'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': 'init_cstr',
                'cstr_vals': {b'secure': keydata, b'basic': keydata,
                              b'info': keydata, b'rules': keydata,
                              b'players': keydata, b'status': keydata,
                              b'echo': keydata, b'\\echo\\': epdata},
                'inline_ok': True})
    m.add_stub({'name': 'CString_GetBuffer', 'kind': 'code',
                'addr': a('getbuf'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0],   # nMin=len exe vs 0 ours
                'ret': 'ecx_deref',              # per-call-site buffer
                'inline_ok': True})
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'op_delete', 'kind': 'code',
                'addr': a('del'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString_CtorDef', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        mc = {'name': 'memcpy', 'kind': 'iat',
              'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
              'nargs': 3, 'pop': 0, 'inline_ok': True}
        if inp.get('hugelen'):       # 2 GB length: no-op (never compared)
            mc['default'] = {'ret': 0}
        else:
            mc['action'] = 'copy'
        m.add_stub(mc)
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True})
    return m
