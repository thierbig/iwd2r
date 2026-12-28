"""0x5DA490 CScreenCharacter::UpdateHatedRacePanel, in a made-up world (tools/emu/world.py).

10 sets: 4 found by the search in that module, 6 hand-steered; they reach
39 of the 46 basic blocks of the original.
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
`engine-null` plants `chitin.m_pEngineCharacter: 0`: the epilogue null-checks
the UI-manager global ds:0x8cf6dc fields +0x1c60 (m_pEngineCharacter) and
+0x1c54 (m_pObjectGame) before calling AdjustScrollBar 0x4e4c80; a null
engine takes the je to the UtilAssert 0x5da62f (id 0x390a) and drives block
0x5DA61F to EQUAL(assert) on both sides. The sibling pGame assert 0x5da658
(block 0x5DA647) stays undrivable, and for a hard reason: the loop's 11
IsHatedRace calls take their receiver from the same m_pObjectGame, so with
the game null the original faults inside the callee at 0x5da5b7 long before
the epilogue (world.py models that as the orig-side NULL-receiver stub kill;
ours faults identically in a real process - only the emulator's mapped low
memory lets ours' stub survive to its own assert). Unreachable behind a null
game by construction, in exe and ours alike.
`toprace-oob` pins `this.m_nTopHatedRace: 200`: the exe INLINES
GetHatedRace (out-of-line in ours, "NOTE: Uninline"), so its bounds
assert `0 <= m_nTopHatedRace+nSlot < 0x10` (block 0x5DA4FC, je-target at
0x5da4f5, UtilAssert id 0x298f = line 10639 at 0x5da50d) lives inside
this function and only runs for an out-of-range index - every seed's
m_nTopHatedRace sits in range, so the search never found it. Pinned out
of range both sides assert on the first loop pass (`terminated:
orig assert() ours assert()`), EQUAL(assert).
The remaining misses are dead or undrivable: 0x5DA512/0x5DA546/0x5DA60D/
0x5DA634/0x5DA65D/0x5DA6B5 are the `add esp,0x10` tails after
`call 0x780c00` (UtilAssert does not return).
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
    # m_pEngineCharacter null -> the assert 0x5da62f (id 0x390a) before
    # AdjustScrollBar; drives block 0x5DA61F. The sibling m_pObjectGame
    # assert 0x5DA647 is NOT drivable: the loop's IsHatedRace receivers
    # derive from the same global, so a null game faults at 0x5da5b7 first.
    'engine-null': {'seed': 1, 'set': {
        'chitin.m_pEngineCharacter': 0,
    }},
    # m_nTopHatedRace pinned out of [0,0x10) -> the exe's inlined GetHatedRace
    # bounds assert (block 0x5DA4FC, id 0x298f = line 10639) fires on the
    # first loop pass; ours asserts inside the out-of-line GetHatedRace
    # (same file/line), so the sides still agree.
    'toprace-oob': {'seed': 1, 'set': {
        'this.m_nTopHatedRace': 200,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
