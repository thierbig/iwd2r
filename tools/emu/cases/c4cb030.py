"""0x4CB030 CGameStatsSprite::RecordLeaveParty

For a member of the party +8 = world clock (game +0x1B78) - join time (+0xC)
and +0x10 is cleared; for anyone else nothing changes.  The accessors run for
real on both sides over the same planted game object.
"""
import struct

CASE = {
    'name': 'CGameStatsSprite::RecordLeaveParty',
    'short': 'CGameStatsSprite::RecordLeaveParty',
    'exe': 0x4CB030,
    'ours': ('map', '?RecordLeaveParty@CGameStatsSprite@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameStatsSprite',
    'this_size': 0x94,
    'members': ('m_nJoinPartyTime', 'm_bWithParty'),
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
        'm_nJoinPartyTime': struct.pack('<I', inp['joined']),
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
    'outside': dict(member=0, joined=100, now=5000),
    'leaves':  dict(member=1, joined=100, now=5000),
    'wraps':   dict(member=1, joined=5000, now=100),
}
