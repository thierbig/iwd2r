"""Differential case for CVRamPool::CVRamPool (exe 0x5CBDF0;
evidence docs/evidence/5CBDF0.md).

  5cbdf0  mov eax,ecx
  5cbdf2  xor ecx,ecx
  5cbdf4  mov DWORD PTR [eax],ecx
  5cbdf6  mov DWORD PTR [eax+0x8],ecx
  5cbdf9  mov DWORD PTR [eax+0x4],ecx
  5cbdfc  ret

Zeroes the three members and returns this.
"""

CASE = {
    'name': 'CVRamPool::CVRamPool',
    'short': 'CVRamPool::CVRamPool',
    'exe': 0x5CBDF0,
    'ours': ('map', '??0CVRamPool@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CVRamPool',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    return accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'])


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
