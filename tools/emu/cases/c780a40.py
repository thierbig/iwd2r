"""CResText::Release (exe 0x780A40).

CDimm::Release, whose answer comes back, then the parsed state is cleared once nobody demands
the resource any more (count 0 or below). The exe inlines CRes::Release; ours runs it.

The original:

  0x780A40  mov eax,ds:0x8cf6d8
  0x780A45  push esi
  0x780A46  mov esi,ecx
  0x780A48  push esi
  0x780A49  lea ecx,[eax+0x542]
  0x780A4F  call 0x787ba0
  0x780A54  mov ecx,[esi+0x40]
  0x780A57  test ecx,ecx
  0x780A59  jg 0x780a62
  0x780A5B  mov [esi+0x50],0x0
  0x780A62  pop esi
  0x780A63  ret
"""

CASE = {
    'name': 'CResText::Release',
    'short': 'CResText::Release',
    'exe': 0x780A40,
    'ours': ('map', '?Release@CResText@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResText',
    'this_size': 0x58,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::Release', 'release', 1),),
    'watch': (('m_bParsed', 4), ('field_54', 4)),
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
