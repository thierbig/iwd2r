"""0x452BD0 CVariable::CVariable() -- default ctor, no args.

Evidence docs/evidence/452BD0.md: exe 0x452BD0-0x452C0C builds the 0x54-byte
CAreaVariable layout in one pass -- strncpy(m_name, "", 0x20) (0x452BD1-452BD5
pushes / call _strncpy 0x7E83A0), explicit zero stores for the scalars
(0x452BE2 m_floatValue lo dword +0x2C, 0x452BE7 word +0x20 m_type,
0x452BEB word +0x22 m_resRefType, 0x452BEF dword +0x24 m_dwValue,
0x452BF2 dword +0x28 m_intValue, 0x452BF5 dword +0x30 m_floatValue hi
dword), then strncpy(m_stringValue, "", 0x20) (0x452BF8-0x452C01), add
esp,0x18, return this in eax (0x452C09).  The "" source 0x8c5cf8 is 40
zero bytes in the exe image, so both name fields init to 32 NULs.

Ours (src/CVariableHash.cpp:49 CVariable::CVariable -> inline base
CAreaVariable ctor, src/FileFormat.h:768) compiles to the same shape
(??0CVariable@@QAE@XZ 0x815FD0: push 0x20 / push "" / call strncpy IAT
0x1036ef4, dword zero stores +0x20/+0x24/+0x28, xorps xmm0 + movsd
qword [this+0x2c] zeroing the double m_floatValue in one 8-byte store,
second strncpy, add esp,0x18, return this).  No branch anywhere reads a
stub return (the ctor branches on nothing; both strncpy results are
discarded), so there is no control-flow-driving stub ret to flip --
reach is proven by the preseed discrimination instead: every set fills
the whole 0x54-byte this window with garbage before the run, so any
byte the ctor fails to write shows up as a DIFF, and --verbose icount
confirms both sides run the full ctor.

Strncpy is stubbed BOTH sides with the 'copy' action (exe in-image
_strncpy 0x7E83A0 is real code but a different CRT implementation than
ours' ucrt import, and ours' IAT is unbound in the emu -- raw execution
faults; c4cff70/c469040 precedent), inline_ok so the per-image source
addresses drop out of calls_eq, arg_masks [None, 0, None] masking the
source pointer.  The 'copy' action reads 0x20 bytes at the pushed
source: the exe's is real zeros, but ours' "" literal is one NUL byte
followed by unrelated .rdata, so build() resolves ours' literal LIVE
from the mapped ctor bytes (the two `push imm32` immediates; the only
other pushes are the short-form 6A 20 and register pushes) and NUL-pads
0x20 bytes there -- no pinned ours-side literal.

Expected verdict is EQUAL(state), not strict EQUAL, and that is pure
compiler store scheduling, not semantics: after the first strncpy copy
(16 dword records at +0..+28 on both sides), the exe stores m_floatValue
lo dword +0x2C FIRST (0x452BE2), then word +0x20, word +0x22, dword
+0x24, dword +0x28, dword +0x30 (6 scalar stores), then the second copy.
Ours' optimizer merges the two word fields into one dword store
([edi+0x20],eax covers m_type AND m_resRefType), zeroing the double as a
single movsd qword [this+0x2c],xmm0, and hoists it AFTER the integer
stores (0x815FFA) -- 4 scalar stores in a different order.  Touching
write coalescing (machine.py:1188) cannot reorder these, so write
sequences differ (kept 22/20: 16 copy dwords + 6 vs 4 stores) while the
final 0x54-byte window is byte-identical in every set, calls_eq holds
(0/0 after inline_ok), and ret_eq holds (this = 0x12000000).  Rewriting
src/FileFormat.h to coax MSVC's store order would be codegen gaming,
not a semantic fix, so the case documents EQUAL(state) as the pass.

Sets differ only in the this-window preseed (no stack args exist):
full 0xAA / 0x55 fills catch any unwritten byte, 'old-values' plants a
realistic prior state (a real m_name, nonzero scalars including a
nonzero double at +0x2C, a real m_stringValue) to prove both fields are
fully overwritten, and 'blank' runs the allocator's zero-filled block.
"""

import struct

CASE = {
    'name': 'CVariable::CVariable',
    'short': 'CVariable::CVariable',
    'exe': 0x452BD0,
    'ours': '??0CVariable@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CVariable',
    'this_size': 0x54,
    'members': (),
    'field_mapped': False,
    'extra': {
        'strncpy_orig': 0x7E83A0,
        'strncpy_ours': ('import', 'strncpy'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x54)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x54, [])
    if inp['preseed'] is not None:
        m.uc.mem_write(this, inp['preseed'])
    m.add_stub({'name': 'strncpy', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['strncpy_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': 'copy',
                'inline_ok': True, 'arg_masks': [None, 0, None]})
    if side == 'ours':
        # ours' ctor's only `push imm32` (0x68) operands are its two ""
        # strncpy sources (0x815FD5 / 0x815FF4); NUL-pad 0x20 bytes at the
        # literal so the stub 'copy' produces strncpy's NUL-fill.  Live
        # read from the mapped build image, never a pinned literal.
        code = bytes(m.uc.mem_read(addrs['ours'], 0x30))
        pushes = [int.from_bytes(code[i + 1:i + 5], 'little')
                  for i in range(0x30 - 5) if code[i] == 0x68]
        assert len(pushes) == 2 and pushes[0] == pushes[1], pushes
        m.uc.mem_write(pushes[0], b'\0' * 0x20)
    return m


SETS = {
    'fresh-aa':   dict(preseed=b'\xAA' * 0x54),
    'fresh-55':   dict(preseed=b'\x55' * 0x54),
    'old-values': dict(preseed=b'OLDNAME\0' + b'\x7F' * 0x18
                       + struct.pack('<HHIid', 7, 0xBEEF, 0x42, -3, 1.5)
                       + b'STRVAL\0' + b'\xEE' * 0x19),
    'blank':      dict(preseed=None),
}
