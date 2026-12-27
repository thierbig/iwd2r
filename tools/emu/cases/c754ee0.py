"""0x754EE0 CGameSprite::DropInventory, in a made-up world (tools/emu/world.py).

8 sets: the 6 the search found, plus two steered at the gold-only tail.  In
every plain draw some item in the loop acquires the ground pile, so the gold
block takes the already-have-pile fast path.  gold-only/no-gold empty every
equipment slot but SLOT_FIST (index 10 -- m_items[10] is sprite+0x4B00), so
the loop never sets bGroundPile: with m_gold 100 the new CItem("MISC07") then
walks the second GetGroundPile/GetDeny acquire (0x7550CA 0x7550D5 0x7550ED
0x75510B 0x75511C 0x755126), with m_gold 0 the !bGroundPile early ACTION_DONE
return (0x75514E, falling to the dtor and 0x755168).  The 10 blocks still
unreached are dead: 0x7550B0/0x7551C8 are operator-new-returns-NULL tails (the
fixture's new never fails); 0x755113 (and the jump target 0x755155 it falls
into) is the GetDeny != SUCCESS tail, unreachable while the stub always
returns SUCCESS; and 0x7552A1 0x7552B7 0x75539C 0x7553B2 0x755485 0x75549B sit
behind the noreturn UtilAssert of the SetQuickWeapon/SetQuickItem loops' bl<8
and bl<3 re-tests (lines 0x7ee 0x7ef 0x7f0).  They reach 85 of the 95 basic
blocks of the original.
"""
import world

CASE = world.case(0x754EE0, 1794, 'CGameSprite', 'CGameSprite::DropInventory')

EMPTY = {'this.m_equipment.m_items[%d]' % i: 0 for i in range(51) if i != 10}

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 29},
    'draw-5': {'seed': 13},
    'gold-only': {'seed': 5, 'set': {**EMPTY, 'this.m_baseStats.m_gold': 100}},
    'no-gold': {'seed': 5, 'set': {**EMPTY, 'this.m_baseStats.m_gold': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
