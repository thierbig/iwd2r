"""CDimm::GetCDSwitchDriveLetter() @ 0x790DE0 — by-value CString return.

exe 0x790de0 (12 instrs, ret 4): sret-thiscall. ECX = the CDimm this;
`add ecx,0x298` -> &m_sCDSwitchDriveLetter; param1 (entry [esp+4]) is the
hidden sret slot for the returned CString; `push ecx; mov ecx,esi; call
0x7fc98f` = CString::CString(const CString&) constructing *sret as a copy
of the member; `mov eax,esi` returns the sret pointer.

ours (src/CDimm.cpp 3088) map ?GetCDSwitchDriveLetter@CDimm@@QAE?AVCString@@XZ
0x4b7ea0: byte-identical shape — `lea 0x298(%ecx),%eax`, push, ILT 0x414169 ->
??0CString@@QAE@ABV0@@Z 0x9065b0 (compat copy ctor, real header refcount read),
reload param1 into eax, ret 4.

Fixture: the sret slot is the target call's single 'ref' arg (entry [esp+4]);
CASE returns 'ptr' so the compared EAX is the sret pointer both sides. The
copy-ctor stub is COMPARED full-width (no arg_masks): receiver = sret blk,
src = this+0x298 — the same planted block address on both sides, so a wrong
member offset on either image shows as a DIFF. The stub does no work: the
copy's *content* is not the claim, the member offset + sret plumbing + return
path are. The member's CString buffer is planted VC6-shaped so the real
offset lands on it; two sets vary the planted drive letter (both sides
identical, so both stay EQUAL and exercise the same single path — Task 196
1-set getter precedent).

CDimm's real extent exceeds the 0x280 earlier rows planted (the member lives
at +0x298); this case allocates 0x2a0 to cover it. 0x298 is exe listing +
ours disasm (compiler-generated lea), never an ours-side case literal.
"""

CASE = {
    'name': 'CDimm::GetCDSwitchDriveLetter',
    'short': 'returns m_sCDSwitchDriveLetter by value through the hidden sret slot',
    'exe': 0x790DE0,
    'ours': ('map', '?GetCDSwitchDriveLetter@CDimm@@QAE?AVCString@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A0,
    'members': (),
    'field_mapped': True,
    'returns': 'ptr',
    'extra': {
        'cctor_orig': 0x7FC98F,   # exe CString::CString(const CString&)
        'cctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x2A0)
    sret = blk_alloc(0x10)     # hidden return slot (CString object)
    cdbuf = blk_alloc(0x20)    # VC6 CString buffer backing the member

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x2A0, [
        ('sret', sret, 4, 'ref'),
    ])

    def W(a, v):
        m.uc.mem_write(a, struct.pack('<I', v))

    # plant m_sCDSwitchDriveLetter at this+0x298 as a real VC6 CString
    chars = inp['chars']
    W(this + 0x298, cdbuf + 12)          # m_pchData
    W(cdbuf, 1)                          # nRefs
    W(cdbuf + 4, len(chars))             # nDataLength
    W(cdbuf + 8, len(chars) + 1)         # nAllocLength
    m.uc.mem_write(cdbuf + 12, chars + b'\0')

    m.add_stub({
        'name': 'CString::CString(const CString&)',
        'addr': addrs['cctor_' + side],
        'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 0},
    })
    return m


import struct

SETS = {
    'set1-drive-d': dict(chars=b'D:'),
    'set2-empty': dict(chars=b''),
}
