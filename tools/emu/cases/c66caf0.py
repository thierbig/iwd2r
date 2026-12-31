"""0x66CAF0 CScreenSpellbook::UnmemorizeSpell, in a made-up world (tools/emu/world.py).

27 sets; together they reach 120 of the 145 basic blocks of the original (the 8 sets the
search in that module found reached 103; 19 were written by hand after the whole function was
read against ours, which agrees with it instruction for instruction).
The button keeps to 0..23 and the class tab to 0..6, the sizes of the arrays.
What the 19 decide -- each of these values, changed on ours alone, made its set a DIFF:
  domain spell (field_1670 is the class index): RemoveDomainSpell answers 0 (return at once)
    or 1; an empty level list; a cleric's spell still memorized (slot kept); counts still
    left (slot kept); none left (slot cleared, the following ones pulled up).
  known spell: RemoveKnownSpell answers 0 or 1; an empty list; the first slot free again; a
    cleric's; the spell in slots 2 and 3 cleared one after the other (the loop's second
    round); the last slot; the second list entry is the matching one.
  spell gone from the list: viewable and the local player's (counts refreshed), another
    player's (not refreshed), not viewable, an empty page, two filled slots pulled up.
CheckQuickLists gets the whole CAbilityId compared, byte for byte (pointed=).
Not run for real: RemoveDomainSpell, RemoveKnownSpell, sub_66A010, GetPanel, GetControl,
SetSpell, UpdateLabel, PlayGUISound, FrameSet, UpdateButtons, GetSpellcasterClass,
GetSpecializationIndex and the body of CheckQuickLists; their arguments are compared.
Never reached: the 25 blocks of the assertion arms (the pushes before UtilAssert, and the
stack repair after a call that does not return).
"""
import world

