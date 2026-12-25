"""CRes::SetPriority (exe 0x77E670).

Passes the resource and the new priority on to CDimm::SetNewPriority.

The original:

  0x77E670  mov eax,[esp+0x4]
  0x77E674  push eax
  0x77E675  push ecx
  0x77E676  mov ecx,ds:0x8cf6d8
  0x77E67C  add ecx,0x542
  0x77E682  call 0x788be0
  0x77E687  ret 0x4
"""

CASE = {
    'name': 'CRes::SetPriority',
    'short': 'CRes::SetPriority',
    'exe': 0x77E670,
    'ours': ('map', '?SetPriority@CRes@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::SetNewPriority', 'prio', 2),),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'prio_orig': 0x788BE0,
        'prio_ours': ('map', '?SetNewPriority@CDimm@@QAEXPAVCRes@@I@Z'),
    },
    'returns': 'void',
}

SETS = {
    'two': {'args': [2]},
    'high': {'args': [4294967295]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
