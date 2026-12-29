"""0x65E450 CUIControlButtonSaveDelete::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original. assert-null plants chitin.m_pEngineSave
(exe [chitin+0x1c7c] read at 0x65e456) to 0 so both sides fire the
pSave!=NULL assert at 0x65e463 (InfScreenSave.cpp:2856) and end
EQUAL(assert); the 1 miss (0x65e478) is the dead add esp,0x10 behind
noreturn UtilAssert 0x780c00.

Side-by-side vs src/CScreenSave.cpp:1772: exe mov esi,[chitin+0x1c7c]
test->jne 0x65e47b, assert 0x65e463 push 0xb28=2856 file 0x8b47b8, then
mov ecx,[edi+0xa] (m_nID) sub 0x3c=60 push, mov ecx,esi call 0x65b430
OnDeleteButtonClick == ours pSave->OnDeleteButtonClick(m_nID - 60).
"""
import world

CASE = world.case(0x65E450, 62, 'CUIControlButtonSaveDelete', 'CUIControlButtonSaveDelete::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    # fire the pSave!=NULL assert (exe tests [chitin+0x1c7c] at 0x65e45c)
    'assert-null': {'seed': 0, 'set': {'chitin.m_pEngineSave': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
