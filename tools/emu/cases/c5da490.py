"""0x5DA490 CScreenCharacter::UpdateHatedRacePanel, in a made-up world (tools/emu/world.py).

8 sets: 4 found by the search in that module, 4 hand-steered; they reach
38 of the 46 basic blocks of the original.
Hand-steered through pure lookups (CUIManager::GetPanel and
CUIPanel::GetControl are both PURE in world.py - their answers are pinned
by the question tag, ret scripts are inert): the tag
`this+0x30.GetPanel(0x10)` set to 0 takes the panel-null branch to the
epilogue 0x5DA6C3 (a block start only via that je - the normal fall-through
from 0x5DA6C1 does not fire the block hook); the nested tags
`this+0x30.GetPanel(0x10).GetControl(0x16)` / `(0x1)` / `(0xb)` set to 0
reach the null-control asserts 0x5DA531 (first loop pass), 0x5DA5F8 (the
second GetControl(1) after the loop - the same tag also answers the first
GetControl(1) at 0x5DA4D7, which stores [this+0xfa] without testing) and
0x5DA6A0 (GetControl(11) before the final Enable).
The remaining misses are dead or unplanted: 0x5DA512/0x5DA546/0x5DA60D/
0x5DA634/0x5DA65D/0x5DA6B5 are the `add esp,0x10` tails after `call
0x780c00` (UtilAssert ends the run), and 0x5DA61F/0x5DA647 assert on the
UI-manager global ds:0x8cf6dc fields +0x1c60/+0x1c54 being null - both
fields are planted objects, never null in the made-up world and not
steerable (no set path reaches a global).
"""
import world

CASE = world.case(0x5DA490, 582, 'CScreenCharacter', 'CScreenCharacter::UpdateHatedRacePanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    # GetPanel(0x10) answered null -> je 0x5DA6C3 straight to the epilogue.
    'panel-null': {'seed': 1, 'set': {
        'this+0x30.GetPanel(0x10)': 0,
    }},
    # GetControl(22) null -> the assert at 0x5DA531 on the first loop pass.
    'control22-null': {'seed': 0, 'set': {
        'this+0x30.GetPanel(0x10).GetControl(0x16)': 0,
    }},
    # GetControl(1) null -> the assert at 0x5DA5F8 after the loop; the same
    # tag answers the first GetControl(1) at 0x5DA4D7 (stored, not tested).
    'control1-null': {'seed': 3, 'set': {
        'this+0x30.GetPanel(0x10).GetControl(0x1)': 0,
    }},
    # GetControl(11) null -> the assert at 0x5DA6A0 before the last Enable.
    'control11-null': {'seed': 4, 'set': {
        'this+0x30.GetPanel(0x10).GetControl(0xb)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
