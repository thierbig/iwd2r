"""0x6014A0 CScreenConnection::HandleJoinCompletion, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 46 of the 51
basic blocks of the original.
No set reaches the assertions at 0x601598, 0x601645. No set reaches 0x6016CA
(CNetwork::sub_7A61D0).
No set reaches the assertions at 0x601598, 0x601645. No set reaches 0x6016CA
(CNetwork::sub_7A61D0).

Without the fix (commit 250b5cc7e) the sets draw-0, draw-3, draw-4, draw-5,
draw-6 differ.
"""
import world

CASE = world.case(0x6014A0, 693, 'CScreenConnection', 'CScreenConnection::HandleJoinCompletion')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 8,
        'arg0': 9,
    }},
    'draw-1': {'seed': 8, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 8,
        'arg0': 8,
    }},
    'draw-2': {'seed': 2, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 8,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 9,
    }},
    'draw-4': {'seed': 5, 'set': {
        'this.m_nJoinErrorCode': 4,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 9,
    }},
    'draw-5': {'seed': 18, 'set': {
        'this.m_nJoinErrorCode': 4,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 9,
    }},
    'draw-6': {'seed': 19, 'set': {
        'this.m_nJoinErrorCode': 1,
        'CNetwork::GetServiceProviderType#0.out1': 1,
        'arg0': 9,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
