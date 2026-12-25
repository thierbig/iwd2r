"""CResCRE::Demand (exe 0x401F10).

CRes::Demand, then Parse of the data unless the resource is parsed and demanded more than
once; NULL when it is still not parsed. Both callees are stubbed: the data pointer the
loader gives must reach Parse, and the flag Parse leaves decides the answer. GetDemands
runs for real.

The original:

  0x401F10  push esi
  0x401F11  push edi
  0x401F12  mov esi,ecx
  0x401F14  call 0x77e390
  0x401F19  mov edi,eax
  0x401F1B  mov eax,[esi+0x50]
  0x401F1E  test eax,eax
  0x401F20  je 0x401f2e
  0x401F22  mov ecx,esi
  0x401F24  call 0x77e550
  0x401F29  cmp eax,0x1
  0x401F2C  jg 0x401f42
  0x401F2E  push edi
  0x401F2F  mov ecx,esi
  0x401F31  call 0x401f50
  0x401F36  mov eax,[esi+0x50]
  0x401F39  test eax,eax
  0x401F3B  jne 0x401f42
  0x401F3D  pop edi
  0x401F3E  xor eax,eax
  0x401F40  pop esi
  0x401F41  ret
  0x401F42  mov eax,edi
  0x401F44  pop edi
  0x401F45  pop esi
  0x401F46  ret
"""

CASE = {
    'name': 'CResCRE::Demand',
    'short': 'CResCRE::Demand',
    'exe': 0x401F10,
    'ours': ('map', '?Demand@CResCRE@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCRE',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'stubs': (('CRes::Demand', 'demand', 0), ('CResCRE::Parse', 'parse', 1)),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'parse_orig': 0x401F50,
        'parse_ours': ('map', '?Parse@CResCRE@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'then': {'CResCRE::Parse': {'m_bParsed': 1}},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCRE::Parse': {'m_bParsed': 1}},
                     'blk': {'data': {}}},
    'fresh-bad-file': {'mem': {'m_bParsed': 0, 'field_40': 1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCRE::Parse': {}},
                       'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'then': {'CResCRE::Parse': {}},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'then': {'CResCRE::Parse': {}},
               'blk': {'data': {}}},
    'shared-moved': {'mem': {'m_bParsed': 1, 'field_40': 2},
                     'ret': {'CRes::Demand': ('@data', 16)},
                     'then': {'CResCRE::Parse': {}},
                     'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'then': {'CResCRE::Parse': {'m_bParsed': 1}},
                    'blk': {'data': {}}},
    'count-0': {'mem': {'m_bParsed': 1, 'field_40': 0},
                'ret': {'CRes::Demand': '@data'},
                'then': {'CResCRE::Parse': {'m_bParsed': 1}},
                'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCRE::Parse': {'m_bParsed': 1}},
                       'blk': {'data': {}}},
    'count-high': {'mem': {'m_bParsed': 1, 'field_40': 2147483647},
                   'ret': {'CRes::Demand': '@data'},
                   'then': {'CResCRE::Parse': {}},
                   'blk': {'data': {}}},
    'parse-clears': {'mem': {'m_bParsed': 1, 'field_40': 1},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCRE::Parse': {'m_bParsed': 0}},
                     'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
