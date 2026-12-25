"""Differential case for CGameAIBase::GetTerrainTable (exe 0x44D110;
evidence docs/evidence/44D110.md).

  44d110  mov eax,0x84c524
  44d115  ret

Returns DEFAULT_TERRAIN_TABLE.  The pointer goes through the sentinel
table (each image keeps its own copy), and the 16 bytes behind it are compared.
"""

CASE = {
    'name': 'CGameAIBase::GetTerrainTable',
    'short': 'CGameAIBase::GetTerrainTable',
    'exe': 0x44D110,
    'ours': ('map', '?GetTerrainTable@CGameAIBase@@UAEPBEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {
        'table_orig': 0x84C524,
        'table_ours': ('map', '?DEFAULT_TERRAIN_TABLE@CGameObject@@2QBEB'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    table = addrs['table_orig' if side == 'orig' else 'table_ours']
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                         sents={'DEFAULT_TERRAIN_TABLE': table})
    m.at_end.append(lambda: ('terrain costs', [bytes(m.uc.mem_read(m.ret, 16)).hex()]))
    return m


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
