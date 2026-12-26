"""CRes::Dump (exe 0x77E520).

Forgets the unpacked size, then CDimm::Dump(resource, argument, 0); its answer comes back.

The original:

  0x77E520  mov eax,[esp+0x4]
  0x77E524  push 0x0
  0x77E526  push eax
  0x77E527  mov [ecx+0x1c],0x0
  0x77E52E  push ecx
  0x77E52F  mov ecx,ds:0x8cf6d8
  0x77E535  add ecx,0x542
  0x77E53B  call 0x785c10
  0x77E540  ret 0x4
"""

CASE = {
    'name': 'CRes::Dump',
    'short': 'CRes::Dump',
    'exe': 0x77E520,
    'ours': ('map', '?Dump@CRes@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::Dump', 'dump', 3),),
    'watch': (('m_nResSizeActual', 4), ('nSize', 4)),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'dump_orig': 0x785C10,
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'argument-1': {'args': [1], 'ret': {'CDimm::Dump': 1}},
    'argument-0': {'args': [0], 'ret': {'CDimm::Dump': 0}},
    'argument-other': {'args': [4660], 'ret': {'CDimm::Dump': 4294967295}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
