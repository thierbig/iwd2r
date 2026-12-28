"""0x632FF0 CUIControlScrollBarInventoryGround::UpdateScrollBar, in a made-up world (tools/emu/world.py).

8 sets: draw-0 to draw-2 found by the search in that module, the other
five written by hand next to the original (task 258). Together they
reach 10 of the 12 basic blocks of the original.

The hand-written sets:
- invalid-index: FetchGroundPile answers INVALID_INDEX (-1): 0x63305E
  jumps to the return, AdjustScrollBar is not called.
- slots-negative: GetNumGroundSlots answers -5: movsx at 0x633068 and
  + 5 at 0x63306D give 0, AdjustScrollBar receives (top, 0, 5).
- slots-large: 30000: AdjustScrollBar receives (top, 30005, 5).
- assert-inventory: m_pEngineInventory is NULL: UTIL_ASSERT at
  0x633004 (line 10326) fires on both sides.
- assert-game: m_pObjectGame is NULL: UTIL_ASSERT at 0x63302C (line
  10328) fires on both sides.

The original was read start to end next to ours: m_pEngineInventory
+0x1C68 and pGame +0x1C54, FetchGroundPile 0x626940 (selected character
by the virtual call at vtable +0xD0, FALSE), INVALID_INDEX,
GetNumGroundSlots 0x5B7FF0 as a signed word plus GROUND_SLOTS (5),
m_nTopGroundItem (+0x454), AdjustScrollBar 0x4E4C80: the same, no
source change.

Not reached: 0x633019 and 0x633041, the dead add esp behind the
noreturn asserts.
"""
import world

CASE = world.case(0x632FF0, 147, 'CUIControlScrollBarInventoryGround', 'CUIControlScrollBarInventoryGround::UpdateScrollBar')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'slots-negative': {'seed': 0, 'set': {
        'GetNumGroundSlots#0.ret': -5,
    }},
    'slots-large': {'seed': 0, 'set': {
        'GetNumGroundSlots#0.ret': 30000,
    }},
    'invalid-index': {'seed': 0, 'set': {
        'FetchGroundPile#0.ret': -1,
    }},
    'assert-inventory': {'seed': 0, 'set': {
        'chitin.m_pEngineInventory': 0,
    }},
    'assert-game': {'seed': 0, 'set': {
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
