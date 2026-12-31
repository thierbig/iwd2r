"""0x669830 CScreenSpellbook::sub_669830, in a made-up world (tools/emu/world.py).

17 sets: 6 found by the search in that module and 11 written by hand; they reach
102 of the 127 basic blocks of the original.
No set reaches the assertions at 0x669A83, 0x669AF8, 0x669B24, 0x669B56,
0x669B86, 0x669BC0, 0x669BF0, 0x669C25, 0x669C55, 0x669CAB, 0x669DD0, 0x669F6F
and what follows them.
The 6 sets of the search never came past the first tab page and their spell
list was empty or skipped whole, so they never saw: the second tab page
(0x669D5C, 0x669EBD), the memorized-spell copy loop with its stores into
field_148C, field_154C and field_15AC and the skips of the entries that are not
memorized or innate, the domain tab as the selected tab (its title comes from
the tlk), a remembered tab past the end of the list, a cleric without spells,
a sprite without any spell class, a level past the last button.
Read again against ours (0x669830-0x66A003, src/CScreenSpellbook.cpp:476):
no code difference.  The level buttons are enabled through the last class tab
control (a stale pointer in the original too: the NOTE in the source).
"""
import world

CASE = world.case(0x669830, 2003, 'CScreenSpellbook', 'CScreenSpellbook::sub_669830')


def classes(valid, spells=1):
    """What the sprite answers per spellcaster class 0..6; every round runs."""
    return {**{f'GetSpellcasterClass#{k}.ret': 0x10 + k for k in range(7)},
            **{f'IsClassValid#{k}.ret': int(k in valid) for k in range(7)},
            **{f'GetNumSpells#{k}.ret': spells + k for k in range(7)}}


# The list the sprite hands out for the tab: four entries, two of them
# memorized and not innate (the two that are copied into field_148C); the
# other two are skipped, one for each reason.
LIST = {
    'GetSpellsAtLevel#0.ret.m_List.count': 4,
    'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 5,
    'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 0x11,
    'GetSpellsAtLevel#0.ret.m_List.items[0].field_C': 0,
    'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 1,
    'GetSpellsAtLevel#0.ret.m_List.items[1].field_4': 0,
    'GetSpellsAtLevel#0.ret.m_List.items[1].field_C': 0,
    'GetSpellsAtLevel#0.ret.m_List.items[2].field_4': 2,
    'GetSpellsAtLevel#0.ret.m_List.items[2].field_C': 1,
    'GetSpellsAtLevel#0.ret.m_List.items[3].field_4': 3,
    'GetSpellsAtLevel#0.ret.m_List.items[3].field_8': 0x22,
    'GetSpellsAtLevel#0.ret.m_List.items[3].field_C': 2,
    'GetSpellsAtLevel#0.ret.m_List.items[3].m_nID': 6,
    'chitin.m_pObjectGame.m_spells.m_nCount': 8,
    'chitin.m_pObjectGame.m_spells.m_pList:type': 'array:CResRef:8',
    'chitin.m_pObjectGame.m_spells.m_pList[1].name': b'SPWI102',
    'chitin.m_pObjectGame.m_spells.m_pList[6].name': b'SPPR301',
    'this.m_nNumKnownSpells': 40,
    'GetShare#0.out2.m_nLastSpellbookSpellLevel': 2,
}


def full(count):
    """A list of `count` entries, every one memorized and not innate, ids 0..count-1."""
    items = {}
    for i in range(count):
        items[f'GetSpellsAtLevel#0.ret.m_List.items[{i}].field_4'] = i + 1
        items[f'GetSpellsAtLevel#0.ret.m_List.items[{i}].field_C'] = 0
        items[f'GetSpellsAtLevel#0.ret.m_List.items[{i}].m_nID'] = i
    return {**LIST, 'GetSpellsAtLevel#0.ret.m_List.count': count, **items,
            'chitin.m_pObjectGame.m_spells.m_nCount': count,
            'chitin.m_pObjectGame.m_spells.m_pList:type': f'array:CResRef:{count}'}


SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 36},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 38},
    'draw-4': {'seed': 29},
    'draw-5': {'seed': 39},
    # five classes and the domain tab: the last class sits on the second tab page
    'second-page': {'seed': 3, 'set': {**classes((0, 1, 2, 3, 4)), **LIST,
                                       'GetShare#0.out2.m_nLastSpellbookClassIndex': 4}},
    # six classes: the sixth tab is the last one selected on the second page
    'second-page-last': {'seed': 36, 'set': {**classes((0, 1, 2, 3, 4, 5)), **LIST,
                                             'GetShare#0.out2.m_nLastSpellbookClassIndex': 6}},
    # the domain tab is the selected one: the domain spell list, the tab title from the tlk
    'domain-tab': {'seed': 4, 'set': {**classes((0, 1)), **LIST,
                                      'GetShare#0.out2.m_nLastSpellbookClassIndex': 2,
                                      'GetShare#0.out2.m_nLastSpellbookSpellLevel': 3}},
    # the remembered tab is one past the last (five classes and the domain tab make six):
    # both indices fall back to 0
    'index-past-end': {'seed': 38, 'set': {**classes((0, 1, 2, 3, 4)), **LIST,
                                           'GetShare#0.out2.m_nLastSpellbookClassIndex': 6}},
    # a cleric without spells: no domain tab at all (field_1670 stays -1)
    'cleric-without-spells': {'seed': 29, 'set': {**classes((0, 2, 3, 4)), **LIST,
                                                  'GetShare#0.out2.m_nLastSpellbookClassIndex': 3}},
    # no class with spells: nothing is selected, every tab and level button is disabled
    'no-class': {'seed': 39, 'set': {**classes(()), 'GetShare#0.out2.m_nLastSpellbookClassIndex': 5}},
    # 30 memorized entries: the copy loop stops at 24, the last six are never read
    'full-list': {'seed': 3, 'set': {**classes((0, 1)), **full(30)}},
    # an empty list: 24 rounds, none of them copies
    'empty-list': {'seed': 36, 'set': {**classes((0, 1)), **LIST,
                                       'GetSpellsAtLevel#0.ret.m_List.count': 0}},
    # the last level button, the first level past them (falls back to 0), the largest byte
    'level-8': {'seed': 38, 'set': {**classes((0, 1)), **LIST,
                                    'GetShare#0.out2.m_nLastSpellbookSpellLevel': 8}},
    'level-9': {'seed': 29, 'set': {**classes((0, 1)), **LIST,
                                    'GetShare#0.out2.m_nLastSpellbookSpellLevel': 9}},
    'level-255': {'seed': 3, 'set': {**classes((0, 1)), **LIST,
                                     'GetShare#0.out2.m_nLastSpellbookSpellLevel': 255}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
