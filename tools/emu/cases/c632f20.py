"""0x632F20 CUIControlScrollBarInventoryGround::OnScroll, in a made-up world (tools/emu/world.py).

8 sets: draw-0 to draw-2 found by the search in that module, the other
five written by hand next to the original (task 258). Together they
reach 14 of the 16 basic blocks of the original.

The hand-written sets:
- invalid-index: FetchGroundPile answers INVALID_INDEX (-1): 0x632F8E
  jumps to the return, nothing is scrolled and UpdateScrollBar is not
  called.
- slots-negative: GetNumGroundSlots answers -5, field_144 = 7,
  field_142 = 3: max(-5, 0) at 0x632FA9..0x632FB1 gives 0 and
  m_nTopGroundItem (+0x454) becomes 0.
- slots-positive: 10, 7, 3: 10 * 7 / 3, m_nTopGroundItem becomes 23
  (signed idiv at 0x632FB9).
- assert-inventory: m_pEngineInventory is NULL: UTIL_ASSERT at
  0x632F34 (line 10255) fires on both sides.
- assert-game: m_pObjectGame is NULL: UTIL_ASSERT at 0x632F5C (line
  10257) fires on both sides.

The original was read start to end next to ours: m_pEngineInventory
+0x1C68 and pGame +0x1C54, FetchGroundPile 0x626940 (selected character
by the virtual call at vtable +0xD0, FALSE), INVALID_INDEX, GetNumGround
Slots 0x5B7FF0, field_144 (+0x144) and field_142 (+0x142) as signed
words, m_nTopGroundItem +0x454, GetControl 0x4D2CA0 and InvalidateRect
(vtable +0x50) for the button ids 68 to 81 (0x632FC6..0x632FDA),
UpdateScrollBar 0x632FF0: the same, no source change.

Not reached: 0x632F49 and 0x632F71, the dead add esp behind the noreturn
asserts.
"""
import world

CASE = world.case(0x632F20, 199, 'CUIControlScrollBarInventoryGround', 'CUIControlScrollBarInventoryGround::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'slots-negative': {'seed': 0, 'set': {
        'GetNumGroundSlots#0.ret': -5,
        'this.field_144': 7,
        'this.field_142': 3,
    }},
    'slots-positive': {'seed': 0, 'set': {
        'GetNumGroundSlots#0.ret': 10,
        'this.field_144': 7,
        'this.field_142': 3,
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
