"""0x5FC6F0 CScreenConnection::SummonPopup, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 28 of the 34
basic blocks of the original.
New vs the search draft: 0x5FC75B (assert 0x6B6 — GetPanel([node_panel+0x20])
NULL: pin the node panel's id field to 5 and GetPanel(5) to NULL) and
0x5FC791 (assert 0x7BB — GetPanel(stack arg) NULL: arg0=6 + GetPanel(6) NULL).
Still unreached: 0x5FC731 (assert 0x7B5 needs the stack-node panel ptr
[node+8] == 0; it stores the setup GetPanel(0x7) plant address — neither a
ret pin nor a new#0+0x8 pin reaches it), 0x5FC80E (0x750 and 0x803 ask the
same GetPanel question; pure-tag consistency means a NULL answer asserts at
0x5FC75B first), and the four add esp,0x10 dead tails after the noreturn
asserts (0x5FC746, 0x5FC770, 0x5FC7A6, 0x5FC823).
"""
import world

CASE = world.case(0x5FC6F0, 337, 'CScreenConnection', 'CScreenConnection::SummonPopup')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1}},
}

# 0x5FC75B (assert 0x6B6): GetPanel([node_panel+0x20]) NULL.
SETS['panel-id5'] = {'seed': 0, 'set': {**SETS['draw-0']['set'], 'this+0x30.GetPanel(0x7)+0x20': 5, 'this+0x30.GetPanel(0x5)': 0}}
# 0x5FC791 (assert 0x7BB): GetPanel(<stack arg>) NULL.
SETS['arg-null'] = {'seed': 0, 'set': {**SETS['draw-0']['set'], 'arg0': 6, 'this+0x30.GetPanel(0x6)': 0}}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
