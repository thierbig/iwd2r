"""0x793E90 CTlkTable::OpenOverride

Forwards both names, in order, to CTlkFileOverride::Open 0x7B5A50 on the
override member (exe +0x5A, 0x793E9A); receiver and arguments are compared.
"""
CASE = {
    'name': 'CTlkTable::OpenOverride',
    'short': 'CTlkTable::OpenOverride',
    'exe': 0x793E90,
    'ours': ('map', '?OpenOverride@CTlkTable@@QAEXABVCString@@0@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xe0,
    'members': (),
    'field_mapped': False,
    'extra': {
        'open_orig': 0x7B5A50,
        'open_ours': ('map', '?Open@CTlkFileOverride@@QAEXABVCString@@0@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, stub
    import layout
    m, _ = make(CASE, side, pe, addrs, ctx,
                args=[('sHeaderFileName', bytes(4)), ('sTextFileName', bytes(4))])
    m.sents['m_override'] = m.this_addr + (
        0x5A if side == 'orig' else
        layout.our_offsets(ctx['pdb'], 'CTlkTable')['m_override'][0])
    stub(m, 'CTlkFileOverride::Open', addrs['open_' + side], 'thiscall', 2)
    return m


SETS = {
    'both': {},
}
