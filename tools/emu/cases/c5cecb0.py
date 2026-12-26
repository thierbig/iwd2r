"""Differential case for CInfinity::GetViewPosition (exe 0x5CECB0;
evidence docs/evidence/5CECB0.md).

  5cecb0  mov eax,DWORD PTR [ecx+0x40]
  5cecb3  mov edx,DWORD PTR [esp+0x4]
  5cecb7  mov DWORD PTR [edx],eax
  5cecb9  mov eax,DWORD PTR [ecx+0x44]
  5cecbc  mov ecx,DWORD PTR [esp+0x8]
  5cecc0  mov DWORD PTR [ecx],eax
  5cecc2  ret 0x8

Copies nNewX and nNewY to the caller.
"""

CASE = {
    'name': 'CInfinity::GetViewPosition',
    'short': 'CInfinity::GetViewPosition',
    'exe': 0x5CECB0,
    'ours': ('map', '?GetViewPosition@CInfinity@@QAEXAAH0@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2A0,
    'members': ('nNewX', 'nNewY'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('x', bytes(4)), ('y', bytes(4))])
    accessor.plant(m, ctx['off'][side]['nNewX'], inp['x'])
    accessor.plant(m, ctx['off'][side]['nNewY'], inp['y'])
    return m


SETS = {
    'origin': {'x': 0, 'y': 0},
    'point': {'x': 1234, 'y': 567},
    'negative': {'x': -5, 'y': -70000},
}
