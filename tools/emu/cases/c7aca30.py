"""Case 0x7ACA30 -- CSoundMixer::sub_7ACA30().

Exe disasm 0x7ACA30: `mov eax,[ecx+0xC0]; shl eax,0x1E; sar eax,0x1F;
ret` -- (field_C0 << 30) >> 31, i.e. 0 when bit 1 of field_C0 is clear,
-1 (0xFFFFFFFF) when bit 1 is set. Ours src/CSoundMixer.cpp:960 is the
same expression; offset resolved live from the build PDB (0xC0).
returns 'u32' pins the full EAX (including the 0xFFFFFFFF arm).
"""
import struct

CASE = {
    'name': 'CSoundMixer::sub_7ACA30',
    'short': 'CSoundMixer::sub_7ACA30',
    'exe': 0x7ACA30,
    'ours': '?sub_7ACA30@CSoundMixer@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CSoundMixer',
    'this_size': 0x17A,
    'members': ('field_C0',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['field_C0'],
               struct.pack('<I', inp['field_c0'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(field_c0=0),
    'one': dict(field_c0=1),
    'two': dict(field_c0=2),
    'three': dict(field_c0=3),
    'four': dict(field_c0=4),
    'six': dict(field_c0=6),
    'seven': dict(field_c0=7),
    'sign-bit': dict(field_c0=0x80000000),
    'sign-plus-bit1': dict(field_c0=0x80000002),
    'max-int': dict(field_c0=0x7FFFFFFF),
    'all-ones': dict(field_c0=0xFFFFFFFF),
    'alt-5555': dict(field_c0=0x55555555),
    'alt-aaaa': dict(field_c0=0xAAAAAAAA),
}
