"""0x6724D0 CScreenStore::OnPortraitLClick, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 100 of the 115
basic blocks of the original. The head gates: 0x6724E1 needs
m_cUIManager.GetPanel(1)->m_bActive (session-tail and the deep sets);
0x672505 needs panel 5 with IsCharacterInRange false; 0x672510-0x67251D
needs IsCharacterAlive false (exe 0x673930 is static/cdecl). The deep
sets drive the inlined GetCharacterId 0x452FE0, the demand loop (session-tail
reaches UpdateDemandCharacters 0x42d860), both GetShare 0x599A50 rounds,
GetAIType, both CMessage101 sends and both switch arms 4/5; the spell-cost
walk 0x6727E9 runs because UpdateSpellItems 0x677610 fills m_lSpellItems.
Unreached, all structural:
- 0x672576 dead loop pre-header merge (bp=0 < 6 always) and 0x67258A, the
  demand-loop compare, entered only by fall-through (mid-TB, UC_HOOK_BLOCK
  never fires; the loop itself IS driven, see session-tail);
- 0x6726BD/0x6726FD/0x67295D operator-new null arms (stub allocator never
  fails; exe would store the vtable into NULL);
- 0x6727AD dead tail behind the noreturn assert 0x410 (0x780C00);
- 0x67282A/0x67289A assert arms 0xD3B/0xD20 (SetTop{Identify,Group}Item's
  0 <= top <= count folded to a signed count >= 0) and 0x67291E the
  pGame-null assert 0x436, with 0x67283F/0x6728AF/0x672933 the dead
  add esp,0x10 behind those noreturn asserts;
- 0x672864/0x6728D0 the identify/group cost-walk bodies: the exe fills
  those lists only from a real store/bag, ours' UpdateIdentifyCost/
  UpdateGroupCost read side-by-side arm-for-arm (0xC selected, 0x18 value).
"""
import world

CASE = world.case(0x6724D0, 1325, 'CScreenStore', 'CScreenStore::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 31},
    'draw-1': {'seed': 55, 'set': {
        'this.m_pMainPanel.m_nID': 2,
        'GetShare#1.ret': 3,
        'InvalidateRect#0.ret': 0,
    }},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 14},
    'draw-5': {'seed': 1, 'set': {'this.m_pMainPanel': 0}},
    'draw-6': {'seed': 1, 'set': {
        'this.m_pMainPanel.m_nID': 1,
        'GetShare#0.ret': 4,
        'InvalidateRect#0.ret': 1,
    }},
    'draw-7': {'seed': 33},
    'draw-8': {'seed': 1},
    # 0x67251D exit arm: panel 5, not in range, sprite alive
    'panel5-alive': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x1).m_bActive': 1,
        'this.m_pMainPanel.m_nID': 5,
        'IsCharacterInRange#0.ret': 0,
        'IsCharacterAlive#0.ret': 1,
    }},
    # panel 5, not in range, dead: the whole deep path + the case-5
    # spell arm (UpdateSpellItems + the inlined UpdateSpellCost walk).
    # The share world must be self-consistent: the GetShare ids come from
    # the exe's inlined GetCharacterId 0x452FE0 (bound-check nPortrait <
    # m_nCharacters [pGame+0x3846], then read m_characterPortraits[nPortrait]
    # [pGame+0x382E]) -- GetShare#0 looks up m_characterPortraits[arg0] and
    # #1 m_characterPortraits[old m_nSelectedCharacter]. world.value() draws
    # out2.m_id as the id passed to GetShare unless pinned -- so pin the ids
    # at the source (m_characterPortraits, 0x382E; NOT m_characters 0x3816,
    # which only feeds the demand-loop scan) to match.
    # The exe releases [pShare+0x5c] (0x672712/0x67273A), ours releases
    # the lookup id (CScreenStore.cpp:746): equal because GetShare
    # validates entry.m_objectId == (SHORT)index and AddObject sets
    # obj->m_id to that same *index (CGameObjectArray.cpp:393,407).
    'panel5-deep-spell': {'seed': 3, 'set': {
        'this+0x30.GetPanel(0x1).m_bActive': 1,
        'arg0': 0,
        'this.m_nSelectedCharacter': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.m_pObjectGame.m_characterPortraits[0]': 770,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 771,
        'this.m_pMainPanel.m_nID': 5,
        'IsCharacterInRange#0.ret': 0,
        'IsCharacterAlive#0.ret': 0,
        'this.m_lSpellItems.count': 2,
        'GetShare#0.ret': 0, 'GetShare#1.ret': 0,
        'GetShare#0.out2.m_id': 770, 'GetShare#1.out2.m_id': 771,
    }},
    # same but panel 4: the case-4 identify arm (UpdateIdentifyItems +
    # the inlined SelectAllIdentifyItems(FALSE) / SetTopIdentifyItem /
    # UpdateIdentifyCost walks)
    'panel5-deep-identify': {'seed': 4, 'set': {
        'this+0x30.GetPanel(0x1).m_bActive': 1,
        'arg0': 0,
        'this.m_nSelectedCharacter': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.m_pObjectGame.m_characterPortraits[0]': 770,
        'chitin.m_pObjectGame.m_characterPortraits[1]': 771,
        'this.m_pMainPanel.m_nID': 4,
        'IsCharacterInRange#0.ret': 0,
        'IsCharacterAlive#0.ret': 0,
        'this.m_lIdentifyItems.count': 2,
        'GetShare#0.ret': 0, 'GetShare#1.ret': 0,
        'GetShare#0.out2.m_id': 770, 'GetShare#1.out2.m_id': 771,
    }},
    # session open, client, not host: the demand loop (match at i=0),
    # both GetShare SUCCESS (deep path with the real CMessage101 runs),
    # the case-2 group aggregation and the networked tail (messages,
    # UpdateMainPanel, the invalidate chain, the pGame assert)
    'session-tail': {'seed': 61, 'set': {
        'this+0x30.GetPanel(0x1).m_bActive': 1,
        'arg0': 0,
        'this.m_pMainPanel.m_nID': 2,
        'IsCharacterInRange#0.ret': 1,
        'this.m_nSelectedCharacter': 2,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.cNetwork.m_nServiceProvider': 1,
        'chitin.m_pObjectGame.m_nCharacters': 6,
        'chitin.m_pObjectGame.m_characterPortraits[0]': 770,
        'chitin.m_pObjectGame.m_characterPortraits[2]': 771,
        'chitin.m_pObjectGame.m_characters[0]': 770,
        'this.m_lGroupItems.count': 2,
        'GetShare#0.ret': 0, 'GetShare#1.ret': 0,
        'GetShare#0.out2.m_id': 770, 'GetShare#1.out2.m_id': 771,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
