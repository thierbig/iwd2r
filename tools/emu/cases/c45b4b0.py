"""Differential case for CAITrigger::GetInt1 (exe 0x45B4B0;
evidence docs/evidence/45B4B0.md).

  45b4b0  mov eax,DWORD PTR [ecx+0x46]
  45b4b3  ret

Returns m_specific2 (LONG).  Every other byte of the receiver is noise.
"""
CASE = {
    'name': 'CAITrigger::GetInt1',
    'short': 'CAITrigger::GetInt1',
    'exe': 0x45B4B0,
    # friendly map form: the current tree's header says LONG (J) but the
    # on-disk build's obj still carries the older int (H) decoration;
    # _map_matches wildcards the suffix so either build resolves.
    'ours': ('map', 'CAITrigger::GetInt1'),
    'convention': 'thiscall',
    'this_class': 'CAITrigger',
    'this_size': 0x56,           # exe sizeof, pinned by src/CAITrigger.h:282
    'members': ('m_specific2',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.getter(side, inp, pe, addrs, ctx, CASE, 'm_specific2')


SETS = {
    'zero': {'value': 0},
    'one': {'value': 1},
    'max': {'value': 0x7FFFFFFF},
    'min': {'value': 0x80000000},
    'minus-one': {'value': 0xFFFFFFFF},
    'pattern': {'value': 0x12345678, 'seed': 2},
}
