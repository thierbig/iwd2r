"""0x6014A0 CScreenConnection::HandleJoinCompletion, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 49 of the 51
basic blocks of the original. 0x6016CA calls CNetwork::sub_7A61D0 (join-completion network poll: multiplayer only, iwd2r has none)
"""
import world

CASE = world.case(0x6014A0, 693, 'CScreenConnection', 'CScreenConnection::HandleJoinCompletion')

SETS = {
    'draw-0': {'seed': 7, 'set': {'arg0': 9}, 'fix': {}},
    'draw-1': {'seed': 8, 'set': {'arg0': 8}, 'fix': {}},
    'draw-2': {'seed': 138, 'set': {'arg0': 8}, 'fix': {}},
    'draw-3': {'seed': 1, 'set': {'arg0': 9}, 'fix': {}},
    'draw-4': {'seed': 5, 'set': {'this.m_nJoinErrorCode': 4}, 'fix': {}},
    'draw-5': {'seed': 7, 'set': {'arg0': 9, 'this+0x30.GetPanel(0x8).GetControl(0x5)': 0}, 'fix': {}},
    'draw-6': {'seed': 8, 'set': {'arg0': 8, 'this+0x30.GetPanel(0x8).GetControl(0x5)': 0}, 'fix': {}},
    'draw-7': {'seed': 7, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 8,
        'arg0': 9,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-8': {'seed': 18, 'set': {
        'this.m_nJoinErrorCode': 4,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 9,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
