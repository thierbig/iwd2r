"""0x670050 CScreenStart::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

8 sets, most of them found by the search in that module; they reach 19 of the 22
basic blocks of the original.
No set reaches the assertion at 0x67007A. No set reaches 0x6700EF.
state-0-other-button and state-2-other-button differ without the fix: only
button 0 closes the box.
"""
import world

CASE = world.case(0x670050, 230, 'CScreenStart', 'CScreenStart::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 6, 'set': {'arg0': 1}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 12, 'set': {'CUIControlBase->KillFocus#0.ret': 2}},
    'draw-5': {'seed': 12, 'set': {'this.m_nErrorState': 1, 'this.m_cUIManager.m_pFocusedControl': None}},
    'state-0-other-button': {'seed': 0, 'set': {'this.m_nErrorState': 0, 'arg0': 1}},
    'state-2-other-button': {'seed': 0, 'set': {'this.m_nErrorState': 2, 'arg0': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
