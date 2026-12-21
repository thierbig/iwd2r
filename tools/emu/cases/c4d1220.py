r"""0x4D1220 CGameSpy::sub_4D1220(nAddress, nPort, pChallenge)
-- GameSpy \validate\ + \final\ datagram builder.

Runs the same key/RC4/base64 pipeline as sub_4D0F40 (six key bytes from
CChitin::GetGameSpyCode virtual slot +0xF0 through g_pChitin, RC4 KSA
0x4D0520 + stream step 0x4D05A0 over the challenge, 3->4 packing via
0x4D0680 and the base64 table helper 0x4D06D0), then builds TWO datagram
buffers and appends both to m_pResponse:

  phase 1: CString temp2 = "\validate\" (exe literal 0x8AB8A8), alloc
    18 bytes (nDataLength 10 + 8), copy the literal, store the 8 packed
    chars as two dwords at +10; flush when cursor+18 >= 0x546; append.
  phase 2: CString temp3 = "\final\" (0x8AB8B4), alloc 15 bytes
    (nDataLength 7 + 8), copy the literal; flush when cursor+18 >= 0x546;
    append the phase-1 buffer's 18 bytes (pointer + length saved in the
    entry frame); delete it.
  tail: one unconditional sub_4D0C70 flush with the query id, then
  cleanup.  operator new failure in either phase frees m_pResponse and
  returns FALSE; pChallenge NULL skips phase 1 entirely (straight into
  the phase-2 ctor at 0x4D147A) and still ends TRUE via the tail flush.

All arithmetic is real code on both sides over planted blocks; the
exe's helpers ignore their dead thiscall ECX and ours reconstructed
them as statics, so no stub touches RC4/base64.  g_pChitin is planted
both sides (exe 0x8CF6D8 BSS, ours ?g_pChitin@@3PAVCChitin@@A) onto a
fake chitin whose self-referential vtable fills every slot with the
side's own GetGameSpyCode stub (c408720 recipe; slot +0xF0 executed).
Both sides build SEH frames (fs:[0] writes land in the fixture's TIB).

Stub roster: GetGameSpyCode ('store_arg' plants the key CString data
pointer, arg masked, inline_ok -- ret=&temp1 is a per-side local);
sub_4D0C70 flush callee compared (K/G raw; 1 call ok/nochal, 3 flush,
0 newfail); operator new (exe 0x7FC95B, ours ??_U@YAPAXI@Z) compared
with the raw size arg and per-set rets -> the control-flow driver
(0x4D1390 / 0x4D14A6 jne).  GetBuffer (exe 0x7FCFFE nMin=len vs ours
0x903060 nMin=0, arg masked) uses ret 'ecx_deref' -- the ctor stub
plants each temp's data pointer, so the two call sites (temp2 at
0x4D13DE, temp3 at 0x4D14F2) hand back different buffers without a
scripted sequence; ctor-PBD stubs are keyed by the pushed literal's
CONTENT (init_cstr 'cstr_vals', image-private addresses) so temp2 and
temp3 get "\validate\" and "\final\" respectively; dtors inline_ok.
ours-only: default CString ctor (exe inlines the shared-empty load),
memcpy IAT thunk ('copy'), /GS cookie check (keep_eax); ours' operator
delete is delete[] (??_V@YAXPAX@Z) vs the exe's scalar -- inline_ok.

Sets: ok (challenge 01..06, cursor 0 -> both appends, tail flush, TRUE),
flush (cursor 0x540 -> flush before each append plus the tail = 3 calls),
newfail (operator new -> NULL -> m_pResponse freed, FALSE, no flush),
nochal (pChallenge NULL -> phase 2 only, tail flush, TRUE).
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
    'vptr_norm': True,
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
    respbuf = blk_alloc(0x578)         #   phase 1 is deleted before 2 runs)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
        ('pChallenge', a_chal, 8,
         'val' if inp.get('nochal') else 'ref'),
    ])
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    keydata = keycstr + 12
    valdata = valcstr + 12
    findata = fincstr + 12
    m.uc.mem_write(a_addr, p('<I', 0x7F000001))
    m.uc.mem_write(a_port, p('<I', 0x1F90))
    # key CString: GetGameSpyCode's answer "IWDTST" + NUL; the bodies read
    # the bytes and nDataLength at [ptr-8].
    m.uc.mem_write(keycstr, p('<III', 1, 6, 8) + b'IWDTST\x00')
    # the two literal CStrings the ctor stubs plant; [ptr-8] = nDataLength
    # drives each new[] size (10+8 = 18, 7+8 = 15) on both sides.
    m.uc.mem_write(valcstr, p('<III', 1, 10, 11) + b'\\validate\\\x00')
    m.uc.mem_write(fincstr, p('<III', 1, 7, 8) + b'\\final\\\x00')
    if inp.get('nochal'):
        m.uc.mem_write(a_chal, b'\x00' * 8)   # dword read as pChallenge = NULL
    else:
        m.uc.mem_write(a_chal, bytes([1, 2, 3, 4, 5, 6, 0, 0]))
    m.uc.mem_write(newbuf, b'\xAA' * 0x20)     # scratch: copy overwrites it
    m.uc.mem_write(respbuf, b'\xAA' * 0x578)   # reply buffer pattern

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
    m.uc.mem_write(this + o_rlen, p('<I', 0x540 if inp.get('flush') else 0))
    m.uc.mem_write(this + o_pres, p('<I', respbuf))

    # compared stubs
    m.add_stub({'name': 'CChitin::GetGameSpyCode', 'kind': 'code',
                'addr': a('ggc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0],                # &temp1 differs per side
                'action': 'store_arg', 'val': keydata, 'sref': 0,
                'inline_ok': True})  # ret=&temp1 is a per-side local
    m.add_stub({'name': 'CGameSpy::sub_4D0C70', 'kind': 'code',
                'addr': a('flush'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'op_new', 'kind': 'code',
                'addr': a('new'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None],             # size equal both sides
                'rets': [0] if inp.get('newfail') else [newbuf]})

    # inline_ok helpers -- decomposition differs, never compared
    m.add_stub({'name': 'CString_GetBuffer', 'kind': 'code',
                'addr': a('getbuf'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0],   # nMin=len exe vs 0 ours
                'ret': 'ecx_deref',              # per-call-site buffer
                'inline_ok': True})
    m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                'addr': a('ctorpbd'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': 'init_cstr',
                'cstr_vals': {b'\\validate\\': valdata,
                              b'\\final\\': findata},
                'inline_ok': True})
    m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'inline_ok': True, 'default': {'ret': 0}})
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
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'keep_eax': True})
    return m


SETS = {
    'ok': {},
    'flush': {'flush': True},
    'newfail': {'newfail': True},
    'nochal': {'nochal': True},
}
