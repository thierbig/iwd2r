"""0x600920 CScreenConnection::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 37
basic blocks of the original.
bad-error-id reaches the switch-default assertion at 0x60097A (arg0.m_nID
outside 19..23). Still unreached: 0x600A0A and 0x600A72 (GetControl(0)/
GetControl(n+1) NULL asserts -- the panel's std::list cannot be planted),
0x600A93 (index assert on a control-derived count) and the dead tails
0x600990/0x600A1F/0x600A87/0x600AA9 after the noreturn asserts.
"""
import world

CASE = world.case(0x600920, 537, 'CScreenConnection', 'CScreenConnection::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_nNumErrorButtons': 9, 'arg0.m_nID': 22}},
    'draw-1': {'seed': 2, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.m_nID': 19}},
    'draw-2': {'seed': 0, 'set': {'this.m_nNumErrorButtons': 9, 'arg0.m_nID': 23}},
    'draw-3': {'seed': 11, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.m_nID': 22}},
    'draw-4': {'seed': 20, 'set': {'this.m_nNumErrorButtons': 20, 'arg0.m_nID': 22}},
    # bad-error-id: m_nID outside the 19..23 switch -> the default assert
    # at 0x1593 (0x60097A) fires.
    'bad-error-id': {'seed': 0, 'set': {'this.m_nNumErrorButtons': 1, 'arg0.m_nID': 18}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
