"""CResCellHeader::Demand (exe 0x77FD60).

CRes::Demand, then Parse of the data unless the resource is parsed and demanded more than
once; NULL when it is still not parsed. Both callees are stubbed: the data pointer the
loader gives must reach Parse, and the flag Parse leaves decides the answer. GetDemands
runs for real.
DEVIATION kept: ours holds field_20 from the count test to the end; every set also checks
that the lock is given back.

The original:

  0x77FD60  push esi
  0x77FD61  push edi
  0x77FD62  mov esi,ecx
  0x77FD64  call 0x77e390
  0x77FD69  mov edi,eax
  0x77FD6B  mov eax,[esi+0x50]
  0x77FD6E  test eax,eax
  0x77FD70  je 0x77fd78
  0x77FD72  cmp [esi+0x40],0x1
  0x77FD76  jg 0x77fd8c
  0x77FD78  push edi
  0x77FD79  mov ecx,esi
  0x77FD7B  call 0x77ff50
  0x77FD80  mov eax,[esi+0x50]
  0x77FD83  test eax,eax
  0x77FD85  jne 0x77fd8c
  0x77FD87  pop edi
  0x77FD88  xor eax,eax
  0x77FD8A  pop esi
  0x77FD8B  ret
  0x77FD8C  mov eax,edi
  0x77FD8E  pop edi
  0x77FD8F  pop esi
  0x77FD90  ret
"""

CASE = {
    'name': 'CResCellHeader::Demand',
    'short': 'CResCellHeader::Demand',
    'exe': 0x77FD60,
    'ours': ('map', '?Demand@CResCellHeader@@QAEPAXXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'lock': True,
    'stubs': (('CRes::Demand', 'demand', 0), ('CResCellHeader::Parse', 'parse', 1)),
    'watch': (('m_bParsed', 4),),
    'extra': {
        'demand_orig': 0x77E390,
        'demand_ours': ('map', '?Demand@CRes@@QAEPAXXZ'),
        'parse_orig': 0x77FF50,
        'parse_ours': ('map', '?Parse@CResCellHeader@@QAEHPAX@Z'),
    },
    'returns': 'ptr',
}

SETS = {
    'fresh': {'mem': {'m_bParsed': 0, 'field_40': 1},
              'ret': {'CRes::Demand': '@data'},
              'then': {'CResCellHeader::Parse': {'m_bParsed': 1}},
              'blk': {'data': {}}},
    'fresh-shared': {'mem': {'m_bParsed': 0, 'field_40': 4},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCellHeader::Parse': {'m_bParsed': 1}},
                     'blk': {'data': {}}},
    'fresh-bad-file': {'mem': {'m_bParsed': 0, 'field_40': 1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCellHeader::Parse': {}},
                       'blk': {'data': {}}},
    'fresh-no-data': {'mem': {'m_bParsed': 0, 'field_40': 1},
                      'ret': {'CRes::Demand': 0},
                      'then': {'CResCellHeader::Parse': {}},
                      'blk': {'data': {}}},
    'shared': {'mem': {'m_bParsed': 1, 'field_40': 2},
               'ret': {'CRes::Demand': '@data'},
               'then': {'CResCellHeader::Parse': {}},
               'blk': {'data': {}}},
    'shared-moved': {'mem': {'m_bParsed': 1, 'field_40': 2},
                     'ret': {'CRes::Demand': ('@data', 16)},
                     'then': {'CResCellHeader::Parse': {}},
                     'blk': {'data': {}}},
    'alone-again': {'mem': {'m_bParsed': 1, 'field_40': 1},
                    'ret': {'CRes::Demand': '@data'},
                    'then': {'CResCellHeader::Parse': {'m_bParsed': 1}},
                    'blk': {'data': {}}},
    'count-0': {'mem': {'m_bParsed': 1, 'field_40': 0},
                'ret': {'CRes::Demand': '@data'},
                'then': {'CResCellHeader::Parse': {'m_bParsed': 1}},
                'blk': {'data': {}}},
    'count-negative': {'mem': {'m_bParsed': 1, 'field_40': -1},
                       'ret': {'CRes::Demand': '@data'},
                       'then': {'CResCellHeader::Parse': {'m_bParsed': 1}},
                       'blk': {'data': {}}},
    'count-high': {'mem': {'m_bParsed': 1, 'field_40': 2147483647},
                   'ret': {'CRes::Demand': '@data'},
                   'then': {'CResCellHeader::Parse': {}},
                   'blk': {'data': {}}},
    'parse-clears': {'mem': {'m_bParsed': 1, 'field_40': 1},
                     'ret': {'CRes::Demand': '@data'},
                     'then': {'CResCellHeader::Parse': {'m_bParsed': 0}},
                     'blk': {'data': {}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
