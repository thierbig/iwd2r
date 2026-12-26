"""Differential case for CGameAIArea::CompressTime (exe 0x766660;
evidence docs/evidence/766660.md).

  766660  mov al,0x1
  766662  ret 0x4

Returns TRUE as a BOOLEAN; the argument is not read.
"""

CASE = {
    'name': 'CGameAIArea::CompressTime',
    'short': 'CGameAIArea::CompressTime',
    'exe': 0x766660,
    'ours': ('map', '?CompressTime@CGameAIArea@@UAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIArea',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.constant(side, inp, pe, addrs, ctx, CASE, args=1)


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
