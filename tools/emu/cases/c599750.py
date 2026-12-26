"""0x599750 CDungeonMaster::EngineInitialized

Tail call of CInfCursor::Initialize 0x597020 on the cursor object
(chitin +0x1C50); the receiver is compared.
"""
CASE = {
    'name': 'CDungeonMaster::EngineInitialized',
    'short': 'CDungeonMaster::EngineInitialized',
    'exe': 0x599750,
    'ours': ('map', '?EngineInitialized@CDungeonMaster@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'init_orig': 0x597020,
        'init_ours': ('map', '?Initialize@CInfCursor@@QAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import make, poke, stub
    import layout
    m, addr = make(CASE, side, pe, addrs, ctx,
                   blocks=[('chitin', 0x2000), ('cursor', 0x10)])
    at = (0x1C50 if side == 'orig' else
          layout.our_offsets(ctx['pdb'], 'CBaldurChitin')['m_pObjectCursor'][0])
    poke(m, addrs['chitin_' + side], addr['chitin'])
    poke(m, addr['chitin'] + at, addr['cursor'])
    stub(m, 'CInfCursor::Initialize', addrs['init_' + side], 'thiscall', 0)
    return m


SETS = {
    'once': {},
}
