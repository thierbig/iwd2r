"""CRes::CancelRequest (exe 0x77E370).

Passes on to CDimm::CancelRequest: cDimm of the main object is the receiver, the resource the argument, and its answer comes back.

The original:

  0x77E370  mov eax,ds:0x8cf6d8
  0x77E375  push ecx
  0x77E376  lea ecx,[eax+0x542]
  0x77E37C  call 0x782550
  0x77E381  ret
"""

CASE = {
    'name': 'CRes::CancelRequest',
    'short': 'CRes::CancelRequest',
    'exe': 0x77E370,
    'ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::CancelRequest', 'cancel', 1),),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cancel_orig': 0x782550,
        'cancel_ours': ('map', '?CancelRequest@CDimm@@QAEHPAVCRes@@@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'answer-0': {'ret': {'CDimm::CancelRequest': 0}},
    'answer-1': {'ret': {'CDimm::CancelRequest': 1}},
    'answer-2': {'ret': {'CDimm::CancelRequest': 4294967294}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
