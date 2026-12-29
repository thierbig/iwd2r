"""0x694460 CScreenWorld::SetChatEditBoxStatus, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 19
basic blocks of the original.
No set reaches 0x6944C1 - and none ever can: it is the `mov ecx,5`
arm of the panel-id switch (cases 19 and 21, dwEditId=5).  The switch
reads pPanel->m_nID at +0x20, and GetPanel (0x4d4000) only returns a
list node whose data's +0x20 equals the requested id; the inlined
GetPanel_22_0 prelude requests only 0 or 22.  So m_nID is 22 (case
22 -> dwEditId=3) or the panel is NULL / id 0 (default, dwEditId=-1);
19 and 21 are dead arms mirrored by ours
(src/CScreenWorld.cpp:5497).
"""
import world

CASE = world.case(0x694460, 172, 'CScreenWorld', 'CScreenWorld::SetChatEditBoxStatus')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
