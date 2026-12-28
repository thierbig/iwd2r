"""0x605470 CUIControlButtonConnection6052A0::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
'connection-null' plants m_pEngineConnection = 0 and fires the
line-9106 assertion body 0x60549b.  The two misses are dead tails
behind the noreturn UtilAssert 0x780c00: 0x6054b0 (add esp,0x10
after the null assert) and 0x605503 (after the default-arm assert
0x6054fe, line 9130).
"""
import world

CASE = world.case(0x605470, 245, 'CUIControlButtonConnection6052A0', 'CUIControlButtonConnection6052A0::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 512},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0, 'set': {'this.m_nID': 5}},
    'draw-4': {'seed': 8, 'set': {'this.m_pPanel.m_nID': 55, 'UpdatePopupPanel#0.ret': 1}},
    'draw-5': {'seed': 8, 'set': {'this.m_pPanel.m_nID': 3}},
    'connection-null': {'seed': 0, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
