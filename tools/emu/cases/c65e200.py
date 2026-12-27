"""0x65E200 CUIControlEditSaveName::OnKeyDown, in a made-up world (tools/emu/world.py).

4 sets: the 3 seed draws plus a NULL m_pEngineSave fire for the assert
at 0x65E21C (InfScreenSave.cpp:2751). Together they reach 10 of the 15
basic blocks. The unreached 65e231/65e259/65e280 are the add esp tails
behind the noreturn UtilAsserts, and 65e244/65e26b are the asserts of
UpdateSaveAsPanel, which the exe inlined here but ours keeps out-of-line
(planting NULL GetPanel there would DIFF on the call sequence itself).
"""
import world

CASE = world.case(0x65E200, 151, 'CUIControlEditSaveName', 'CUIControlEditSaveName::OnKeyDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # NULL m_pEngineSave -> the UTIL_ASSERT at 65e21c (line 2751).
    'assert-null-save': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
