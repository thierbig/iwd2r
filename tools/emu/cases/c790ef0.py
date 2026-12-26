"""Differential case for CChitin::TranslateType(const CString&) (exe 0x790EF0).

Resource-type string -> numeric id map.  Exe listing
(/tmp/task139/dis790ef0.txt): esi = [esp+8] (the CString& arg; ECX is
never read -- dummy `this` OK), then 8 chained compares, each
`mov eax,[esi]; push <rodata literal>; push eax; call 0x7E8182
(CompareStrings, cdecl, caller cleans with add esp,8); test eax,eax;
jne next`, hit arms return their id at 0x790f09..0x790fb7: TIS(0x8ba13c)
-> 1003, BAM(0x8ba148) -> 1000, BAH(0x8ba144) -> 1100, BMP(0x8b9bb4) -> 1,
MOS(0x8ba140) -> 1004, WAV(0x8ba154) -> 4, WFX(0x8ba150) -> 5.  The 8th
compare (PLT, 0x8ba14c) folds into the tail 0x790fd0-0x790fda
`neg eax; sbb eax,eax; and al,0xfa; add eax,6; ret 4`: on a PLT hit
compare==0 so neg clears CF, sbb yields 0, and/add leave 6; on the
overall MISS compare!=0 so sbb yields -1 and (0xFFFFFFFA + 6) wraps
to 0.  The exe's miss return is 0.

Ours (src/CChitin.cpp, // 0x790EF0 int CChitin::TranslateType(const
CString&)) carried the same 8-arm CompareNoCase chain (dis 0x4a0f40:
8 x call 0x415b54, the ILT thunk to CompareNoCase 0x4fff10, per-arm
ret 4) but returned 0xFFFF on the miss -- FIXED to 0 to match the exe
tail (finding pinned by the 'miss' set).

No stubs at all: both compare implementations run REAL on the fixture.
The exe's in-image CompareStrings 0x7E8182 calls only in-image slow
paths (0x7ef450/0x7edddd/0x7ef1f2, listing-verified); ours' CompareNoCase
(compat/mfc_string.cpp:213) is a plain ASCII-fold loop.  The per-side
rodata literals live inside each side's own real code and never enter
the comparison; the compared final state is just the returned id, so
one side taking the wrong arm is a real DIFF.

Fixture: the argument is a REFERENCE to a 4-byte CString object whose
first dword is m_pchData (ours' CString is the sole-member MFC shape;
ours' offset read live from the build PDB), pointing at a case-owned
blob holding the probe string.  Dummy `this` (both implementations
ignore ECX).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CChitin::TranslateType',
    'short': 'CChitin::TranslateType',
    'exe': 0x790EF0,
    'ours': ('map', '?TranslateType@CChitin@@UAEHABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(4)
    obj = blk_alloc(4)
    buf = blk_alloc(len(inp['s']) + 1)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 4,
                [('sRes', obj, 4, 'ref')])

    off = 0
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        try:
            off = layout.our_offsets(pdb, 'CString')['m_pchData'][0]
        except KeyError:
            off = 0
    m.uc.mem_write(buf, inp['s'].encode('latin-1') + b'\0')
    m.uc.mem_write(obj + off, struct.pack('<I', buf))
    return m


SETS = {
    'tis': {'s': 'TIS'},
    'bam': {'s': 'BAM'},
    'bah': {'s': 'BAH'},
    'bmp': {'s': 'BMP'},
    'mos': {'s': 'MOS'},
    'wav': {'s': 'WAV'},
    'wfx': {'s': 'WFX'},
    'plt': {'s': 'PLT'},
    # the fold paths: exe CompareStrings folds A-Z on BOTH operands
    # (0x7EF450-0x7EF496), ours' CompareNoCase folds through AsciiLower
    'lower': {'s': 'Tis'},
    # miss arm: exe tail 0x790fd0-0x790fda returns 0 (pre-fix ours 0xFFFF)
    'miss': {'s': 'TXT'},
}
