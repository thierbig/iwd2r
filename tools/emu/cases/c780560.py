"""CResMosaic::Demand (exe 0x780560).

CRes::Demand, then Parse of the data unless the resource is parsed and demanded more than
once; NULL when it is still not parsed. Both callees are stubbed: the data pointer the
loader gives must reach Parse, and the flag Parse leaves decides the answer. GetDemands
runs for real.
DEVIATION kept: ours holds field_20 from the count test to the end; every set also checks
that the lock is given back.

The original:

  0x780560  push esi
  0x780561  push edi
  0x780562  mov esi,ecx
  0x780564  call 0x77e390
  0x780569  mov edi,eax
  0x78056B  mov eax,[esi+0x60]
  0x78056E  test eax,eax
  0x780570  je 0x780578
  0x780572  cmp [esi+0x40],0x1
  0x780576  jg 0x78058c
  0x780578  push edi
  0x780579  mov ecx,esi
  0x78057B  call 0x7805d0
  0x780580  mov eax,[esi+0x60]
  0x780583  test eax,eax
  0x780585  jne 0x78058c
  0x780587  pop edi
  0x780588  xor eax,eax
  0x78058A  pop esi
  0x78058B  ret
  0x78058C  mov eax,edi
  0x78058E  pop edi
  0x78058F  pop esi
  0x780590  ret
"""

CASE = {
    'name': 'CResMosaic::Demand',
    'short': 'CResMosaic::Demand',
    'exe': 0x780560,
    'ours': ('map', '?Demand@CResMosaic@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'lock': True,
    'stubs': (('CRes::Demand', 'demand', 0), ('CResMosaic::Parse', 'parse', 1)),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'parse_orig': 0x7805D0,
        'parse_ours': ('map', '?Parse@CResMosaic@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'then': {'CResMosaic::Parse': {'m_bParsed': 1}},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResMosaic::Parse': {'m_bParsed': 1}},
                     'blk': {'data': {}}},
    'fresh-bad-file': {'mem': {'m_bParsed': 0, 'field_40': 1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResMosaic::Parse': {}},
                       'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'then': {'CResMosaic::Parse': {}},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'then': {'CResMosaic::Parse': {}},
               'blk': {'data': {}}},
    'shared-moved': {'mem': {'m_bParsed': 1, 'field_40': 2},
                     'ret': {'CRes::Demand': ('@data', 16)},
                     'then': {'CResMosaic::Parse': {}},
                     'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'then': {'CResMosaic::Parse': {'m_bParsed': 1}},
                    'blk': {'data': {}}},
    'count-0': {'mem': {'m_bParsed': 1, 'field_40': 0},
                'ret': {'CRes::Demand': '@data'},
                'then': {'CResMosaic::Parse': {'m_bParsed': 1}},
                'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResMosaic::Parse': {'m_bParsed': 1}},
                       'blk': {'data': {}}},
    'count-high': {'mem': {'m_bParsed': 1, 'field_40': 2147483647},
                   'ret': {'CRes::Demand': '@data'},
                   'then': {'CResMosaic::Parse': {}},
                   'blk': {'data': {}}},
    'parse-clears': {'mem': {'m_bParsed': 1, 'field_40': 1},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResMosaic::Parse': {'m_bParsed': 0}},
                     'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
