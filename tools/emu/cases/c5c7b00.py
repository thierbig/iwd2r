"""Differential case for CAreaFile::ReleaseData (exe 0x5C7B00;
evidence docs/evidence/5C7B00.md).

  5c7b00  mov ecx,DWORD PTR [ecx+0x4]
  5c7b03  test ecx,ecx
  5c7b05  je 0x5c7b0c
  5c7b07  call 0x4022b0
  5c7b0c  ret 0x4

NULL resource: nothing.  Otherwise pRes->Release().  The exe takes one stack
argument it never reads (ret 4; its callers push 0); ours declares none.  pRes
is a member of the CResHelper template base, which has no header offset comment,
so the exe offset is the 4 of the first instruction.
"""

CASE = {
    'name': 'CAreaFile::ReleaseData',
    'short': 'CAreaFile::ReleaseData',
    'exe': 0x5C7B00,
    'ours': ('map', '?ReleaseData@CAreaFile@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CAreaFile',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x4022B0,
        'callee_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('unused', 0x5A5A5A5A)])
    accessor.show(m, 4 if side == 'orig' else ctx['off'][side]['pRes'], accessor.SENTINEL if inp['set'] else 0)
    accessor.stub(m, 'CRes::Release', addrs['callee_' + side], nargs=0, ret=inp.get('ret', 0))
    return m


SETS = {
    'null': {'set': False},
    'zero': {'set': True, 'ret': 0},
    'one': {'set': True, 'ret': 1},
    'pattern': {'set': True, 'ret': 0x8765A5A5},
}
