"""0x401630 CResItem::GetAbilityEffect(this, nAbility, nEffect) ->
ITEM_EFFECT* -- stdcall ret 8 (2 stack args).

exe decode (0x401630 listing, this=ecx): [this+0x5c] (m_bParsed) == 0
-> NULL 0x401636; nAbility < 0 -> NULL 0x40163e; edx = [this+0x58]
(m_pHeader), esi = WORD [hdr+0x68] (abilityCount), nAbility >= count
-> NULL 0x40164b (jae-shaped jge); pAbility = [this+0x50]
(m_pAbilities) + nAbility*0x38 (lea *8 - n, <<3 -- sizeof
ITEM_ABILITY); nEffect < 0 -> NULL 0x401662; esi = WORD
[pAbility+0x1e] (effectCount), nEffect >= effectCount -> NULL
0x40166c (EXCLUSIVE bound); idx = WORD [pAbility+0x20]
(startingEffect) + nEffect; return [this+0x54] (m_pEffects) +
idx*0x30 (lea eax*3, shl 4).

FINDING + fix (this case's run): ours (src CResItem.cpp
GetAbilityEffect) tested `nEffect <= effectCount` -- INCLUSIVE --
while the exe's `cmp nEffect, effectCount / jge 0x401687` @0x40166c
is EXCLUSIVE.  For effectCount == 0 the exe never returns an effect
(jge taken for every nEffect >= 0) while ours returned
&m_pEffects[startingEffect], a slot past the ability's effect run --
an out-of-bounds read risk the exe does not have.  Fixed ours to
`nEffect < ...`; the boundary sets pin the repaired arm.

Fixture: header blob with WORD abilityCount at +0x68, a 2-entry
ability table (effectCount WORD +0x1e, startingEffect WORD +0x20 of
each 0x38 entry) and an 8-entry effect table (0x30 stride) -- only
the returned POINTER is compared (returns 'u32'), all three blocks
allocated in fixed order so both sides' bump addresses match.  Seeds
through ctx['off'][side] (ours drifts nothing today: m_pAbilities
0x50, m_pEffects 0x54, m_pHeader 0x58, m_bParsed 0x5c, but no hand
math).

Sets: in-bounds mid-run effect, the exclusive boundary (nEffect ==
effectCount -> NULL) for a nonzero count, the effectCount == 0 arm,
both negative args, ability out of range, m_bParsed 0, and ability 1
in-bounds.
"""

import struct

CASE = {
    'name': 'CResItem::GetAbilityEffect',
    'short': 'CResItem::GetAbilityEffect',
    'exe': 0x401630,
    'ours': ('map', '?GetAbilityEffect@CResItem@@QAEPAUItem_effect_st@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}

AB_SIZE = 0x38
EF_SIZE = 0x30


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    abilities = blk_alloc(2 * AB_SIZE)
    effects = blk_alloc(8 * EF_SIZE)
    hdr = blk_alloc(0x80)
    this = blk_alloc(CASE['this_size'])
    a0 = blk_alloc(4)
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nAbility', a0, 4, 'val'), ('nEffect', a1, 4, 'val')])

    # ability[0]: effectCount 3 startingEffect 1; ability[1]: count 0
    # start 5 (the zero-count arm lives at index 1).
    for i, (count, start) in enumerate(zip(inp['counts'], inp['starts'])):
        m.uc.mem_write(abilities + i * AB_SIZE + 0x1E,
                       struct.pack('<HH', count, start))
    m.uc.mem_write(hdr + 0x68, struct.pack('<H', inp['abcount']))

    off = ctx['off'][side]
    m.set_this(off['m_pAbilities'], struct.pack('<I', abilities))
    m.set_this(off['m_pEffects'], struct.pack('<I', effects))
    m.set_this(off['m_pHeader'], struct.pack('<I', hdr))
    m.set_this(off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.set_arg('nAbility', 0, struct.pack('<i', inp['ability']))
    m.set_arg('nEffect', 0, struct.pack('<i', inp['effect']))
    return m


SETS = {
    'set1-in-bounds':     dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=0, effect=2),
    'set2-boundary-eq':   dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=0, effect=3),
    'set3-effect-neg':    dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=0, effect=-1),
    'set4-ability-neg':   dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=-1, effect=0),
    'set5-ability-oob':   dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=2, effect=0),
    'set6-unparsed':      dict(parsed=0, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=0, effect=1),
    'set7-zero-count':    dict(parsed=1, abcount=2, counts=[3, 0],
                               starts=[1, 5], ability=1, effect=0),
    'set8-ability1-ok':   dict(parsed=1, abcount=2, counts=[0, 2],
                               starts=[9, 4], ability=1, effect=1),
}
