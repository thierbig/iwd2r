"""CRes::Release (exe 0x77E5F0).

Passes on to CDimm::Release: cDimm of the main object is the receiver, the resource the argument, and its answer comes back.

The original:

  0x77E5F0  mov eax,ds:0x8cf6d8
  0x77E5F5  push ecx
  0x77E5F6  lea ecx,[eax+0x542]
  0x77E5FC  call 0x787ba0
  0x77E601  ret
"""

CASE = {
    'name': 'CRes::Release',
    'short': 'CRes::Release',
    'exe': 0x77E5F0,
    'ours': ('map', '?Release@CRes@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::Release', 'release', 1),),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'release_orig': 0x787BA0,
        'release_ours': ('map', '?Release@CDimm@@QAEHPAVCRes@@@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'answer-0': {'ret': {'CDimm::Release': 0}},
    'answer-1': {'ret': {'CDimm::Release': 1}},
    'answer-2': {'ret': {'CDimm::Release': 4294967294}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
