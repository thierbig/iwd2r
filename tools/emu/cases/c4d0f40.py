r"""0x4D0F40 CGameSpy::sub_4D0F40(nAddress, nPort, pChallenge)
-- GameSpy \validate\ answer builder.

Copies the six key bytes that CChitin::GetGameSpyCode (virtual slot +0xF0
through g_pChitin) wrote into a local CString, runs the RC4 key schedule
(0x4D0520) and stream step (0x4D05A0) over the challenge, packs the two
groups of three encrypted bytes into four 6-bit characters each via the
base64 table helper (0x4D06D0), and appends "\validate\<8 chars>" (18
bytes: operator new[len+8] off temp2's nDataLength, GetBuffer + inline
rep movs copy, then the two base64 dword stores) to m_pResponse at
m_nResponseLength -- flushing through sub_4D0C70 first when
cursor+18 >= 0x546, and always flushing with the query id at the end.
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

Stub roster: GetGameSpyCode (thiscall, &temp1 pushed -> 'store_arg'
plants the key CString data pointer, arg masked) is compared -- it is
the virtual-call witness; sub_4D0C70 flush callee compared (K/G raw,
called 1x ok/newfail/nochal, 2x flush); operator new (exe 0x7FC95B
cdecl pop 0; ours ??_U@YAPAXI@Z -- new BYTE[]) compared with raw size
arg and per-set rets -> the control-flow driver (0x4D10DE / 0x611c89
jne).  GetBuffer (exe 0x7FCFFE nMin=len vs ours 0x903060 nMin=0; arg
masked, ret = planted data pointer, row-3 c4d0c70 precedent), the
CString ctor-PBD ('init_cstr' planting "\validate\" header
nDataLength=10 read at exe 0x4D10BF / ours [eax-8]) and dtors are
inline_ok; ours-only: the default CString ctor (exe inlines the
shared-empty pointer load), memcpy IAT thunk ('copy'), and the /GS
cookie check (keep_eax, c408720 precedent).  ours' operator delete is
delete[] (??_V@YAXPAX@Z) vs the exe's scalar 0x7FC984 -- inline_ok.

Sets: ok (challenge 01..06, cursor 0 -> append 18 bytes, TRUE), flush
(cursor 0x540 so 0x540+18 >= 0x546 -> the extra sub_4D0C70 call before
the append), newfail (operator new -> NULL -> m_pResponse freed, FALSE),
nochal (pChallenge NULL -> straight to the tail flush, TRUE, no virtual
call and no new[]).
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
    newbuf = blk_alloc(0x20)           # operator new result
    respbuf = blk_alloc(0x578)         # m_pResponse reply buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nAddress', a_addr, 4, 'val'),
        ('nPort', a_port, 4, 'val'),
        ('pChallenge', a_chal, 8,
         'val' if inp.get('nochal') else 'ref'),
    ])
    a = lambda n: addrs[n + '_orig' if side == 'orig' else n + '_ours']

    keydata = keycstr + 12
    valdata = valcstr + 12
    m.uc.mem_write(a_addr, p('<I', 0x7F000001))
    m.uc.mem_write(a_port, p('<I', 0x1F90))
    # key CString: GetGameSpyCode's answer "IWDTST" + NUL; the bodies read
    # the bytes and nDataLength at [ptr-8] (ours bounds the copy by it).
    m.uc.mem_write(keycstr, p('<III', 1, 6, 8) + b'IWDTST\x00')
    # "\validate\" CString planted by the ctor stubs; [ptr-8] = 10 drives
    # the new[] size (10+8 = 18) on both sides.
    m.uc.mem_write(valcstr, p('<III', 1, 10, 11) + b'\\validate\\\x00')
    if inp.get('nochal'):
        m.uc.mem_write(a_chal, b'\x00' * 8)   # dword read as pChallenge = NULL
    else:
        m.uc.mem_write(a_chal, bytes([1, 2, 3, 4, 5, 6, 0, 0]))
    m.uc.mem_write(newbuf, b'\xAA' * 0x20)     # scratch: copy overwrites it
    m.uc.mem_write(respbuf, b'\xAA' * 0x578)   # reply buffer pattern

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
                'rets': [valdata], 'inline_ok': True})
    m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                'addr': a('ctorpbd'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': 'init_cstr', 'val': valdata,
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
