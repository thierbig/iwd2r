"""CResMosaic::Release (exe 0x7805A0).

CDimm::Release, whose answer comes back, then the parsed state is cleared once nobody demands
the resource any more (count 0 or below). The exe inlines CRes::Release; ours runs it.
DEVIATION kept: ours takes field_20 around the count test; every set also checks that the lock
is given back.

The original:

  0x7805A0  mov eax,ds:0x8cf6d8
  0x7805A5  push esi
  0x7805A6  mov esi,ecx
  0x7805A8  push esi
  0x7805A9  lea ecx,[eax+0x542]
  0x7805AF  call 0x787ba0
  0x7805B4  mov edx,[esi+0x40]
  0x7805B7  xor ecx,ecx
  0x7805B9  cmp edx,ecx
  0x7805BB  jg 0x7805c9
  0x7805BD  mov [esi+0x60],ecx
  0x7805C0  mov [esi+0x50],ecx
  0x7805C3  mov [esi+0x54],ecx
  0x7805C6  mov [esi+0x5c],ecx
  0x7805C9  pop esi
  0x7805CA  ret
"""

CASE = {
    'name': 'CResMosaic::Release',
    'short': 'CResMosaic::Release',
    'exe': 0x7805A0,
    'ours': ('map', '?Release@CResMosaic@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x64,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'lock': True,
    'stubs': (('CDimm::Release', 'release', 1),),
    'watch': (('m_pHeader', 4), ('m_pPalettes', 4), ('m_pTileData', 4), ('m_pOffsets', 4),
              ('m_bParsed', 4)),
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
