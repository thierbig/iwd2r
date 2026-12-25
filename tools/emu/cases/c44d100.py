"""Differential case for CGameAIBase::GetVisibleTerrainTable (exe 0x44D100;
evidence docs/evidence/44D100.md).

  44d100  mov eax,0x84c514
  44d105  ret

Returns DEFAULT_VISIBLE_TERRAIN_TABLE.  The pointer goes through the sentinel
table (each image keeps its own copy), and the 16 bytes behind it are compared.
"""

CASE = {
    'name': 'CGameAIBase::GetVisibleTerrainTable',
    'short': 'CGameAIBase::GetVisibleTerrainTable',
    'exe': 0x44D100,
    'ours': ('map', '?GetVisibleTerrainTable@CGameAIBase@@UAEPBEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {
        'table_orig': 0x84C514,
        'table_ours': ('map', '?DEFAULT_VISIBLE_TERRAIN_TABLE@CGameObject@@2QBEB'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    table = addrs['table_orig' if side == 'orig' else 'table_ours']
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'],
                         sents={'DEFAULT_VISIBLE_TERRAIN_TABLE': table})
    m.at_end.append(lambda: ('terrain costs', [bytes(m.uc.mem_read(m.ret, 16)).hex()]))
    return m


SETS = {
    'noise-1': {'seed': 1},
    'noise-2': {'seed': 2},
}
