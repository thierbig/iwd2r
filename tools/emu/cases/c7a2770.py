"""0x7A2770 CNetworkWindow::Initialize(nIndex).

An initialized window first empties its queues (0x7A277A).  Then the members
are set, with two deadlines that each read the clock twice: +0x80 is the second
reading + 25000 and +0x84 the fourth + 200, or 0xFFFFFFFF when the first
reading of the pair is above that sum (unsigned `jbe`, 0x7A27C5 and 0x7A27DF).
The four readings of a set all differ, so a swapped pair shows.  +0xC, +0x76,
+0x7B and +0x7C are not touched, nor the sender and receiver of the two entries.
"""
import member_fixture

CASE = {
    'name': 'CNetworkWindow::Initialize',
    'short': 'window reset with its two deadlines',
    'exe': 0x7A2770,
    'ours': ('map', '?Initialize@CNetworkWindow@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': 0x88,
    'members': ('m_bInitialized',),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ticks_orig': 0x847300, 'ticks_ours': ('map', '?GetTickCount@@YAIXZ'),
        'empty_orig': 0x7A2D10, 'empty_ours': ('map', '?RemoveFromAllQueues@CNetworkWindow@@QAEXXZ'),
    },
}


def window(index, ticks, initialized=0):
    return dict(args=[index], ticks=ticks, members={'m_bInitialized': ('B', initialized)})


SETS = {
    'fresh': window(0, [1000, 1010, 1020, 1030]),
    'again': window(5, [1000, 1010, 1020, 1030], 1),
    'system-window': window(-1, [1, 2, 3, 4]),
    'wide-index': window(0x1234, [1, 2, 3, 4]),
    'player-deadline-wraps': window(1, [0xFFFFA000, 0xFFFFA001, 0xFFFFA002, 0xFFFFA003]),
    'both-wrap': window(1, [0xFFFFFFF0, 0xFFFFFFF1, 0xFFFFFFF2, 0xFFFFFFF3]),
    'clock-wraps-between': window(1, [0xFFFFFFFF, 0, 1, 2]),
    'deadline-equals-clock': window(1, [25000, 0, 200, 0]),
}


def build(side, inp, pe, addrs, ctx):
    m = member_fixture.machine_for(CASE, side, inp, pe, addrs, ctx, ('i',))
    m.add_stub({'name': 'GetTickCount', 'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['ticks_' + side], 'conv': 'stdcall', 'nargs': 0, 'pop': 0,
                'rets': inp['ticks']})
    m.add_stub({'name': 'RemoveFromAllQueues', 'kind': 'code', 'addr': addrs['empty_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    return member_fixture.record_changes(m, CASE)
