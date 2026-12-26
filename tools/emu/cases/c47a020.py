"""Differential case for CAreaFile::GetData (exe 0x47A020;
evidence docs/evidence/47A020.md).

  47a020  mov ecx,DWORD PTR [ecx+0x4]
  47a023  test ecx,ecx
  47a025  jne 0x47a02a
  47a027  xor eax,eax
  47a029  ret
  47a02a  jmp 0x402530

NULL resource: returns NULL.  Otherwise returns pRes->Demand().  pRes is a
member of the CResHelper template base, which has no header offset comment, so
the exe offset is the 4 of the first instruction.
"""

CASE = {
    'name': 'CAreaFile::GetData',
    'short': 'CAreaFile::GetData',
    'exe': 0x47A020,
    'ours': ('map', '?GetData@CAreaFile@@QAEPAEXZ'),
    'convention': 'thiscall',
    'this_class': 'CAreaFile',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x402530,
        'callee_ours': ('map', '?Demand@CResArea@@QAEPAXXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    accessor.show(m, 4 if side == 'orig' else ctx['off'][side]['pRes'], accessor.SENTINEL if inp['set'] else 0)
    accessor.stub(m, 'CResArea::Demand', addrs['callee_' + side], nargs=0, ret=inp.get('ret', 0))
    return m


SETS = {
    'null': {'set': False},
    'zero': {'set': True, 'ret': 0},
    'one': {'set': True, 'ret': 1},
    'pattern': {'set': True, 'ret': 0x8765A5A5},
}
