"""0x714410 CGameSprite::InitQuickSpellData, in a made-up world (tools/emu/world.py).

26 sets: 21 found by the search in that module, three type==2 SPIN sets,
one switch-type==4 set and one arg1==1 caster-loop set; they reach 144 of
the 189 basic blocks of the original (UC_HOOK_BLOCK union over build(),
which only fires at translated block starts -- an instruction-level census
shows the held-spell release arm 0x714d73/0x714d84 also executed by 17
sets by fallthrough).  The 22 true misses are assert arms (0xa0c caster
index <7 at 0x71456f, 0x6916 at 0x7145a8, 0x6917 at 0x714610, 0x9d9 at
0x714631, 0x985/0x986 list guards x11) and code dead behind the noreturn
UtilAssert 0x780c00 (0x714535 after assert 0x3e51, 0x7149ed..0x714a16
after assert 0x3e9e).

caster1-loop drives arg1==1 with the [esp+0x6c] flag false (714558 stays
untaken) so the REAL CInfGame::GetSpellcasterIndex (0x5ca5d0, consulted
via real=) return is compared at 71456a and the class loop at 714587
iterates.  arg3 is the nClass byte by reference ([esp+0x64]), arg5 is the
[esp+0x6c] boolean; pinning nClass to an invalid value stalls the run in
the real callee's CString::Format assert path.

The type==2 arms compare the resref against CGameSprite::SPIN277/278/279.
Those statics are BSS zeros in a raw image (the emu never runs dynamic
initializers -- the exe fills them at 0x6ef5e0/0x6ef5f0/0x6ef600), so bind
each side's own copy and plant the string bytes in build().  Host plants
are invisible to every verdict (c481eb0 precedent).
"""
import world

CASE = world.case(0x714410, 2446, 'CGameSprite', 'CGameSprite::InitQuickSpellData', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CInfGame::GetSpellcasterIndex', 'CGameSpriteSpellList::Find', 'CGameSpriteSpellList::Get', 'CGameSpriteGroupedSpellList::Find', 'CGameSpriteGroupedSpellList::Get'), clean=True)

CASE['extra'].update({
    'spin277_orig': 0x8F92F8,   # CGameSprite::SPIN277 (exe .data-backed BSS)
    'spin277_ours': ('map', '?SPIN277@CGameSprite@@2VCResRef@@B'),
    'spin278_orig': 0x8F92E8,   # CGameSprite::SPIN278
    'spin278_ours': ('map', '?SPIN278@CGameSprite@@2VCResRef@@B'),
    'spin279_orig': 0x8F93D0,   # CGameSprite::SPIN279
    'spin279_ours': ('map', '?SPIN279@CGameSprite@@2VCResRef@@B'),
})

SETS = {
    'draw-0': {'seed': 23, 'set': {
        'arg3': 3,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_domainSpells.m_nHighestLevel': 'void*', 'this.m_domainSpells.m_lists[6].m_List.items.0x10': 'void*'}},
    'draw-1': {'seed': 970, 'set': {
        'arg3': 7,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 1,
    }, 'fix': {}},
    'draw-2': {'seed': 44, 'set': {'arg1': 2, 'arg0': b'SPIN999\x00'}, 'fix': {}},
    'draw-3': {'seed': 3, 'set': {'GetCasterLevel#0.ret': 19077}, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {'arg1': 3}, 'fix': {}},
    'draw-5': {'seed': 5, 'set': {'arg1': 2, 'Find#1.out1': 0}, 'fix': {}},
    'draw-6': {'seed': 40, 'set': {'arg1': 2, 'arg0': b'SPIN277\x00', 'sub_763150#0.ret': 0}, 'fix': {}},
    'draw-7': {'seed': 2, 'fix': {}},
    'draw-8': {'seed': 5, 'set': {'arg1': 3}, 'fix': {}},
    'draw-9': {'seed': 1, 'fix': {}},
    'draw-10': {'seed': 22, 'set': {'arg1': 2}, 'fix': {}},
    'draw-11': {'seed': 23, 'set': {'arg3': 2, 'CanCast#0.ret': 0}, 'fix': {}},
    'draw-12': {'seed': 5, 'set': {
        'arg3': 7,
        'arg1': 1,
        'this.m_spells.m_spellsByClass[3].m_nHighestLevel': 19075,
    }, 'fix': {}},
    'draw-13': {'seed': 4, 'fix': {}},
    'draw-14': {'seed': 5, 'fix': {}},
    'draw-15': {'seed': 22, 'fix': {}},
    'draw-16': {'seed': 23, 'set': {'arg3': 3}, 'fix': {}},
    'draw-17': {'seed': 22, 'set': {'arg1': 3}, 'fix': {}},
    'draw-18': {'seed': 23, 'set': {
        'arg3': 3,
        'this.m_domainSpells.m_lists[6].m_List.count': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_domainSpells.m_nHighestLevel': 'void*', 'this.m_domainSpells.m_lists[6].m_List.items.0x10': 'void*'}},
    'draw-19': {'seed': 23, 'set': {
        'arg3': 3,
        'GetCasterLevel#0.ret': 3,
        'CancelRequest#0.ret': 2,
        'GetAbilityCount#1.ret': 5,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-20': {'seed': 23, 'set': {
        'arg3': 3,
        'this.m_domainSpells.m_lists[5].m_List.items.0x0': 254,
        'GetAbilityCount#1.ret': 3,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    # SPIN arms: the planted statics make the exe's inline resref compares at
    # 714c9f/714cd2/714d12 match, so the feat checks fire: 714cb9 pushes 0x5
    # (ARTERIAL_STRIKE), 714cf7 pushes 0x1b (HAMSTRING), 714d2f+ pushes 0x31
    # (RAPID_SHOT); stub ret 0 = feat missing -> 714d2b mov [esi+0x3a],1
    # (m_bDisabled), ret 1 = feat present -> no disable.  draw-2 (SPIN999)
    # stays the no-match path.
    'spin277-ok': {'seed': 40, 'set': {
        'arg1': 2, 'arg0': b'SPIN277\x00', 'sub_763150#0.ret': 1,
    }, 'fix': {}},
    'spin278-dis': {'seed': 40, 'set': {
        'arg1': 2, 'arg0': b'SPIN278\x00', 'sub_763150#0.ret': 0,
    }, 'fix': {}},
    'spin279-ok': {'seed': 40, 'set': {
        'arg1': 2, 'arg0': b'SPIN279\x00', 'sub_763150#0.ret': 1,
    }, 'fix': {}},
    # default arm of the arg1 switch
    'case4': {'seed': 40, 'set': {'arg1': 4}, 'fix': {}},
    # arg1==1 path with the arg5 flag false: exe 714558 jne 7146c5 stays
    # untaken, so the real CInfGame::GetSpellcasterIndex (0x5ca5d0) return is
    # checked against 7 at 71456a and the class-level loop at 714587 runs its
    # five rounds (71456a/714587 iterate, exit 714591 jae 714af1).  The two
    # Find stubs steer past the entry duplicate check (714503 -> 71453a) and
    # keep arg1==1 (the 7144b7 Find must stay false or 7144bb forces type 4).
    'caster1-loop': {'seed': 40, 'set': {
        'arg1': 1, 'arg0': b'SPIN999\x00', 'arg5': 0,
        'CSpellResRefList::Find#0.ret': 0,
        'CSpellResRefList::Find#1.ret': 1,
    }, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    for key in ('spin277', 'spin278', 'spin279'):
        m.uc.mem_write(addrs[key + '_' + side], (key.upper() + '\0').encode())
    return m
