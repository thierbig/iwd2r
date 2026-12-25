"""CResCellHeader::Release (exe 0x77FE40).

CDimm::Release, whose answer comes back, then the parsed state is cleared once nobody demands
the resource any more (count 0 or below). The exe inlines CRes::Release; ours runs it.
DEVIATION kept: ours takes field_20 around the count test; every set also checks that the lock
is given back.

The original:

  0x77FE40  mov eax,ds:0x8cf6d8
  0x77FE45  push esi
  0x77FE46  mov esi,ecx
  0x77FE48  push esi
  0x77FE49  lea ecx,[eax+0x542]
  0x77FE4F  call 0x787ba0
  0x77FE54  mov edx,[esi+0x40]
  0x77FE57  xor ecx,ecx
  0x77FE59  cmp edx,ecx
  0x77FE5B  jg 0x77fe63
  0x77FE5D  mov [esi+0x50],ecx
  0x77FE60  mov [esi+0x54],ecx
  0x77FE63  pop esi
  0x77FE64  ret
"""

CASE = {
    'name': 'CResCellHeader::Release',
    'short': 'CResCellHeader::Release',
    'exe': 0x77FE40,
    'ours': ('map', '?Release@CResCellHeader@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'lock': True,
    'stubs': (('CDimm::Release', 'release', 1),),
    'watch': (('m_bParsed', 4), ('m_pBamHeader', 4), ('m_pBamHeaderCopy', 4), ('m_pFrames', 4),
              ('m_pSequences', 4), ('m_pFrameList', 4)),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'release_orig': 0x787BA0,
        'release_ours': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'still-used': {'mem': {'field_40': 2}, 'ret': {'CDimm::Release': 2}},
    'last': {'mem': {'field_40': 0}, 'ret': {'CDimm::Release': 0}},
    'one-left': {'mem': {'field_40': 1}, 'ret': {'CDimm::Release': 1}},
    'negative': {'mem': {'field_40': -1}, 'ret': {'CDimm::Release': 4294967295}},
    'drops-to-zero': {'mem': {'field_40': 1},
                      'ret': {'CDimm::Release': 0},
                      'then': {'CDimm::Release': {'field_40': 0}}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
