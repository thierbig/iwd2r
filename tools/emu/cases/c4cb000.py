"""0x4CB000 CGameStatsSprite::RecordJoinParty

For anyone outside the party +0xC = world clock (game +0x1B78) and +0x10 = 1;
a member keeps the first join time.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::RecordJoinParty',
    'short': 'CGameStatsSprite::RecordJoinParty',
    'exe': 0x4CB000,
    'ours': ('map', '?RecordJoinParty@CGameStatsSprite@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_bWithParty',),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from member_case import game_chain, make, poke
    import layout
    m, addr = make(CASE, side, pe, addrs, ctx, {
        'm_bWithParty': struct.pack('<i', inp['member'])},
                   blocks=[('chitin', 0x2000), ('game', 0x4500)])
    game_chain(side, m, addrs, ctx, addr['chitin'], addr['game'])
    clock = 0x1B78
    if side == 'ours':
        clock = (layout.our_offsets(ctx['pdb'], 'CInfGame')['m_worldTime'][0]
                 + layout.our_offsets(ctx['pdb'], 'CTimerWorld')['m_gameTime'][0])
    poke(m, addr['game'] + clock, inp['now'])
    return m


SETS = {
    'joins':  dict(member=0, now=5000),
    'member': dict(member=1, now=5000),
}
