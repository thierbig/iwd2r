"""0x7C8770 bytes_init

The ACM decoder's byte reader: +0 read callback, +4 its argument, +8 a 0x200
byte buffer, and only when that was allocated the size (+0xC) and an empty
count (+0x14).  The pointer at +0x10 stays unset on both sides until the first
fill.
"""
CASE = {
    'name': 'bytes_init',
    'short': 'bytes_init',
    'exe': 0x7C8770,
    'ours': ('map', '?bytes_init@@YA_NPAU_byte_reader@@P6AHPAX1H@Z1@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'malloc_orig': 0x7E9772,
        'malloc_ours': ('import', 'malloc'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, stub
    m, addr = make(CASE, side, pe, addrs, ctx, blocks=[('buffer', 0x200)],
                   args=[('bytes', b'\xA5' * 0x20), ('read', 0x11112222), ('data', 0x33334444)])
    stub(m, 'malloc', addrs['malloc_' + side], 'cdecl', 1,
         ret=addr['buffer'] if inp['memory'] else 0)
    if side == 'ours':                     # an import cell there
        spec = m.stubs.pop(addrs['malloc_ours'])
        m.add_stub(dict(spec, kind='iat'))
    return m


SETS = {
    'ready':     dict(memory=True),
    'no-memory': dict(memory=False),
}
