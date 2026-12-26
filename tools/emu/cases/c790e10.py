"""Differential case for CChitin::TranslateType(int, CString&) (exe 0x790E10).

Numeric id -> resource-type string map.  Exe listing
(/tmp/task139/dis790e10.txt): eax = [esp+4] (the id); dispatch is
`cmp 0x3e8 / je / dec / cmp 5 / ja default / jmp [eax*4+0x790ed4]` (jump
table for ids 1..6) plus a sub-0x3eb chain for the 1000-band; nine arms,
each `mov ecx,[esp+8] (the CString&); push <rodata literal>; call
0x7FCD57 (CString::operator=(const char*), thiscall); ret 8`:
1 -> 0x8b9bb4 "BMP", 4 -> 0x8ba154 "WAV", 5 -> 0x8ba150 "WFX",
6 -> 0x8ba14c "PLT", 1000 -> 0x8ba148 "BAM", 1003 -> 0x8ba13c "TIS",
1004 -> 0x8ba140 "MOS", 1100 -> 0x8ba144 "BAH", default -> 0x8a6ecc
"RES" (the last two are inline 3-char strings Ghidra labels PTR_LAB).

Ours (src/CChitin.cpp) has the same nine-arm switch calling its
out-of-line operator=(const char*) (map ??4CString@@QAEAAV0@PBD@Z via
ILT 0x41ff3c); dis 0x4a1050 shows the same cmp/jg dispatch and one op=
call per arm, with the same literal strings.

The literal lives in each image's own rodata, so the raw pushed pointer
can never compare EQUAL across sides.  The machine.py 'assign_ecx'
action (deref=False) reduces both implementations' op= to the same
4-byte store through ECX, and arg_cstr on the pushed literal turns the
arm identity into the 'cstr:<chars>' stream token -- one side taking
the wrong arm is a real DIFF.  vptr_norm normalizes the per-side
stored own-image pointer in the state.

Both implementations ignore ECX on entry (the exe overwrites it with
[esp+8] in every arm); the arg object is a plain 4-byte CString whose
m_pchData is never dereferenced on this path, so a zeroed object is the
same neutral input both sides.  The sRes reference points at the `this`
block itself: neither side reads `this` as an object, and putting the
written CString there makes the op= store a 'this'-region write, which
vptr_norm normalizes (the stored per-image literal pointer is an image
artifact, exactly the value class vptr_norm exists to ignore -- machine.py
zap only covers 'this'/'heap' writes, not 'arg:' ones).
"""
import struct

CASE = {
    'name': 'CChitin::TranslateType',
    'short': 'CChitin::TranslateType',
    'exe': 0x790E10,
    'ours': ('map', '?TranslateType@CChitin@@UAEXHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'op_orig': 0x7FCD57,   # exe CString::operator=(const char*)
        'op_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(4)
    ncell = blk_alloc(4)
    # sRes cell IS the this block: pushed value = this, so the op= store
    # lands in the 'this' region where vptr_norm normalizes it
    m = Machine(side, pe, addrs[side], 'thiscall', this, 4,
                [('nType', ncell, 4, 'val'), ('sRes', this, 4, 'ref')])
    m.set_arg('nType', 0, struct.pack('<I', inp['id'] & 0xFFFFFFFF))

    # both sides' real op= reduces to the same store; hook both at their
    # own image address under one name so the call streams pair
    m.add_stub({'name': 'CString::operator=(char const*)',
                'kind': 'code', 'addr': addrs['op_orig' if side == 'orig'
                                               else 'op_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': False, 'ret': 'ecx',
                'arg_cstr': [False, True]})
    return m


SETS = {
    'bmp': {'id': 1},
    'wav': {'id': 4},
    'wfx': {'id': 5},
    'plt': {'id': 6},
    'bam': {'id': 1000},
    'tis': {'id': 1003},
    'mos': {'id': 1004},
    'bah': {'id': 1100},
    # default arm: sub-dword dispatch edges on both sides
    'small': {'id': 2},
    'pre-bam': {'id': 999},
    'post-bam': {'id': 1001},
    'gap-tis': {'id': 1002},
    'post-tis': {'id': 1005},
    'pre-bah': {'id': 1099},
    'post-bah': {'id': 1101},
    'negative': {'id': -1},
}
