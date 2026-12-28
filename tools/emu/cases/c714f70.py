"""0x714F70 CGameSprite::GetSpellQuickButtons, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 109 of the 126
basic blocks of the original.  Full side-by-side of the 464-byte exe fn
(714F70..7155BF) vs src/CGameSprite.cpp:37855 - zero divergence: prologue
pGame = ds:0x8cf6dc->[0x1c54] with NO null assert on either side;
GetSpellcasterIndex 0x5ca5d0(const BYTE&), assert 2572/0xa0c `cmp esi,7; jb`
unsigned both sides (ours UINT), pSpells = this+idx*0x100+0x4284,
m_nHighestLevel [edi+0xfc] with unsigned jb level loop; the 2514/0x9d2 assert
is emitted 4x by VC6 (715046/71507a/7150bf/7154b1) vs ours once - every
re-emission is dominated by the same loop guard nLevel<10; bard/sorcerer
gate (idx==0||5 -> field_18==0 continue), entry gates field_C&1 then
field_4==0||field_8==0 in ours' order, m_spells.Get asserts 0x28c unsigned
nID<count + 0x28d m_pList!=NULL then an 8-byte CResRef read; inlined CSpell
ctor (resref="" via 0x78ad40 + pRes=NULL) then SetResRef 0x4699f0(TRUE,TRUE)
- ours owns that CResHelper twin out-of-line (T224/T252 precedent);
Demand 0x54a380 FALSE -> continue WITHOUT Release (715219 je 7154f7),
pRes==NULL -> Release 0x54a3c0 + continue, SPWI110 inline 2-dword cmp vs
ds:0x8f9480/84 -> Release + continue, all == ours; GetCasterLevel 0x75e940
returns SHORT ax with signed `cmp ax,1; jle` clamp == ours' <2->1;
ability loop GetAbilityCount 0x54a3e0 jle-skip, GetAbility 0x54a4a0 called
twice per iteration (check then save) == ours' two calls, minCasterLevel
WORD at +0x10 with signed `jg` break, pAbility loop-carried at [esp+0x24]
(faithful to ours' NOTE that it persists across spells); button gate
pAbility!=NULL && quickSlotType WORD+2 == 2; new CButtonData 0x3c with the
ctor inlined (m_icon=""/m_launcherIcon=""/m_launcherName=-1/m_name=-1/
m_count=0/m_bDisabled=0/m_bDisplayCount=1 + out-of-line CAbilityId call
0x504630 = ours verbatim; "" in an 8-byte CResRef is all-zero bytes so the
default-ctor 0x78a960 vs operator=("") 0x78ad40 mix is byte-identical);
m_icon = CResRef(CString(quickSlotIcon)) via global 0x8c1758 temp +
0x7fcd57 operator=(char*) + 0x78acc0 CResRef::operator=(CString);
m_abilityId.m_res = cResRef 0x78ac30, m_itemType WORD+0x1a=1, m_targetType
= movzx byte[pAbility+0xc] -> WORD+0x28; GetCasterType 0x54ad90 with the
dec/dec/sub switch 1->0/2->1/4->2/default 0; GetActiveStats inlined
(cmp [this+0x72a4] -> lea +0x920/+0x1778), m_disabledSpellTypes stride 4
at +0xe4c -> m_bDisabled; GetGenericName 0x54acd0 twice -> field_10 (+0x2a)
and m_name (+0x8); GetClassSuffixStringRef 0x5421f0 -> field_18 (+0x32),
nClass (+0x36), nLevel+1 inc-cl (+0x37), WORD+0x38=0; CanCast 0x7166d0
FALSE -> m_bDisabled=1 then field_18 = GetClassBeyondCastingAbilityStringRef
0x542270, same store order as ours; nCount select 0/5 -> pLevel->field_18
([reg+0x14]) else pEntry->field_8 (+0x8), signed `jg` == ours' nCount<1;
AddTail 0x7fbe4e; cSpell.Release() 0x54a3c0 every iteration followed by the
inlined ~CResHelper arm (715508-715542: resref != "" via 0x78ab40,
helper-ptr guard, CancelRequest 0x77e370, ReleaseResObject 0x787ce0 via
0x8cf6d8+0x542) == ours' scope-end dtor (T252); both epilogues return pList.

17 missed blocks classified, all benign: 2 failed-new arms (714fc7
CGameButtonList, 715367 CButtonData - new 0x7fc95b never fails in emu);
9 dead add-esp,0x10 tails behind noreturn UtilAssert 0x780c00 (71500e 0xa0c,
715060/715094 0x9d2, 7150d9, 715102 0x97c, 715127 0x97d, 715188 0x28c,
7151a8 0x28d, 7154cd 0x9d2); 3 dominated duplicate-assert bodies that cannot
fire (7150c4 0x9d2 recheck, 715112 0x97d nIndex<count recheck after 71510c,
7154b8 0x9d2 recheck of the same nLevel slot); 2 assert bodies unreachable
with our plants (7150ed 0x97c begin==NULL needs a never-constructed zeroed
m_List, 715193 0x28d m_pList!=NULL - planted non-NULL); 1 TB-start
fallthrough join (71552d, inlined ~CResHelper arm entered mid-TB from
covered 715529 - provably executed).
"""
import world

CASE = world.case(0x714F70, 1611, 'CGameSprite', 'CGameSprite::GetSpellQuickButtons', real=('CAbilityId::CAbilityId',), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'GetCasterType#0.ret': 4,
    }, 'fix': {}},
    'draw-1': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'chitin.m_pObjectGame.GetSpellcasterIndex(0x1)': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
    'draw-2': {'seed': 437, 'set': {'chitin.m_pObjectGame.m_spells.m_pList.name': b'SPWI110'}, 'fix': {}},
    'draw-3': {'seed': 459, 'set': {'GetCasterLevel#0.ret': 2}, 'fix': {}},
    'draw-4': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'CanCast#0.ret': 0,
    }, 'fix': {}},
    'draw-5': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'this.m_bAllowEffectListCall': 0,
        'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items[0].field_8': 4294967295,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'fix': {}},
    'draw-7': {'seed': 1, 'fix': {}},
    'draw-8': {'seed': 10, 'set': {'this.m_spells.m_spellsByClass[0].m_lists[0].field_18': 27}, 'fix': {}},
    'draw-9': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'GetCasterType#0.ret': 2,
    }, 'fix': {}},
    'draw-10': {'seed': 437, 'set': {
        'GetAbility#0.ret.0x10': 1,
        'GetAbility#1.ret.0x0': 131072,
        'chitin.m_pObjectGame.GetSpellcasterIndex(0x1)': 0,
        'Demand#2.ret': 0,
        'this.m_spells.m_spellsByClass[0].m_nHighestLevel': 6,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
    'draw-11': {'seed': 4, 'set': {
        'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.count': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_spells.m_nCount': 'void*', 'this.m_spells.m_spellsByClass[1].m_lists[0].m_List.items.0x8': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
