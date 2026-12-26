"""CRes::Write (exe 0x77E690).

CDimm::WriteResourceWithData(folder, resource, buffer, size): the resource goes in second.

The original:

  0x77E690  mov eax,[esp+0xc]
  0x77E694  mov edx,[esp+0x8]
  0x77E698  push eax
  0x77E699  mov eax,[esp+0x8]
  0x77E69D  push edx
  0x77E69E  push ecx
  0x77E69F  mov ecx,ds:0x8cf6d8
  0x77E6A5  push eax
  0x77E6A6  add ecx,0x542
  0x77E6AC  call 0x789250
  0x77E6B1  ret 0xc
"""

CASE = {
    'name': 'CRes::Write',
    'short': 'CRes::Write',
    'exe': 0x77E690,
    'ours': ('map', '?Write@CRes@@QAEHABVCString@@PAXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'dimm': True,
    'stubs': (('CDimm::WriteResourceWithData', 'write', 4),),
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'write_orig': 0x789250,
        'write_ours': ('map', '?WriteResourceWithData@CDimm@@QAEHABVCString@@PAVCRes@@PAXI@Z'),
    },
    'returns': 'u32',
}

SETS = {
    'write': {'args': [286331153, 572662306, 858993459], 'ret': {'CDimm::WriteResourceWithData': 1}},
    'fails': {'args': [0, 0, 0], 'ret': {'CDimm::WriteResourceWithData': 0}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
