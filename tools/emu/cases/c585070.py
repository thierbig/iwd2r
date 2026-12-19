"""0x585070 IcewindMisc::sud_585070(CGameSprite*) -> BOOLEAN [static].

Undead/planar/animation gate.  exe (0x585070..0x58516C, cdecl, sprite in
[esp+8]):
  1. three virtual CGameSprite::GetAIType() calls ([vt+0x10], SAME slot
     both sides -- no shift), reading [ai+5] m_nGeneral vs the G_UNDEAD
     const and [ai+6] m_nRace vs R_ELEMENTAL(0x98) / R_GOLEM(0x9C).
     G_UNDEAD is a REAL image byte both sides (exe [0x847C49] ==
     ours [0xC46B39] == 4) so it compares naturally, no fixture.
  2. the DIRECT m_typeAI fields: [sprite+0x26] m_nRace==HUMAN(1) gates
     [sprite+0x27] m_nSubRace==AASIMAR(2)/TIEFLING(1) (exe has a dead
     `cmp al,al` at 0x5850C0 -- al is 1 there, pure compiler traffic).
  3. [sprite+0x50F0] m_animation.m_animation -> [ptr+4] USHORT
     m_animationID into a 17-value compare chain (0x5850DA..0x585163).

FINDING (fixed in IcewindMisc.cpp, ours' lane): the exe chain includes
0xE7C9 = ANIM_ABISHAI_WHITE (cmp at 0x5850F0, je 0x5850F5 -> mov al,1);
ours' switch lacked that case label, so abishai-white sprites returned
FALSE.  set8 pins it.

Fixture: fake sprite blob as the Machine this-anchor (the function only
reads it, so the write list stays empty), fake vtable with slot +0x10
hooked to a shared STUB_PAGE stub whose ret is the fake CAIObjectType
blob; ours-side offsets come live from layout.nested_offset (exe side
frozen listing literals).  Animation pointer planted at
m_animation.m_animation, m_animationID inside a fake CGameAnimationType.

Return contract is u8 (BOOLEAN = BYTE in AL): raw EAX upper garbage
differs by compile (exe `mov al,1`/`xor al,al` leaves the zero-extended
animID in EAX -- ret 0x7F01 on the djinni arm; ours' tail leaves
subtraction residue), but every consumer reads the byte: exe call sites
0x4BF7F8/0x4BF80C/0x567B22/0x567B49/0x71FFB2 all `test al,al` or pass
the byte on, ours' callers compare ==/!= TRUE/FALSE (CGameEffect.cpp
17436, CGameSprite.cpp 12703, IcewindCGameEffects.cpp 3619/3624).
"""

import struct

CASE = {
    'name': 'IcewindMisc::sud_585070',
    'short': 'sud_585070',
    'exe': 0x585070,
    'ours': ('map', '?sud_585070@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake sprite blob: spans m_typeAI + m_animation
    'members': (),
    'field_mapped': False,
    'returns': 'u8',            # BOOLEAN: only AL is the contract (see above)
    'extra': {},
}

_EXE_OFFS = {'type_race': 0x26, 'type_subrace': 0x27, 'anim_ptr': 0x50F0,
             'anim_id': 4, 'ai_general': 5, 'ai_race': 6, 'vcall': 0x10}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    hook = STUB_PAGE + 0x300    # same literal both sides

    spr = blk_alloc(0x5100)
    sprvt = blk_alloc(0x100)
    ai = blk_alloc(16)
    anim = blk_alloc(0x100)
    cell = blk_alloc(4)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o_race = layout.nested_offset(pdb, 'CGameSprite',
                                      ('m_typeAI', 'm_nRace'))
        o_sub = layout.nested_offset(pdb, 'CGameSprite',
                                     ('m_typeAI', 'm_nSubRace'))
        o_aptr = layout.nested_offset(pdb, 'CGameSprite',
                                      ('m_animation', 'm_animation'))
        o_id = layout.our_offsets(pdb, 'CGameAnimationType')['m_animationID'][0]
        o_gen = layout.our_offsets(pdb, 'CAIObjectType')['m_nGeneral'][0]
        o_arace = layout.our_offsets(pdb, 'CAIObjectType')['m_nRace'][0]
        o_vcall = 0x10          # both vcalls read [vt+0x10] (disasm parity)
    else:
        o_race = _EXE_OFFS['type_race']
        o_sub = _EXE_OFFS['type_subrace']
        o_aptr = _EXE_OFFS['anim_ptr']
        o_id = _EXE_OFFS['anim_id']
        o_gen = _EXE_OFFS['ai_general']
        o_arace = _EXE_OFFS['ai_race']
        o_vcall = _EXE_OFFS['vcall']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cell, 4, 'val')])
    m.uc.mem_write(cell, pack('<I', spr))

    # fake sprite: vtable, direct m_typeAI fields, animation pointer
    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + o_vcall, pack('<I', hook))
    m.uc.mem_write(spr + o_race, pack('<B', inp['typeRace']))
    m.uc.mem_write(spr + o_sub, pack('<B', inp['subRace']))
    m.uc.mem_write(spr + o_aptr, pack('<I', anim))

    # fake CAIObjectType returned by the GetAIType stub
    m.uc.mem_write(ai + o_gen, pack('<B', inp['aiGeneral']))
    m.uc.mem_write(ai + o_arace, pack('<B', inp['aiRace']))

    # fake CGameAnimationType::m_animationID
    m.uc.mem_write(anim + o_id, pack('<H', inp['animID']))

    m.add_stub({'name': 'CGameSprite::GetAIType', 'kind': 'func',
                'addr': hook, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai}})
    return m


_BASE = dict(aiGeneral=0, aiRace=0, typeRace=0, subRace=0, animID=0x1234)

SETS = {k: dict(_BASE, **v) for k, v in {
    # AI-type arms: each returns TRUE at (or just past) its own check
    'set1-undead':        dict(aiGeneral=4, typeRace=1),
    'set2-elemental':     dict(aiRace=0x98, typeRace=1),
    'set3-golem':         dict(aiRace=0x9C, typeRace=1),
    # direct m_typeAI planar-human arms
    'set4-human-aasimar': dict(typeRace=1, subRace=2),
    'set5-human-tiefling': dict(typeRace=1, subRace=1),
    # human, no subrace match: falls through into the animation chain
    'set6-human-plate3':  dict(typeRace=1, subRace=0, animID=0xEB28),
    # non-human sprite, djinni (lowest compare arm)
    'set7-djinni':        dict(typeRace=2, animID=0x7F05),
    # THE finding: exe TRUE at 0x5850F0, ours lacked the label pre-fix
    'set8-abishai-white': dict(typeRace=2, animID=0xE7C9),
    # far tail of the chain (double +0x10 sub-chain) and a plain miss
    'set9-keg3':          dict(typeRace=2, animID=0xEF70),
    'set10-false':        dict(typeRace=2),
}.items()}
