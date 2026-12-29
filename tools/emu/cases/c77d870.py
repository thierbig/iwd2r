"""0x77D870 CUIControlButtonGeneralOptionsFromMainMenu::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; plus one hand set pinning
chitin.m_pEngineOptions = 0, which drives the assertion at 0x77D880
(UtilAssert id 0x235a / line 9050, EQUAL(assert)).
The only miss left is 0x77D895, the dead `add esp,0x10` behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x77D870, 86, 'CUIControlButtonGeneralOptionsFromMainMenu', 'CUIControlButtonGeneralOptionsFromMainMenu::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'null-options': {'seed': 0, 'set': {'chitin.m_pEngineOptions': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
