"""CResCHR::Demand (exe 0x402270).

CRes::Demand, then Parse of the data unless the resource is parsed and demanded more than
once; NULL when it is still not parsed. Both callees are stubbed: the data pointer the
loader gives must reach Parse, and the flag Parse leaves decides the answer. GetDemands
runs for real.

The original:

  0x402270  push esi
  0x402271  push edi
  0x402272  mov esi,ecx
  0x402274  call 0x77e390
  0x402279  mov edi,eax
  0x40227B  mov eax,[esi+0x50]
  0x40227E  test eax,eax
  0x402280  je 0x40228e
  0x402282  mov ecx,esi
  0x402284  call 0x77e550
  0x402289  cmp eax,0x1
  0x40228C  jg 0x4022a2
  0x40228E  push edi
  0x40228F  mov ecx,esi
  0x402291  call 0x4022e0
  0x402296  mov eax,[esi+0x50]
  0x402299  test eax,eax
  0x40229B  jne 0x4022a2
  0x40229D  pop edi
  0x40229E  xor eax,eax
  0x4022A0  pop esi
  0x4022A1  ret
  0x4022A2  mov eax,edi
  0x4022A4  pop edi
  0x4022A5  pop esi
  0x4022A6  ret
"""

CASE = {
    'name': 'CResCHR::Demand',
    'short': 'CResCHR::Demand',
    'exe': 0x402270,
    'ours': ('map', '?Demand@CResCHR@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCHR',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'stubs': (('CRes::Demand', 'demand', 0), ('CResCHR::Parse', 'parse', 1)),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'parse_orig': 0x4022E0,
        'parse_ours': ('map', '?Parse@CResCHR@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'then': {'CResCHR::Parse': {'m_bParsed': 1}},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCHR::Parse': {'m_bParsed': 1}},
                     'blk': {'data': {}}},
    'fresh-bad-file': {'mem': {'m_bParsed': 0, 'field_40': 1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCHR::Parse': {}},
                       'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'then': {'CResCHR::Parse': {}},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'then': {'CResCHR::Parse': {}},
               'blk': {'data': {}}},
    'shared-moved': {'mem': {'m_bParsed': 1, 'field_40': 2},
                     'ret': {'CRes::Demand': ('@data', 16)},
                     'then': {'CResCHR::Parse': {}},
                     'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'then': {'CResCHR::Parse': {'m_bParsed': 1}},
                    'blk': {'data': {}}},
    'count-0': {'mem': {'m_bParsed': 1, 'field_40': 0},
                'ret': {'CRes::Demand': '@data'},
                'then': {'CResCHR::Parse': {'m_bParsed': 1}},
                'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCHR::Parse': {'m_bParsed': 1}},
                       'blk': {'data': {}}},
    'count-high': {'mem': {'m_bParsed': 1, 'field_40': 2147483647},
                   'ret': {'CRes::Demand': '@data'},
                   'then': {'CResCHR::Parse': {}},
                   'blk': {'data': {}}},
    'parse-clears': {'mem': {'m_bParsed': 1, 'field_40': 1},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCHR::Parse': {'m_bParsed': 0}},
                     'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
