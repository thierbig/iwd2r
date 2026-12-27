"""0x66C790 CScreenSpellbook::MemorizeSpell, in a made-up world (tools/emu/world.py).

12 sets: the button keeps to 0..7 and the class tab to 0..6, the sizes of
the arrays; cls-assert fires the line-76 class-bound assert; four plain
draws wander the known-spell tail; append-tail and match-tail drive the
shared update tail (66ca37..66cadc) through the domain arm. Both tail
sets pin field_1670 == m_nClassIndex == 2 (domain arm twice, level 2
below the line-1763 assert), GetRemainingSpellSlots ret 5 (a plain stub
on both sides: ours is out-of-line at 0x7bf3a0 behind the ILT thunk at
0x40cf27), AddDomainSpell ret 1, both Finds ret 1, and one entry planted
in arg0.m_domainSpells.m_lists[2].m_List -- the real GetSpellsAtLevel
0x58fe80 indexes m_lists by the same nLevel on both sides. append-tail
starts with field_1488 == 0, so slot 0 is new: field_148C[0] gets the
resRef, field_154C[0]/field_15AC[0] the entry's field_8/field_4, and the
count bumps to 1. match-tail starts with field_1488 == 1 and
field_148C[0] equal to field_160C[3] (b'00TEST01' pinned on both), so
the loop takes the equal-slot arm and returns early -- the count stays 1.
level-8 walks the last valid spell level (exe guards cmp ecx,9/jb at
66c812 and 66c943, ours nLevel < CSPELLLIST_MAX_LEVELS with
CSPELLLIST_MAX_LEVELS == 9 -- both continue at 8), level-9-assert fires
the line-1763 spell-level assert on the first round; spells-empty-assert
and spells-index-assert fire the FileFormat.h 2428/2429 asserts behind
CGameSpriteSpellList::Find (m_List.size() > 0, nIndex < size), and
sheet-scan advances the known-sheet match loop past one non-matching
slot (66ca64/66ca6c). They reach 49 of the 55 basic blocks. The other 6
are dead tails after noreturn UtilAssert 0x780c00 (66c7d3 66c82d 66c95d
66ca01 66ca30 after the assert bodies, and 66c948 -- a second copy of
the line-1763 guard whose first round always asserted first).
"""
import world

CASE = world.case(0x66C790, 864, 'CScreenSpellbook', 'CScreenSpellbook::MemorizeSpell', real=('CGameSpriteGroupedSpellList::GetSpellsAtLevel', 'CGameSpriteSpells::GetSpellsAtLevel', 'CGameSpriteSpellList::Get', 'CGameSpriteSpells::Get'))

SETS = {
    'draw-0': {'seed': 394, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-1': {'seed': 74, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-2': {'seed': 2, 'set': {'arg1': 3, 'this.m_nClassIndex': 2}},
    'draw-3': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 2}},
    'draw-4': {'seed': 21, 'set': {'arg1': 1, 'this.m_nClassIndex': 1}},
    'cls-assert': {'seed': 5, 'set': {'arg1': 0, 'this.m_nClassIndex': 7}},   # line 76 assert
    # plain draws that reach further than the keyed sets
    'seed-43': {'seed': 43, 'set': {}},
    'seed-77': {'seed': 77, 'set': {}},
    'seed-101': {'seed': 101, 'set': {}},
    'seed-143': {'seed': 143, 'set': {}},
    # the shared update tail: non-empty domain list at m_lists[2] (real
    # GetSpellsAtLevel), both Finds true, then append a new slot ...
    'append-tail': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 2, 'this.field_1488': 0,
        'GetRemainingSpellSlots#0.ret': 5, 'AddDomainSpell#0.ret': 1,
        'Find#0.ret': 1, 'Find#1.ret': 1,
        'arg0.m_domainSpells.m_lists[2].m_List.count': 1}},
    # ... or update the slot whose resRef is already on the sheet
    'match-tail': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 2, 'this.field_1488': 1,
        'this.field_160C[3]': b'00TEST01', 'this.field_148C[0]': b'00TEST01',
        'GetRemainingSpellSlots#0.ret': 5, 'AddDomainSpell#0.ret': 1,
        'Find#0.ret': 1, 'Find#1.ret': 1,
        'arg0.m_domainSpells.m_lists[2].m_List.count': 1}},
    # the last valid spell level: both sides must CONTINUE here (exe
    # cmp ecx,0x9 / jb 66c830), driving the second-round GetSpellsAtLevel
    'level-8': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 8, 'GetRemainingSpellSlots#0.ret': 5,
        'AddDomainSpell#0.ret': 1, 'Find#0.ret': 0,
        'arg0.m_domainSpells.m_lists[8].m_List.count': 1}},
    # ... and 9 fires the ObjCreature.h 1763 assert on both sides
    'level-9-assert': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 9, 'GetRemainingSpellSlots#0.ret': 5}},
    # Find#0 true but the list it names is empty: FileFormat.h 2428
    'spells-empty-assert': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 2, 'this.field_160C[3]': b'00TEST01',
        'GetRemainingSpellSlots#0.ret': 5, 'AddDomainSpell#0.ret': 1,
        'Find#0.ret': 1,
        'arg0.m_domainSpells.m_lists[2].m_List.count': 0}},
    # ... and an out-of-range index: FileFormat.h 2429
    'spells-index-assert': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 2, 'this.field_160C[3]': b'00TEST01',
        'GetRemainingSpellSlots#0.ret': 5, 'AddDomainSpell#0.ret': 1,
        'Find#0.ret': 1, 'Find#1.ret': 1, 'Find#1.out2': 5,
        'arg0.m_domainSpells.m_lists[2].m_List.count': 1}},
    # the match loop walks past slot 0 (drawn resRef) and matches slot 1
    'sheet-scan': {'seed': 1, 'set': {
        'arg1': 3, 'this.field_1670': 2, 'this.m_nClassIndex': 2,
        'this.m_nSpellLevel': 2, 'this.field_1488': 2,
        'this.field_160C[3]': b'00TEST01', 'this.field_148C[1]': b'00TEST01',
        'GetRemainingSpellSlots#0.ret': 5, 'AddDomainSpell#0.ret': 1,
        'Find#0.ret': 1, 'Find#1.ret': 1,
        'arg0.m_domainSpells.m_lists[2].m_List.count': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
