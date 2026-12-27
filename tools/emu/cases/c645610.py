"""0x645610 CUIControlButtonMapAreaMap::AddNote, in a made-up world (tools/emu/world.py).

7 sets, 4 from the search in that module plus 3 deeper ones; they reach 20
of the 23 basic blocks of the original.
'panel-null'/'control-null' pin the pure GetPanel(2)/GetControl(arg0) lookups
to NULL and fire the guards at 0x645638 (exe __LINE__ 4067, ours
CScreenMap.cpp 2232) and 0x645666 (4071, ours 2238); 'dup' repeats an id
already in field_7BE (0x23ab0100) and takes the duplicate early return at
0x64574E. Not reached: 0x645651/0x64567f are the dead add-esp tails behind
the noreturn UtilAssert 0x780C00, and 0x6456EA is the free-list rebuild
loop after CPlex::Create 0x7FB7A8 -- it runs on every first insert (the
changed lanes show the linking on both sides) but is entered only by
fall-through mid-translation-bubble and by its own back-edge inside that
same bubble, so the block hook never counts it.
"""
import world

CASE = world.case(0x645610, 325, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::AddNote')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 16},
    'draw-3': {'seed': 17},
    'panel-null': {'seed': 0, 'set': {'chitin.m_pEngineMap+0x30.GetPanel(0x2)': 0}},
    'control-null': {'seed': 0, 'set': {'chitin.m_pEngineMap+0x30.GetPanel(0x2).GetControl(0x7)': 0}},
    'dup': {'seed': 0, 'set': {'arg0': 0x23ab0100}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
