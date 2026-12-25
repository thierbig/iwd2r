"""CResItem::Demand (exe 0x4015B0).

CRes::Demand, then Parse of the data unless the resource is parsed and demanded more than
once; NULL when it is still not parsed. Both callees are stubbed: the data pointer the
loader gives must reach Parse, and the flag Parse leaves decides the answer. GetDemands
runs for real.

The original:

  0x4015B0  push esi
  0x4015B1  push edi
  0x4015B2  mov esi,ecx
  0x4015B4  call 0x77e390
  0x4015B9  mov edi,eax
  0x4015BB  mov eax,[esi+0x5c]
  0x4015BE  test eax,eax
  0x4015C0  je 0x4015ce
  0x4015C2  mov ecx,esi
  0x4015C4  call 0x77e550
  0x4015C9  cmp eax,0x1
  0x4015CC  jg 0x4015e2
  0x4015CE  push edi
  0x4015CF  mov ecx,esi
  0x4015D1  call 0x4016f0
  0x4015D6  mov eax,[esi+0x5c]
  0x4015D9  test eax,eax
  0x4015DB  jne 0x4015e2
  0x4015DD  pop edi
  0x4015DE  xor eax,eax
  0x4015E0  pop esi
  0x4015E1  ret
  0x4015E2  mov eax,edi
  0x4015E4  pop edi
  0x4015E5  pop esi
  0x4015E6  ret
"""

CASE = {
    'name': 'CResItem::Demand',
    'short': 'CResItem::Demand',
    'exe': 0x4015B0,
    'ours': ('map', '?Demand@CResItem@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'stubs': (('CRes::Demand', 'demand', 0), ('CResItem::Parse', 'parse', 1)),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'parse_orig': 0x4016F0,
        'parse_ours': ('map', '?Parse@CResItem@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'then': {'CResItem::Parse': {'m_bParsed': 1}},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResItem::Parse': {'m_bParsed': 1}},
                     'blk': {'data': {}}},
    'fresh-bad-file': {'mem': {'m_bParsed': 0, 'field_40': 1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResItem::Parse': {}},
                       'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'then': {'CResItem::Parse': {}},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'then': {'CResItem::Parse': {}},
               'blk': {'data': {}}},
    'shared-moved': {'mem': {'m_bParsed': 1, 'field_40': 2},
                     'ret': {'CRes::Demand': ('@data', 16)},
                     'then': {'CResItem::Parse': {}},
                     'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'then': {'CResItem::Parse': {'m_bParsed': 1}},
                    'blk': {'data': {}}},
    'count-0': {'mem': {'m_bParsed': 1, 'field_40': 0},
                'ret': {'CRes::Demand': '@data'},
                'then': {'CResItem::Parse': {'m_bParsed': 1}},
                'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResItem::Parse': {'m_bParsed': 1}},
                       'blk': {'data': {}}},
    'count-high': {'mem': {'m_bParsed': 1, 'field_40': 2147483647},
                   'ret': {'CRes::Demand': '@data'},
                   'then': {'CResItem::Parse': {}},
                   'blk': {'data': {}}},
    'parse-clears': {'mem': {'m_bParsed': 1, 'field_40': 1},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResItem::Parse': {'m_bParsed': 0}},
                     'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
