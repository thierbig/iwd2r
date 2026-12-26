"""0x4D46D0 CUIManager::ForceToolTip

+0x76 = 1 and +0x1C = the tooltip delay option (game +0x442A = options
+0x40), so the tooltip is due at the next timer tick.
"""
CASE = {
    'name': 'CUIManager::ForceToolTip',
    'short': 'CUIManager::ForceToolTip',
    'exe': 0x4D46D0,
    'ours': ('map', '?ForceToolTip@CUIManager@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xb6,
    'members': ('field_1C', 'field_76'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import game_chain, make, poke
    import layout
    m, addr = make(CASE, side, pe, addrs, ctx, {},
                   blocks=[('chitin', 0x2000), ('game', 0x4500)])
    game_chain(side, m, addrs, ctx, addr['chitin'], addr['game'])
    option = 0x442A
    if side == 'ours':
        option = (layout.our_offsets(ctx['pdb'], 'CInfGame')['m_cOptions'][0]
                  + layout.our_offsets(ctx['pdb'], 'CGameOptions')['m_nTooltips'][0])
    poke(m, addr['game'] + option, inp['delay'])
    return m


SETS = {
    'default': dict(delay=60),
    'never':   dict(delay=0xFFFFFFFF),
}
