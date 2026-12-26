"""Differential case for CNamedCreatureVariableHash::Marshal (exe 0x551350;
evidence docs/evidence/551350.md).

  551350  mov eax,DWORD PTR [esp+0x8]
  551354  mov ecx,DWORD PTR [esp+0x4]
  551358  mov WORD PTR [eax],0x0
  55135d  mov DWORD PTR [ecx],0x0
  551363  ret 0x8

Hands back an empty list: *pList = NULL, *pCount = 0 (a WORD, so the two bytes
behind the count must stay).
"""

CASE = {
    'name': 'CNamedCreatureVariableHash::Marshal',
    'short': 'CNamedCreatureVariableHash::Marshal',
    'exe': 0x551350,
    'ours': ('map', '?Marshal@CNamedCreatureVariableHash@@UAEXPAPAVCVariable@@PAG@Z'),
    'convention': 'thiscall',
    'this_class': 'CNamedCreatureVariableHash',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                            args=[('pList', accessor.noise(8, 7)), ('pCount', accessor.noise(4, 8))])


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
