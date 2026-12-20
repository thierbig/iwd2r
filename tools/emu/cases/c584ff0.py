"""0x584FF0 IcewindMisc::IsLiving(CGameSprite*) -> BOOLEAN [static].

Living test (end 0x585067; NO NULL assert; `push esi`, arg1 =
[esp+8]):
  1. vcall `call [eax+0x10]` (0x584FF9) GetAIType -> CAIObjectType&;
     `mov cl, byte [eax+5]; cmp cl, byte [0x847c49]` (0x584FFC/FFF)
     m_nGeneral == G_UNDEAD -> FALSE (0x585064).  The exe reads the
     constant from its image (byte 0x04, verified); ours folds the
     CAIOBJECTTYPE_G_UNDEAD define -- no image watch, the undead set
     pins the constant (any ours value != 4 flips it DIFF).
  2. second GetAIType vcall (0x58500B); `cmp byte [eax+6], 0x9c`
     (0x58500E) m_nRace == R_GOLEM (156) -> FALSE.
  3. `mov ecx,[esi+0x50f0]` (0x585014) m_animation.m_animation ptr;
     `mov ax, word [ecx+4]` m_animationID; switch hits -> FALSE
     (0x585064): ==0xE252; < branch: ==0xE228, ==0x7902, ==0xE218,
     ==0xE238; > branch: 0xEB08 / +0x10 / +0x10 -> 0xEB08 / 0xEB18 /
     0xEB28.  Default TRUE (`mov al,1` 0x585040 / 0x58504B / 0x585060).

Fixture: fake CGameSprite blob (0x5100 -- spans the 0x50F0 anim-ptr
field) with synthetic vtable -- slot +0x10 = GetAIType hook returning
a fixed aitype block (m_nGeneral byte +5 / m_nRace byte +6 seeded per
set), every other slot a named noreturn tripwire; anim ptr + id word
seeded per side (exe literals 0x50F0/+4 vs layout.our_offsets
CGameObject/CAIObjectType + CGameSprite+CGameAnimation /
CGameAnimationType).  Same lanes as IsOutsider (c584cb0).  Return
contract: BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsLiving',
    'short': 'IsLiving',
    'exe': 0x584FF0,
    'ours': ('map', '?IsLiving@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake CGameSprite blob: spans 0x50F0
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literals: m_nGeneral +5 / m_nRace +6 in the aitype block
# (0x584FFC / 0x58500E), anim ptr 0x50F0 / id +4 (0x585014/0x58501C).
_EXE_OFFS = {'aiGen': 5, 'aiRace': 6, 'animPtr': 0x50F0, 'animId': 4}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x5100)     # fake CGameSprite (arg1 + state anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    ai = blk_alloc(0x10)        # GetAIType result block
    anim = blk_alloc(8)         # CGameAnimationType block (id word)
    cells = blk_alloc(4)        # the 1 scalar arg cell
    AIV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai_type = layout.our_offsets(pdb, 'CAIObjectType')
        ai_gen = ai_type['m_nGeneral'][0]
        ai_race = ai_type['m_nRace'][0]
        anim_ptr = (layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
                    + layout.our_offsets(pdb, 'CGameAnimation')
                    ['m_animation'][0])
        anim_id = (layout.our_offsets(pdb, 'CGameAnimationType')
                   ['m_animationID'][0])
    else:
        ai_gen, ai_race = _EXE_OFFS['aiGen'], _EXE_OFFS['aiRace']
        anim_ptr, anim_id = _EXE_OFFS['animPtr'], _EXE_OFFS['animId']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the aitype block's general/race bytes and the anim id word.
    m.uc.mem_write(ai + ai_gen, bytes([inp['general']]))
    m.uc.mem_write(ai + ai_race, bytes([inp['race']]))
    m.uc.mem_write(spr + anim_ptr, pack('<I', anim))
    m.uc.mem_write(anim + anim_id, pack('<H', inp['animId']))

    # synthetic vtable: slot +0x10 = GetAIType hook, rest tripwires.
    m.uc.mem_write(spr, pack('<I', vt))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x10, pack('<I', AIV))

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': AIV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': ai}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    return m


_BASE = dict(general=5, race=0, animId=0x1234)

SETS = {k: dict(_BASE, **v) for k, v in {
    # G_UNDEAD (4, exe image byte at 0x847c49) -> FALSE.
    's1-undead':      dict(general=4),
    # R_GOLEM (0x9C = 156) -> FALSE.
    's2-golem':       dict(race=156),
    # race boundary straddles (155/157) -> living.
    's3-golem-1':     dict(race=155),
    's4-golem-p1':    dict(race=157),
    # all eight TRUE anim arms -> FALSE:
    's5-slime':       dict(animId=0x7902),
    's6-e218':        dict(animId=0xE218),
    's7-e228':        dict(animId=0xE228),
    's8-e238':        dict(animId=0xE238),
    's9-e252':        dict(animId=0xE252),
    's10-eb08':       dict(animId=0xEB08),
    's11-eb18':       dict(animId=0xEB18),
    's12-eb28':       dict(animId=0xEB28),
    # anim boundary misses -> living.
    's13-anim-miss1': dict(animId=0x7903),
    's14-anim-miss2': dict(animId=0xEB38),
}.items()}
