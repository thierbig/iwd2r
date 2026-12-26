"""Differential case for CGameObject::GetNextWaypoint (exe 0x44CB80;
evidence docs/evidence/44CB80.md).

  44cb80  mov edx,DWORD PTR [ecx+0x6]
  44cb83  mov eax,DWORD PTR [esp+0x4]
  44cb87  mov DWORD PTR [eax],edx
  44cb89  mov ecx,DWORD PTR [ecx+0xa]
  44cb8c  mov DWORD PTR [eax+0x4],ecx
  44cb8f  ret 0x4

Copies m_pos to the caller.
"""

CASE = {
    'name': 'CGameObject::GetNextWaypoint',
    'short': 'CGameObject::GetNextWaypoint',
    'exe': 0x44CB80,
    'ours': ('map', '?GetNextWaypoint@CGameObject@@UAEXPAVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': ('m_pos',),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('pt', accessor.noise(12, 7))])
    accessor.plant(m, ctx['off'][side]['m_pos'], inp['x'])
    accessor.plant(m, ctx['off'][side]['m_pos'] + 4, inp['y'])
    return m


SETS = {
    'origin': {'x': 0, 'y': 0},
    'point': {'x': 1234, 'y': 567},
    'negative': {'x': -5, 'y': -70000},
}
