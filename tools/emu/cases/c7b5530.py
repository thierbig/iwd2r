"""Differential case for CWarp::SelectEngine (exe 0x7B5530;
evidence docs/evidence/7B5530.md).

  7b5530  mov ecx,DWORD PTR ds:0x8cf6d8
  7b5536  mov edx,DWORD PTR [esp+0x4]
  7b553a  push edx
  7b553b  mov eax,DWORD PTR [ecx]
  7b553d  call DWORD PTR [eax+0x98]
  7b5543  ret 0x4

Calls the virtual SelectEngine of g_pChitin (vtable +0x98) with the engine it
was given.  Every slot of the table has its own address, so another slot is
another call.
"""

CASE = {
    'name': 'CWarp::SelectEngine',
    'short': 'CWarp::SelectEngine',
    'exe': 0x7B5530,
    'ours': ('map', '?SelectEngine@CWarp@@UAEXPAV1@@Z'),
    'convention': 'thiscall',
    'this_class': 'CWarp',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    from machine import blk_alloc
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('pWarp', accessor.SENTINEL if inp['warp'] else 0)])
    chitin = blk_alloc(0x10)
    table, slots = accessor.vtable(m, 0x40)
    accessor.poke(m, addrs['chitin_' + side], chitin.to_bytes(4, 'little'))
    accessor.poke(m, chitin, table.to_bytes(4, 'little'))
    for i, code in enumerate(slots):
        accessor.stub(m, f'CChitin vtable +0x{4 * i:X}', code, nargs=1)
    return m


SETS = {
    'engine': {'warp': True},
    'null': {'warp': False},
}
