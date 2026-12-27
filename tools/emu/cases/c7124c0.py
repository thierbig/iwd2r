"""0x7124C0 CGameSpriteEquipment::Marshal, in a made-up world (tools/emu/world.py).

15 sets: 11 draws from the search plus three steering sets and a NULL-buffer
assert set.  They reach 194 of the 201 basic blocks of the original.  The 7
left out are not reachable honestly: 7124f7/71259f/7125b4/713033 are dead
tails behind noreturn asserts (0x3acd/0x3ae5/0x3bf3), 712597 needs operator
new (0x7FC95B) to return NULL, 71300a is entered only by mid-TB fall-through
(the UC_HOOK_BLOCK hook does not fire there), and 71301d is behind the
count-mismatch assert 0x3bf3 - reaching it would mean a real marshal bug.
"""
import world

CASE = world.case(0x7124C0, 2944, 'CGameSpriteEquipment', 'CGameSpriteEquipment::Marshal', plain=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 595, 'set': {'this.m_items[8]': 0, 'this.m_items[6]': 0, 'this.m_items[1]': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 26},
    'draw-5': {'seed': 25},
    'draw-6': {'seed': 512},
    'draw-7': {'seed': 36},
    'draw-8': {'seed': 0, 'set': {'this.m_items[7]': 0}},
    'draw-9': {'seed': 4},
    'draw-10': {'seed': 8},
    'slots': {'seed': 0, 'set': {
        # The marshal walks m_items[6],[1],[9],[5],[7],[8],[0],[2],[3],[4] and
        # skips a slot whose type is ':' (0x3a, GetItemType's pure answer)
        # or whose pointer is NULL; the skip-je is what fires the next
        # slot's test head (712702/7127c1/71293f/7129fe - mid-TB fall-through
        # does not).  m_items[0]'s GetFlagsFile answer with bit 0x800 takes
        # the flag branch at 712ae7 into 712aec and its jmp 0x712b76.
        'this.m_items[1].GetItemType()': 0x3a,
        'this.m_items[9].GetItemType()': 0x3a,
        'this.m_items[7].GetItemType()': 0x3a,
        'this.m_items[8].GetItemType()': 0x3a,
        'this.m_items[0].GetFlagsFile()': 0x800,
    }},
    'slots-b': {'seed': 0, 'set': {
        # The other skip pattern: [0]/[2]/[3]/[5] skipped (NULL or ':')
        # fire the next slot's test head 712abd/712b7c/712c3b/712880, and
        # m_items[1] with GetFlagsFile bit 0x800 takes slot 1's shortcut
        # jmp 0x7126fc instead of the full-name path at 71267b.
        'this.m_items[0].GetItemType()': 0x3a,
        'this.m_items[2].GetItemType()': 0x3a,
        'this.m_items[3].GetItemType()': 0x3a,
        'this.m_items[5].GetItemType()': 0x3a,
        'this.m_items[1].GetFlagsFile()': 0x800,
    }},
    'null-buf': {'seed': 0, 'set': {
        # arg0 (pHeader) NULL: both sides hit their assert (0x3acd at
        # 7124e1; ours UTIL_ASSERT in src/CGameSpriteEquipment.cpp) and stop.
        'arg0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
