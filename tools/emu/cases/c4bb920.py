"""0x4BB920 CGameEffectRemoveCurse::ApplyEffect, in a made-up world (tools/emu/world.py).

5 seed sets from the search, plus two drawn creature (portrait == -1)
sets for the second pack-move loop: the original moves a cursed item of a
non-party creature into its own pack at m_items[15] with the literal bound
0x1c = 28 (0x4bbacb, 0x4bbae8), while the party loop above starts at
m_items[18] with the WORD bound at 0x855128 = 24 (0x4bba86, 0x4bbaa5).
creature-pack-25th-slot fills m_items[15..39) and leaves [39] null, so a
copy of the party bound 24 into the creature loop would fall out without
moving and drop the item instead (state DIFF); creature-pack-all-full
fills all 28 and takes the no-room fall-through 0x4bbaed into the shared
PutItemGround at 0x4bbaf1. Together with the seed sets they reach 47 of
the 49 basic blocks; 0x4bbb46 stays missed because our operator new
throws instead of returning NULL, so the compiler's failed-new arm
cannot exist in ours.
"""
import world

CASE = world.case(0x4BB920, 614, 'CGameEffectRemoveCurse', 'CGameEffectRemoveCurse::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 45},
    'draw-1': {'seed': 213},
    'draw-2': {'seed': 22},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 25},
}


def _creature_set(nfull):
    """The receiver is a creature (no portrait): one cursed item at slot 12
    must move into its own pack at [15], whose slots are `nfull` fillers of
    one shared item followed by nulls up to [42]."""
    s = {'GetCharacterPortraitNum#0.ret': -1, 'GetCharacterPortraitNum#1.ret': -1,
         'CGameSprite->GetObjectType#0.ret': 49, 'CGameSprite->GetObjectType#1.ret': 49,
         'arg0.m_equipment.m_items[12]': '&src:CItem', 'src.GetFlagsFile()': 16,
         'pack.GetFlagsFile()': 4}
    for j in range(15, 15 + nfull):
        s[f'arg0.m_equipment.m_items[{j}]'] = '&pack:CItem'
    for j in list(range(15 + nfull, 43)) + list(range(0, 15)) + [13, 14] + list(range(43, 51)):
        if j != 12:
            s[f'arg0.m_equipment.m_items[{j}]'] = 0
    return s


SETS['creature-pack-25th-slot'] = {'seed': 45, 'set': _creature_set(24)}   # first null at [39]: index 24 of the scan
SETS['creature-pack-all-full'] = {'seed': 213, 'set': _creature_set(28)}   # no room: 0x4bbaed falls into PutItemGround


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
