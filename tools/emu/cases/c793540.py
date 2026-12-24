"""0x793540 CChitin::GetFontName -- sret copy of m_sFontName
(src/CChitin.cpp:2483, "0x793540").

Vanilla 0x793540-0x793560 (sret-thiscall `ret 4`, this=ecx, sret pushed
as stack arg 0): `mov esi,[esp+0xc]` (sret; [esp+4]=ret after 2 pushes),
`add ecx,0x2e8` -> &m_sFontName (exe-side offset 0x2E8), local scratch
`mov dword [esp+4],0`, then `push &m_sFontName` + `mov ecx,esi` +
`call 0x7fc98f` -- the statically linked VC6/MFC CString copy ctor
(reads the member pointer, stores it to sret, bumps nRefs at [ptr-0xC]);
returns sret in eax.

Ours 0x49e280-0x49e29a (map ?GetFontName@CChitin@@QAE?AVCString@@XZ,
sret-thiscall): `lea eax,[ecx+0x2e8]` -> &m_sFontName (ours offset
0x2E8, PDB-resolved live; matches the exe lane), `mov ecx,[ebp+8]`
(sret), `push eax` + `call 0x4141cd` -> jmp ??0CString@@QAE@ABV0@@Z
0x907a80 (compat CString copy ctor, iwd2r_compat:mfc_string.obj),
`mov eax,[ebp+8]` returns sret.

Fixture: this is a 0x2000 CChitin block planted 0xFF (m_sFontName cell
overwritten per set); sret is a blk_alloc'd 4-byte block pushed by
'ref' (c78ad40 sret rule).  The copy ctor is stubbed on BOTH sides
(thiscall nargs 1 pop 4, callee pops -- no `add esp,4` at either call
site) with a normalisation action: read [src], store it to [sret] with
a recorded write, record (dst, src), return dst.  The real bodies never
run: exe MFC42 bumps nRefs at [ptr-0xC] against the VC6 CStringData
header while ours' compat CString carries its own header layout -- the
refcount lane is compat-layer behaviour, not the row under test.  The
COMPARED lanes are the sret convention, the m_sFontName offset lane
(exe pin 0x2E8 vs ours live PDB), the ctor call record, the pointer
copy into sret, and the returned sret pointer.  Sets flip the member
cell between NULL and two planted block addresses, so the copied value
and the call stream prove the member lane is live.
"""

import struct

CASE = {
    'name': 'CChitin::GetFontName',
    'short': 'GetFontName: sret CString copy of m_sFontName @ this+0x2E8',
    'exe': 0x793540,
    'ours': ('map', '?GetFontName@CChitin@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'ctor_orig': 0x7FC98F,                        # VC6/MFC CString copy ctor
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
}

FONT_OFF_EXE = 0x2E8   # exe pin: 0x793546 add ecx,0x2e8


def _copy_ctor(mach, raw):
    # Stubbed CString copy ctor (thiscall nargs 1: raw[0]=dst sret,
    # raw[1]=&src CString): copy the raw CString pointer, record the
    # write and (dst, src), return dst.  Refcount bumps are absorbed
    # (see docstring -- VC6 vs compat CStringData header layouts).
    dst, src = raw[0], raw[1]
    val = struct.unpack('<I', mach.uc.mem_read(src, 4))[0]
    mach.uc.mem_write(dst, struct.pack('<I', val))
    mach._rec_write(dst, 4, val)
    rec = mach._rec_args({'nargs': 1, 'arg_masks': [None, None]}, raw)
    return dst, rec


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    sret = blk_alloc(4)
    cstr_a = blk_alloc(0x10)               # pointed-to stand-ins, never
    cstr_b = blk_alloc(0x10)               # dereferenced by the hook
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', sret, 4, 'ref')])

    m.set_this(0, b'\xff' * CASE['this_size'])
    if side == 'ours':
        font_off = ctx['off'][side]['m_sFontName']     # live PDB resolution
    else:
        font_off = FONT_OFF_EXE                        # exe disasm pin
    member = (0, cstr_a, cstr_b)[inp.get('which', 0)]
    m.set_this(font_off, struct.pack('<I', member))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    ctor = {'name': 'CString::CString(const CString&)', 'kind': 'code',
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'arg_masks': [None, None], 'action': _copy_ctor}
    m.add_stub(dict(ctor, addr=addrs['ctor_orig']))
    m.add_stub(dict(ctor, addr=addrs['ctor_ours']))
    return m


SETS = {
    'null-member': dict(which=0),
    'cstr-a': dict(which=1),
    'cstr-b': dict(which=2),
}
