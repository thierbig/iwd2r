"""Differential case for CGameObject::CanSaveGame (exe 0x44CBC0;
evidence docs/evidence/44CBC0.md).

  44cbc0  mov eax,DWORD PTR [esp+0x4]
  44cbc4  mov DWORD PTR [eax],0x4076
  44cbca  xor al,al
  44cbcc  ret 0x4

Writes string 16502 (0x4076) to the caller and returns FALSE.
"""

CASE = {
    'name': 'CGameObject::CanSaveGame',
    'short': 'CGameObject::CanSaveGame',
    'exe': 0x44CBC0,
    'ours': ('map', '?CanSaveGame@CGameObject@@UAEEAAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject',
    'this_size': 0x70,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                            args=[('strError', accessor.noise(8, 7))])


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
