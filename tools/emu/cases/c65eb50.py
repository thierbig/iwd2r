"""0x65EB50 CUIControlButtonSaveScreenShot::OnLButtonDoubleClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 6
basic blocks of the original. assert-null plants chitin.m_pEngineSave
(exe [chitin+0x1c7c] read at 0x65eb57) to 0 so both sides fire the
pSave!=NULL assert at 0x65eb73 (InfScreenSave.cpp:3086) and end
EQUAL(assert); the 1 miss (0x65eb78) is the dead add esp,0x10 behind
noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x65EB50, 70, 'CUIControlButtonSaveScreenShot', 'CUIControlButtonSaveScreenShot::OnLButtonDoubleClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
    # fire the pSave!=NULL assert (exe tests [chitin+0x1c7c] at 0x65eb5d)
    'assert-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