CASE = world.case(0x66CAF0, 2340, 'CScreenSpellbook', 'CScreenSpellbook::UnmemorizeSpell', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'), pointed=('CGameSprite::CheckQuickLists:0',))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'arg1': 18,
        'this.m_nClassIndex': 4,
        'RemoveKnownSpell#0.ret': 2,
        'this.field_1488': 8,
    }},
    'draw-1': {'seed': 902, 'set': {'arg1': 15, 'this.m_nClassIndex': 3}},
    'draw-2': {'seed': 0, 'set': {'arg1': 5, 'this.m_nClassIndex': 1}},
    'draw-3': {'seed': 1, 'set': {'arg1': 18, 'this.m_nClassIndex': 4}},
    'draw-4': {'seed': 3, 'set': {'arg1': 0, 'this.m_nClassIndex': 3}},
    'draw-5': {'seed': 7, 'set': {'arg1': 6, 'this.m_nClassIndex': 0, 'this.field_1670': 0}},
    'draw-6': {'seed': 21, 'set': {'arg1': 13, 'this.m_nClassIndex': 1}},
    'draw-7': {'seed': 1, 'set': {'arg1': 18, 'this.m_nClassIndex': 4, 'RemoveKnownSpell#0.ret': 2}},
    # the domain arm: field_1670 == m_nClassIndex
    'domain-false': {'seed': 902, 'set': {'arg1': 15, 'this.m_nClassIndex': 3, 'this.field_1670': 3, 'RemoveDomainSpell#0.ret': 0}},
    'domain-gone': {'seed': 902, 'set': {'arg1': 15, 'this.m_nClassIndex': 3, 'this.field_1670': 3, 'RemoveDomainSpell#0.ret': 1, 'this.m_nSpellLevel': 2, 'this.field_1488': 20, 'arg0.m_domainSpells.m_lists[2].m_List.count': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'domain-list-empty': {'seed': 1, 'set': {'arg1': 7, 'this.m_nClassIndex': 0, 'this.field_1670': 0, 'this.m_nSpellLevel': 3, 'RemoveDomainSpell#0.ret': 1, 'arg0.m_domainSpells.m_lists[3].m_List.count': 0}},
    # a cleric's domain spell: field_1E = GetSpecializationIndex(C_CLERIC, m_specialization); only memorized left
    'domain-cleric-memorized': {'seed': 902, 'set': {'arg1': 15, 'this.field_148C[15]': b'A', 'this.m_nClassIndex': 1, 'this.field_1670': 1, 'this.m_nSpellLevel': 2, 'RemoveDomainSpell#0.ret': 1, 'GetSpellcasterClass#0.ret': 3, 'arg0.m_domainSpells.m_lists[2].m_List.count': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].m_nID': 0, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_4': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_8': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'A', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'domain-keep': {'seed': 4, 'set': {'arg1': 15, 'this.field_148C[15]': b'A', 'this.m_nClassIndex': 1, 'this.field_1670': 1, 'this.m_nSpellLevel': 2, 'RemoveDomainSpell#0.ret': 1, 'arg0.m_domainSpells.m_lists[2].m_List.count': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].m_nID': 0, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_4': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_8': 2, 'chitin.m_pObjectGame.m_spells.m_pList': b'A', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'domain-clear-shift': {'seed': 7, 'set': {'arg1': 5, 'this.field_148C[5]': b'Potion', 'this.field_148C[6]': b'default', 'this.m_nClassIndex': 0, 'this.field_1670': 0, 'this.m_nSpellLevel': 2, 'RemoveDomainSpell#0.ret': 1, 'arg0.m_domainSpells.m_lists[2].m_List.count': 1, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].m_nID': 0, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_4': 0, 'arg0.m_domainSpells.m_lists[2].m_List.items[0].field_8': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'Potion', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    # the known-spell arm
    'known-false': {'seed': 21, 'set': {'arg1': 13, 'this.m_nClassIndex': 1, 'this.field_1654[1]': 5, 'RemoveKnownSpell#0.ret': 0}},
    'known-list-empty': {'seed': 3, 'set': {'arg1': 2, 'this.field_148C[2]': b'SPPR201', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 3, 'GetSpellsAtLevel#0.ret.m_List.count': 0}},
    'known-slot0-available': {'seed': 21, 'set': {'arg1': 0, 'this.field_148C[0]': b'NONE', 'this.m_nClassIndex': 1, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[1]': 2, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 1, 'chitin.m_pObjectGame.m_spells.m_pList': b'NONE', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'known-cleric': {'seed': 3, 'set': {'arg1': 4, 'this.field_148C[4]': b'SPPR201', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 3, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 2, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 1, 'chitin.m_pObjectGame.m_spells.m_pList': b'SPPR201', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'known-clear-shift': {'seed': 3, 'set': {'arg1': 2, 'this.field_148C[2]': b'00TEST01', 'this.field_148C[3]': b'Potion', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 2, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'00TEST01', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    # the spell sits in two slots: the second one is moved into the first and never looked at
    'known-clear-twice': {'seed': 5, 'set': {'arg1': 5, 'this.field_148C[5]': b'SPPR201', 'this.field_148C[6]': b'SPPR201', 'this.field_148C[7]': b'Potion', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 2, 'this.field_1488': 9, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'SPPR201', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'known-clear-last-slot': {'seed': 6, 'set': {'arg1': 23, 'this.field_148C[23]': b'SPPR201', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 2, 'this.field_1488': 24, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'SPPR201', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    # the second entry of the level list is the spell (the first is another one): the game's
    # spell table is two names here, spelltab[m_nID], and the slot's counts become the entry's
    'known-second-entry': {'seed': 8, 'set': {'arg1': 4, 'this.field_148C[4]': b'SPPR201', 'this.m_nClassIndex': 3, 'this.m_nSpellLevel': 1, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[3]': 2, 'GetSpellsAtLevel#0.ret.m_List.count': 2, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_4': 7, 'GetSpellsAtLevel#0.ret.m_List.items[0].field_8': 7, 'GetSpellsAtLevel#0.ret.m_List.items[1].m_nID': 1, 'GetSpellsAtLevel#0.ret.m_List.items[1].field_4': 5, 'GetSpellsAtLevel#0.ret.m_List.items[1].field_8': 3, 'chitin.m_pObjectGame.m_spells.m_pList': '&spelltab:array:CResRef:2', 'spelltab[0]': b'OTHERxxx', 'spelltab[1]': b'SPPR201', 'chitin.m_pObjectGame.m_spells.m_nCount': 2}},
    # the spell is gone: the buttons move up; bSlot = nSlot < field_1488 && viewable && local
    'gone-viewable-local': {'seed': 5, 'set': {'arg1': 9, 'this.field_148C[9]': b'A', 'this.m_nClassIndex': 2, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[2]': 2, 'sub_66A010#0.ret': 2, 'this.field_1488': 20, 'chitin.cNetwork.m_nServiceProvider': 1, 'chitin.cNetwork.m_idLocalPlayer': 7, 'arg0.m_remotePlayerID': 7, 'this.m_bMultiPlayerViewable': 1, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'gone-remote': {'seed': 5, 'set': {'arg1': 9, 'this.field_148C[9]': b'A', 'this.m_nClassIndex': 2, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[2]': 2, 'sub_66A010#0.ret': 2, 'this.field_1488': 20, 'chitin.cNetwork.m_nServiceProvider': 1, 'chitin.cNetwork.m_idLocalPlayer': 7, 'arg0.m_remotePlayerID': 8, 'this.m_bMultiPlayerViewable': 1, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'gone-unviewable': {'seed': 5, 'set': {'arg1': 9, 'this.field_148C[9]': b'A', 'this.m_nClassIndex': 2, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[2]': 2, 'sub_66A010#0.ret': 2, 'this.field_1488': 20, 'this.m_bMultiPlayerViewable': 0, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    'gone-empty-page': {'seed': 5, 'set': {'arg1': 9, 'this.field_148C[9]': b'A', 'this.m_nClassIndex': 2, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[2]': 2, 'sub_66A010#0.ret': 2, 'this.field_1488': 0, 'this.m_bMultiPlayerViewable': 1, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}},
    # the gone spell sits in two slots: the next round moves the second copy back into the first
    'gone-two-slots': {'seed': 5, 'set': {'arg1': 9, 'this.field_148C[9]': b'A', 'this.field_148C[10]': b'A', 'this.field_148C[11]': b'Potion', 'this.m_nClassIndex': 2, 'this.m_nSpellLevel': 0, 'RemoveKnownSpell#0.ret': 1, 'this.field_1654[2]': 2, 'sub_66A010#0.ret': 2, 'this.field_1488': 12, 'this.m_bMultiPlayerViewable': 0, 'GetSpellsAtLevel#0.ret.m_List.count': 1, 'GetSpellsAtLevel#0.ret.m_List.items[0].m_nID': 0, 'chitin.m_pObjectGame.m_spells.m_pList': b'OTHER', 'chitin.m_pObjectGame.m_spells.m_nCount': 1}}
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
