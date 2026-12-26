"""0x401AA0 CResSpell::GetAbilityEffect(this, nAbility, nEffect, a4) ->
ITEM_EFFECT* -- thiscall ret 0xC (3 stack args).  Companion to
c401630 (CResSpell's twin at CResItem); c401630's layout seed pattern
is reused, plus the header itemFlags 0x4000 duration arm that case
never fired (its headers left itemFlags 0).

exe decode (0x401AA0-0x401B1C, 127 bytes, this=ecx):
[ecx+0x5c] (m_bParsed) test -> NULL 0x401AA7; nAbility =
[esp+0xc] test jl -> NULL 0x401AAF; esi = [ecx+0x58] (m_pHeader),
dx = WORD [esi+0x68] (abilityCount, zero-ext), nAbility >= count ->
NULL 0x401ABC (jge, exclusive); edx = [ecx+0x50] (m_pAbilities),
lea eax,[eax+eax*4] 0x401AC1 + lea [edx+eax*8] 0x401AC4 = nAbility*
0x28 (sizeof SPELL_ABILITY); nEffect = [esp+0x10] jl -> NULL
0x401ACD; di = WORD [pAbility+0x1e] (effectCount), nEffect >= count
-> NULL 0x401AD7 (EXCLUSIVE bound -- the c401630 finding class,
ours already fixed here); di = WORD [pAbility+0x20]
(startingEffect) + nEffect 0x401AE1; edx = [ecx+0x54] (m_pEffects),
ecx = [esi+0x18] (header itemFlags), lea eax,[eax+eax*2] 0x401AE9 +
shl 4 0x401AEC = idx*0x30 (sizeof ITEM_EFFECT), + m_pEffects
0x401AEF = returned pointer; test ch,0x40 0x401AF1 (itemFlags &
0x4000 via the high byte) je skip -> plain return 0x401B1A.
duration arm: cl = BYTE [esi+0x72] 0x401AF8 (field_72), dl = BYTE
[esi+0x73] 0x401AFD (field_73), pop edi/esi 0x401B00-01, imul ecx,
[esp+0xc] 0x401B02 = field_72 * a4 (a4 SIGNED dword, [esp+0xc] is
the third stack arg after the two pops), + field_73 0x401B07, x7
via lea edx,[ecx*8] / sub edx,ecx 0x401B09-10, mov [eax+0xe],edx
0x401B12 (ITEM_EFFECT.duration, +0xE), ret 0xC 0x401B15.  NULL arm
xor eax,eax 0x401B18, pop/pop/ret 0xC 0x401B1C.

ours (src/CResSpell.cpp:42 `ITEM_EFFECT* CResSpell::GetAbilityEffect
(int nAbility, int nEffect, int a4)`): same gates in source order,
pEffect = &m_pEffects[m_pAbilities[nAbility].startingEffect +
nEffect], and `pEffect->duration = 7 * (m_pHeader->field_73 + a4 *
m_pHeader->field_72)` -- identical value math (a4*field_72 +
field_73, x7); returns NULL through the same four gates.  No source
fix needed this row; the case pins the boundary and the duration arm
against the exe.

Fixture (c401630 pattern): header blob with WORD abilityCount +0x68,
DWORD itemFlags +0x18, BYTEs field_72/field_73 +0x72/+0x73; a
2-entry ability table (0x28 stride: effectCount WORD +0x1e,
startingEffect WORD +0x20); an 8-entry effect table (0x30 stride,
duration +0xE).  CResSpell member seeds go through
ctx['off'][side] (annotated 0050/0054/0058/005C in src/CResSpell.h;
no hand math).  Blocks allocated in fixed order so both sides' bump
addresses match; the returned POINTER compares (returns 'u32') and
the duration write lands in the heap effects block, which final_state
replays.

Sets: in-bounds with itemFlags 0 (pointer returned, duration NOT
written), the exclusive boundary (nEffect == effectCount -> NULL),
the 0x4000 duration arm (a4=2, field_72=3, field_73=5 -> duration
7*(3*2+5)=77 at effects+0x60+0xE), negative nEffect, ability out of
range, m_bParsed 0, zero effectCount, and a NEGATIVE a4 duration
(flags 0x4000, a4=-1 -> 7*(2*-1+1) = -7, signed dword store both
sides).
"""
import struct

CASE = {
    'name': 'CResSpell::GetAbilityEffect',
    'short': 'ability/effect lookup, 0x4000 scales duration by caster level',
    'exe': 0x401AA0,
    'ours': ('map', '?GetAbilityEffect@CResSpell@@QAEPAUItem_effect_st@@HHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResSpell',
    'this_size': 0x60,
    'members': ('m_pAbilities', 'm_pEffects', 'm_pHeader', 'm_bParsed'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}

AB_SIZE = 0x28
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
    a2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nAbility', a0, 4, 'val'), ('nEffect', a1, 4, 'val'),
                 ('a4', a2, 4, 'val')])

    # ability[0]: effectCount 3 startingEffect 1; ability[1]: count 0
    # start 5 (the zero-count arm lives at index 1).
    for i, (count, start) in enumerate(zip(inp['counts'], inp['starts'])):
        m.uc.mem_write(abilities + i * AB_SIZE + 0x1E,
                       struct.pack('<HH', count, start))
    m.uc.mem_write(hdr + 0x68, struct.pack('<H', inp['abcount']))
    m.uc.mem_write(hdr + 0x18, struct.pack('<I', inp['flags']))
    m.uc.mem_write(hdr + 0x72, struct.pack('<BB', inp['f72'], inp['f73']))

    off = ctx['off'][side]
    m.set_this(off['m_pAbilities'], struct.pack('<I', abilities))
    m.set_this(off['m_pEffects'], struct.pack('<I', effects))
    m.set_this(off['m_pHeader'], struct.pack('<I', hdr))
    m.set_this(off['m_bParsed'], struct.pack('<I', inp['parsed']))
    m.set_arg('nAbility', 0, struct.pack('<i', inp['ability']))
    m.set_arg('nEffect', 0, struct.pack('<i', inp['effect']))
    m.set_arg('a4', 0, struct.pack('<i', inp['a4']))
    return m


SETS = {
    'set1-in-bounds':    dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=2,
                              flags=0, f72=3, f73=5, a4=2),
    'set2-boundary-eq':  dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=3,
                              flags=0, f72=3, f73=5, a4=2),
    'set3-duration-arm': dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=1,
                              flags=0x4000, f72=3, f73=5, a4=2),
    'set4-effect-neg':   dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=-1,
                              flags=0x4000, f72=3, f73=5, a4=2),
    'set5-ability-oob':  dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=2, effect=0,
                              flags=0x4000, f72=3, f73=5, a4=2),
    'set6-unparsed':     dict(parsed=0, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=1,
                              flags=0x4000, f72=3, f73=5, a4=2),
    'set7-zero-count':   dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=1, effect=0,
                              flags=0, f72=3, f73=5, a4=2),
    'set8-duration-neg': dict(parsed=1, abcount=2, counts=[3, 0],
                              starts=[1, 5], ability=0, effect=1,
                              flags=0x4000, f72=2, f73=1, a4=-1),
}
