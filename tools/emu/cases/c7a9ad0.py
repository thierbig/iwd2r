"""Case 0x7A9AD0 -- CSound::GetVolume().

Exe disasm 0x7A9AD0: `mov eax,[ecx+0x38]; ret` (m_nVolume, int).
Ours src/CSound.cpp:558 returns m_nVolume; offset resolved live from
the build PDB (matches 0x38). returns 'u32' compares all EAX bits so
negative volumes are pinned as two's-complement dwords.
"""
import struct

CASE = {
    'name': 'CSound::GetVolume',
    'short': 'CSound::GetVolume',
    'exe': 0x7A9AD0,
    'ours': '?GetVolume@CSound@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CSound',
    'this_size': 0x64,
    'members': ('m_nVolume',),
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
    m.set_this(off['m_nVolume'],
               struct.pack('<I', inp['vol'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(vol=0),
    'one': dict(vol=1),
    'hundred': dict(vol=100),
    'minus-one': dict(vol=-1),
    'minus-hundred': dict(vol=-100),
    'max-int': dict(vol=0x7FFFFFFF),
    'min-int': dict(vol=-0x80000000),
    'pattern': dict(vol=0x12345678),
}
