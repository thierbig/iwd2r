"""Differential case for CBaldurChitin::TranslateType(const CString&) -> int
(exe 0x424800, vtable slot 0x48).

Resource-type extension string -> numeric id.  Exe listing
(/tmp/task220/424800.txt): esi = [esp+8] (the CString& arg; ECX is stashed
to edi and never dereferenced -- dummy `this` OK), then 20 chained compares,
each `mov eax,[esi]; push <rodata literal>; push eax; call 0x7E8182
(CompareStrings, cdecl, caller cleans with add esp,8); test eax,eax;
jne next`, hit arms return their id at 0x42481c..0x424a57: CHU(0x8a6f04)
-> 1002, WED(0x8a6f00) -> 1001, ITM -> 1005, SPL -> 1006, BCS -> 1007,
IDS -> 1008, CRE -> 1009, ARE -> 1010, DLG -> 1011, 2DA -> 1012,
GAM -> 1013, STO -> 1014, WMP -> 1015, EFF -> 1016, BS -> 1017,
CHR -> 1018, VVC -> 1019, VEF -> 1020, RES -> 1022, INI -> 2050.
Overall miss tail 0x424a63: `mov ecx, edi; call 0x790ef0
(CChitin::TranslateType(const CString&))` -- the base runs REAL on both
sides (its own case is c790ef0; its exe body calls only in-image
CompareStrings slow paths), so the delegation chain and every base arm are
compared too, not assumed.  Base miss returns 0.

Ours (src/CBaldurChitin.cpp // 0x424800): same 20-arm CompareNoCase chain
(arm ORDER differs -- ours WED-first vs exe CHU-first -- immaterial: the
ids are disjoint and only one arm can match) with default -> the same real
base.

No stubs at all: both compare implementations run REAL on the fixture
(exe CompareStrings 0x7E8182 only reaches in-image slow paths
0x7ef450/0x7edddd/0x7ef1f2, c790ef0-listing-verified; ours' CompareNoCase
is the compat ASCII-fold loop).  The per-side rodata literals live inside
each side's own real code and never enter the comparison; the compared
result is just the returned id, so one side taking the wrong arm is a real
DIFF.

Fixture: identical to c790ef0 -- a REFERENCE to a 4-byte CString object
whose first dword is m_pchData (ours' offset read live from the build PDB;
never pinned here), pointing at a case-owned blob holding the probe
string.  Dummy `this` (exe never derefs ECX; ours only passes it to the
ECX-ignoring base).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurChitin::TranslateType',
    'short': 'extension->id switch + real CChitin base delegation',
    'exe': 0x424800,
    'ours': ('map', '?TranslateType@CBaldurChitin@@UAEHABVCString@@@Z'),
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
    # every override arm (exe order, ours order -- one match per set)
    'ovr-chu-1002': {'s': 'CHU'},
    'ovr-wed-1001': {'s': 'WED'},
    'ovr-itm-1005': {'s': 'ITM'},
    'ovr-spl-1006': {'s': 'SPL'},
    'ovr-bcs-1007': {'s': 'BCS'},
    'ovr-ids-1008': {'s': 'IDS'},
    'ovr-cre-1009': {'s': 'CRE'},
    'ovr-are-1010': {'s': 'ARE'},
    'ovr-dlg-1011': {'s': 'DLG'},
    'ovr-2da-1012': {'s': '2DA'},
    'ovr-gam-1013': {'s': 'GAM'},
    'ovr-sto-1014': {'s': 'STO'},
    'ovr-wmp-1015': {'s': 'WMP'},
    'ovr-eff-1016': {'s': 'EFF'},
    'ovr-bs-1017': {'s': 'BS'},
    'ovr-chr-1018': {'s': 'CHR'},
    'ovr-vvc-1019': {'s': 'VVC'},
    'ovr-vef-1020': {'s': 'VEF'},
    'ovr-res-1022': {'s': 'RES'},
    'ovr-ini-2050': {'s': 'INI'},
    # the fold paths: exe CompareStrings folds A-Z on BOTH operands
    # (0x7EF450-0x7EF496), ours' CompareNoCase folds through AsciiLower
    'fold-wed': {'s': 'WeD'},
    'fold-ini': {'s': 'ini'},
    'fold-2da': {'s': '2da'},
    # miss arm falls into the real base: each distinct base target
    'base-tis-1003': {'s': 'TIS'},
    'base-bam-1000': {'s': 'BAM'},
    'base-mos-1004': {'s': 'MOS'},
    'base-bah-1100': {'s': 'BAH'},
    'base-bmp-1': {'s': 'BMP'},
    'base-wav-4': {'s': 'WAV'},
    'base-wfx-5': {'s': 'WFX'},
    'base-plt-6': {'s': 'PLT'},
    'base-fold': {'s': 'Tis'},
    # base miss -> 0 (exe tail neg/sbb trick, c790ef0 finding)
    'miss-txt-0': {'s': 'TXT'},
    'edge-empty-0': {'s': ''},
}
