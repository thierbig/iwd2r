"""CResINI::Demand (exe 0x4029B0).

CRes::Demand, then the flag is set when there is data; an INI file has no header to check.
Ours keeps the parse out of line (CResINI::Parse) and runs it for real.

The original:

  0x4029B0  push esi
  0x4029B1  push edi
  0x4029B2  mov esi,ecx
  0x4029B4  call 0x77e390
  0x4029B9  mov edi,eax
  0x4029BB  mov eax,[esi+0x50]
  0x4029BE  test eax,eax
  0x4029C0  je 0x4029ce
  0x4029C2  mov ecx,esi
  0x4029C4  call 0x77e550
  0x4029C9  cmp eax,0x1
  0x4029CC  jg 0x4029de
  0x4029CE  test edi,edi
  0x4029D0  jne 0x4029d7
  0x4029D2  pop edi
  0x4029D3  xor eax,eax
  0x4029D5  pop esi
  0x4029D6  ret
  0x4029D7  mov [esi+0x50],0x1
  0x4029DE  mov eax,edi
  0x4029E0  pop edi
  0x4029E1  pop esi
  0x4029E2  ret
"""

CASE = {
    'name': 'CResINI::Demand',
    'short': 'CResINI::Demand',
    'exe': 0x4029B0,
    'ours': ('map', '?Demand@CResINI@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResINI',
    'this_size': 0x54,
    'members': (),
    'field_mapped': False,
    'stubs': (('CRes::Demand', 'demand', 0),),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'blk': {'data': {}}},
    'shared-no-data': {'mem': {'m_bParsed': 1, 'field_40': 2},
                       'ret': {'CRes::Demand': 0},
                       'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'blk': {'data': {}}},
    'alone-no-data': {'mem': {'m_bParsed': 1, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'blk': {'data': {}}},
    'flag-other': {'mem': {'m_bParsed': 1280, 'field_40': 1},
                   'ret': {'CRes::Demand': '@data'},
                   'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
