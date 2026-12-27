"""0x4A6230 CGameEffectCharm::ApplyEffect, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 101 of the 103
basic blocks of the original.  The two misses are artifacts: 0x4a6706 is a
mid-translation-block fall-through (executed, but UC_HOOK_BLOCK never fires
there) and 0x4a685e is the operator-new-returns-NULL defensive arm.
"""
import world

CASE = world.case(0x4A6230, 1965, 'CGameEffectCharm', 'CGameEffectCharm::ApplyEffect', real=('CGameObject::GetAIType',), clean=True)

SETS = {
    'draw-1': {'seed': 4, 'set': {
        'this.m_dwFlags': 1,
        'this.m_numDice': 2,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 5,
    }},
    'draw-2': {'seed': 17, 'set': {
        'this.m_dwFlags': 2,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 0,
    }},
    'draw-3': {'seed': 21, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-4': {'seed': 10, 'set': {
        'this.m_dwFlags': 2,
        'this.m_numDice': 2,
        'this.m_sourceID': -1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 1,
        'GetClassLevel#0.ret': 5,
    }},
    'draw-5': {'seed': 1, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': -1,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 1,
        'GetClassLevel#0.ret': 0,
    }},
    'draw-6': {'seed': 22, 'set': {
        'this.m_dwFlags': 3,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-7': {'seed': 368, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'GetClassLevel#0.ret': 0,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
    }},
    'draw-8': {'seed': 18, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-9': {'seed': 24, 'set': {
        'this.m_dwFlags': 1,
        'this.m_numDice': -1,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    # The inlined DisplayStringRef arms (0x4a62a3 case 2, 0x4a636a case 1,
    # 0x4a6429 case 0): need m_secondaryType != 0 and the three message
    # guards open (effect-text bit 0x8 SET, not in load game/area).
    'display-0': {'seed': 21, 'set': {
        'this.m_dwFlags': 0,
        'this.m_secondaryType': 1,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 255,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
        'chitin.m_pObjectGame.m_bInLoadArea': 0,
    }},
    # display-0b: same flag-0 arm with secondaryType 0, taking the Find(0)/
    # AddIcon(0) branch the variant above skips
    'display-0b': {'seed': 21, 'set': {
        'this.m_dwFlags': 0,
        'this.m_secondaryType': 0,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 255,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
        'chitin.m_pObjectGame.m_bInLoadArea': 0,
        # this arm walks m_portraitIcons: pin the head NULL like display-1
        'arg0.m_portraitIcons.0x4': 0,
    }},
    'display-1': {'seed': 4, 'set': {
        'this.m_dwFlags': 1,
        'this.m_secondaryType': 1,
        'this.m_numDice': 2,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 5,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 255,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
        'chitin.m_pObjectGame.m_bInLoadArea': 0,
        # an id no player slot holds: exe GetNameRef(-1 name) fails the slot
        # scan fast instead of CString-ctoring the fixture's wild slot name
        'arg0.m_id': 64,
        # the exe walks the sprite's m_portraitIcons (CTypedPtrList, head at
        # +4) with Find(53) and faults on the fixture's garbage nodes: pin the
        # head NULL so both sides take the not-found path
        'arg0.m_portraitIcons.0x4': 0,
    }},
    'display-2': {'seed': 17, 'set': {
        'this.m_dwFlags': 2,
        'this.m_secondaryType': 1,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 0,
        'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 255,
        'chitin.m_pObjectGame.m_bInLoadGame': 0,
        'chitin.m_pObjectGame.m_bInLoadArea': 0,
        # keep the RANGE_COLORS index inside the table on both sides (the
        # exe's planted [esi+0x5ca] byte draws junk past the table otherwise)
        'arg0.m_baseStats.m_colors[2]': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
