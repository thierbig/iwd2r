"""CRes::Request (exe 0x77E610).

Passes on to CDimm::Request: cDimm of the main object is the receiver, the resource the argument, and its answer comes back.

The original:

  0x77E610  mov eax,ds:0x8cf6d8
  0x77E615  push ecx
  0x77E616  lea ecx,[eax+0x542]
  0x77E61C  call 0x787f20
  0x77E621  ret
"""

CASE = {
    'name': 'CRes::Request',
    'short': 'CRes::Request',
    'exe': 0x77E610,
    'ours': ('map', '?Request@CRes@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::Request', 'request', 1),),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'request_orig': 0x787F20,
        'request_ours': ('map', '?Request@CDimm@@QAEHPAVCRes@@@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'answer-0': {'ret': {'CDimm::Request': 0}},
    'answer-1': {'ret': {'CDimm::Request': 1}},
    'answer-2': {'ret': {'CDimm::Request': 4294967294}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
