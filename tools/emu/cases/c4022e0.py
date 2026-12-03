"""0x4022E0 CResCHR::Parse -- magic/version gate that sets m_bParsed.

Vanilla (docs/evidence/4022E0.md): thiscall, one stack arg (the CHR
buffer); NULL buffer returns [this+0x50] -- the exe reads m_bParsed
BACK (0x402305 `mov eax,[ecx+0x50]`), unlike the sibling Parse methods
which return 0; then the header dword compare 'CHR ' little-endian
(0x20524843) -> return 0 on mismatch; then the inlined 8-byte
memcmp-as-two-dword loop against "CHR V2.2" (0x20524843/0x322E3256);
on a hit [this+0x50] = 1 and return that flag.  The magic-hit /
version-miss arm builds four CStrings and calls CUtil::UtilAssert
0x780C00 (BalDataTypes.cpp line 2182) -- UtilAssert is stubbed
noreturn on both sides, so that arm is NOT driven (any set there dies
at the assert call on both sides and measures only the CString chain).

Ours (src/CResCHR.cpp ?Parse@CResCHR@@QAEHPAX@Z): same structure --
NULL -> FALSE; 'CHR ' -> FALSE; memcmp (compiler may inline or call
the CRT) -> UTIL_ASSERT_MSG on the version miss; m_bParsed = TRUE;
return m_bParsed.

KNOWN DIVERGENCE (controller-ruled, NOT fixed here): the exe's NULL
arm returns m_bParsed while ours returns literal FALSE -- with a
preseeded flag of 1 the exe returns 1 and ours 0.  That set is not
driven (it is a permanent DIFF); the flag=0 NULL set below drives the
arm with equal results.  Recorded in the task report.

KNOWN LAYOUT DRIFT, precedent c4028a0: m_bParsed lives at this+0x50
(exe) vs this+0x64 (ours -- our CRes compiles 0x14 larger).  The
field IS written on the valid-magic path, so this_size = 0x50 keeps
both writes outside the state snapshot and both offsets are preseeded
with the same initial flag; valid-magic sets land EQUAL(state) (the
write sequences differ only in the remapped offset), everything else
EQUAL.  Resizing CRes is coordinator scope.

No stubs: the body is pure (ours' memcmp resolves after the first
run; if the CRT call shows up it gets a one-sided inline_ok stub).
'unparsed'-flag preseed covers the branch edges; 'returns' 'u32'.
"""

import struct

CASE = {
    'name': 'CResCHR::Parse',
    'short': 'CResCHR::Parse',
    'exe': 0x4022E0,
    'ours': ('map', '?Parse@CResCHR@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResCHR',
    'this_size': 0x50,           # snapshot stops below both flag offsets
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x68)      # flag lives at +0x50 (exe) / +0x64 (ours)
    buf = blk_alloc(0x10)
    cell = blk_alloc(4)         # 'val' arg cell -- separate from buf: set_arg
                                # stores the pointer INTO the cell, and a
                                # shared cell would overwrite the magic at
                                # buf+0 (valid-magic sets drove bad-magic)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', cell, 4, 'val')])

    flag = inp.get('parsed', 0)
    # Same initial flag at both offsets (packing drift; see docstring).
    m.uc.mem_write(this + 0x50, struct.pack('<I', flag))
    m.uc.mem_write(this + 0x64, struct.pack('<I', flag))

    data = 0
    if inp['hdr'] is not None:
        m.uc.mem_write(buf + 0, struct.pack('<I', inp['hdr'][0]))
        m.uc.mem_write(buf + 4, struct.pack('<I', inp['hdr'][1]))
        data = buf
    m.set_arg('pData', 0, struct.pack('<I', data))
    return m


CHR = (0x20524843, 0x322E3256)          # "CHR V2.2"

SETS = {
    'set1-null-buffer':        dict(hdr=None, parsed=0),
    'set2-bad-magic':          dict(hdr=(0x12345678, 0x9ABCDEF0), parsed=0),
    'set3-bad-magic-parsed1':  dict(hdr=(0x12345678, 0x9ABCDEF0), parsed=1),
    'set4-valid-magic':        dict(hdr=CHR, parsed=0),
    'set5-valid-magic-parsed1': dict(hdr=CHR, parsed=1),
    # not driven: NULL buffer with parsed=1 (exe returns the flag, ours
    # FALSE -- controller-ruled divergence, see docstring); magic-hit /
    # version-miss (UtilAssert noreturn on both sides).
}
