"""Differential case for CGameArea::SetApproachingDawn (exe 0x478480;
evidence docs/evidence/478480.md).

  478480  add ecx,0x4cc
  478486  jmp 0x799ca0

Hands m_cInfinity to CInfinity::SetApproachingDawn, which is an empty
function in the exe (0x799CA0 is a lone ret) and in ours.  The exe side runs it
for real: no write and no call may happen on either side.
"""

CASE = {
    'name': 'CGameArea::SetApproachingDawn',
    'short': 'CGameArea::SetApproachingDawn',
    'exe': 0x478480,
    'ours': ('map', '?SetApproachingDawn@CGameArea@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.constant(side, inp, pe, addrs, ctx, CASE)


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
