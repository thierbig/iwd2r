"""0x65D760 CScreenSave::ResetErrorPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 27 of the 36
basic blocks of the original. Four more sets fire the asserts at 0x65D78F,
0x65D837, 0x65D89F, 0x65D8C0 (the add-esp tails behind those noreturn calls
and the CSound::~CSound epilogue block stay unreachable).
"""
import world

CASE = world.case(0x65D760, 518, 'CScreenSave', 'CScreenSave::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 3}},
    'draw-1': {'seed': 4, 'set': {'arg0.m_nID': 2}},
    'draw-2': {'seed': 5, 'set': {'arg0.m_nID': 2}},
    'draw-3': {'seed': 6, 'set': {'arg0.m_nID': 2}},
}

# The three reachable asserts: bad panel id (InfScreenSave.cpp:2320), NULL
# text control (:2333), NULL button control (:2342). The nButton-bounds
# assert (:2469) is unreachable — the switch pins m_nNumErrorButtons to 1
# or 2 before the loop, so nButton can never pass 2. GetControl is a PURE
# lookup, so the pin names the question.
SETS['bad-panel-id'] = {'seed': 0, 'set': {'arg0.m_nID': 5}}
SETS['null-text'] = {'seed': 4, 'set': {
    'arg0.m_nID': 2, 'arg0.GetControl(0x0)': 0,
}}
SETS['null-button'] = {'seed': 4, 'set': {
    'arg0.m_nID': 2, 'arg0.GetControl(0x1)': 0,
}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
