"""Differential case for CGameArea::ExitSpawn (exe 0x47A140;
evidence docs/evidence/47A140.md).

  47a140  mov eax,ecx
  47a142  mov ecx,DWORD PTR [eax+0xb12]
  47a148  test ecx,ecx
  47a14a  je 0x47a153
  47a14c  push eax
  47a14d  call 0x7687a0
  47a152  ret
  47a153  xor eax,eax
  47a155  ret

NULL mpSpawner: returns 0.  Otherwise returns mpSpawner->ExitSpawn(this).
"""

CASE = {
    'name': 'CGameArea::ExitSpawn',
    'short': 'CGameArea::ExitSpawn',
    'exe': 0x47A140,
    'ours': ('map', '?ExitSpawn@CGameArea@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB1C,
    'members': ('mpSpawner',),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x7687A0,
        'callee_ours': ('map', '?ExitSpawn@CSpawnFile@@QAEHPAVCGameArea@@@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    accessor.show(m, ctx['off'][side]['mpSpawner'], accessor.SENTINEL if inp['set'] else 0)
    accessor.stub(m, 'CSpawnFile::ExitSpawn', addrs['callee_' + side], nargs=1, ret=inp.get('ret', 0))
    return m


SETS = {
    'null': {'set': False},
    'zero': {'set': True, 'ret': 0},
    'one': {'set': True, 'ret': 1},
    'pattern': {'set': True, 'ret': 0x8765A5A5},
}
