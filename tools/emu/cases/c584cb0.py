"""0x584CB0 IcewindMisc::IsOutsider(CGameSprite*) -> BOOLEAN [static].

Outsider test chain (end 0x584D5D; `push esi` then arg1 = [esp+8]):
  1. vcall `call [eax+0x10]` (0x584CB9) GetAIType on ARG pSprite
     (ecx = esi) -> CAIObjectType&; `cmp byte [eax+6], 0x98`
     (0x584CBC) R_ELEMENTAL -> TRUE.
  2. `mov al,[esi+0x26]` m_typeAI.m_nRace cmp 1 (0x584CC6/9) HUMAN ->
     `mov cl,[esi+0x27]` m_nSubRace cmp 2 then 1 (0x584CD0/0x584CDF)
     (tiefling/aasimar) -> TRUE.
  3. `push 6; mov ecx,esi; call 0x762760` (0x584CE3..) GetClassLevel
     (thiscall, DIRECT not vcall) `cmp eax,0x14 jge` (0x584CEB) monk-20
     -> TRUE.
  4. `mov ecx,[esi+0x50F0]` (0x584D??) m_animation.m_animation ptr,
     `mov ax, word [ecx+4]` m_animationID, switch over 10 ANIM ids
     {0xEBD8,0x7F32,0x7F05,0x7F06,0x7F2E,0xE7C9,0xED19,0xEBE8,0xED09,
     0xED28} -> TRUE, default FALSE (`mov al,1` 0x584D59).

Fixture: fake CGameSprite blob (0x5100) with synthetic vtable -- slot
+0x10 = GetAIType hook returning a fixed aitype block (byte +6 seeded
per set), every other slot a named noreturn tripwire; m_typeAI race/
subrace bytes and the anim ptr/id seeded per side (exe literals
0x26/0x27/0x50F0/+4 vs layout.our_offsets CGameObject+CAIObjectType/
CGameSprite+CGameAnimation/CGameAnimationType); GetClassLevel stubbed
both sides ('code' at the real body / map symbol) with the level from
the set.  ours is static (SA) and never reads ecx; the exe reads arg
at entry_esp+4, so the case calls cdecl with pSprite as the one stack
arg both sides.  Return contract: BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsOutsider',
    'short': 'IsOutsider',
    'exe': 0x584CB0,
    'ours': ('map', '?IsOutsider@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake CGameSprite blob: spans 0x50F0 anim ptr
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {
        'gc_orig': 0x762760,    # CGameSprite::GetClassLevel (thiscall ret 4)
        'gc_ours': ('map', '?GetClassLevel@CGameSprite@@QAEHH@Z'),
    },
}

# exe literals: m_typeAI.m_nRace 0x26 / m_nSubRace 0x27 (0x584CC6/0x584CCD),
# m_animation.m_animation ptr 0x50F0 (0x584D31), m_animationID +4 (0x584D37).
_EXE_OFFS = {'race': 0x26, 'sub': 0x27, 'animPtr': 0x50F0, 'animId': 4}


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
        ai_off = layout.our_offsets(pdb, 'CGameObject')['m_typeAI'][0]
        race = ai_off + ai_type['m_nRace'][0]
        sub = ai_off + ai_type['m_nSubRace'][0]
        ai_race = ai_type['m_nRace'][0]     # block the GetAIType stub returns
        anim_ptr = (layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
                    + layout.our_offsets(pdb, 'CGameAnimation')
                    ['m_animation'][0])
        anim_id = (layout.our_offsets(pdb, 'CGameAnimationType')
                   ['m_animationID'][0])
    else:
        race, sub = _EXE_OFFS['race'], _EXE_OFFS['sub']
        ai_race = 6                         # `cmp byte [eax+6], 0x98`
        anim_ptr, anim_id = _EXE_OFFS['animPtr'], _EXE_OFFS['animId']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the per-set fields at this side's offsets.
    m.uc.mem_write(spr + race, bytes([inp['race']]))
    m.uc.mem_write(spr + sub, bytes([inp['sub']]))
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
    m.add_stub({'name': 'CGameSprite::GetClassLevel', 'kind': 'code',
                'addr': addrs['gc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['clsLvl']}})
    return m


_BASE = dict(race=0, sub=0, clsLvl=19, animId=0x1234)

SETS = {k: dict(_BASE, **v) for k, v in {
    # R_ELEMENTAL (0x98) through the GetAIType path -> TRUE.
    's1-elemental':  dict(race=152),
    # HUMAN + aasimar (sub 1) -> TRUE.
    's2-aasimar':    dict(race=1, sub=1),
    # HUMAN + tiefling (sub 2) -> TRUE (exe checks sub 2 first).
    's3-tiefling':   dict(race=1, sub=2),
    # HUMAN other subrace, level 19 below monk gate, anim miss -> FALSE.
    's4-human-other': dict(race=1, sub=3),
    # level 20 hits the monk >= 0x14 gate -> TRUE (boundary vs s4's 19).
    's5-monk20':     dict(clsLvl=20),
    # SALAMANDER 0xEBD8 in the anim switch -> TRUE.
    's6-anim':       dict(animId=0xEBD8),
    # 0x7F07 just past DJINNI 0x7F05, not in the set -> FALSE.
    's7-anim-miss':  dict(animId=0x7F07),
    # LEMURE 0xED28 in the switch, human path fell through -> TRUE.
    's8-anim-human': dict(race=1, sub=0, animId=0xED28),
}.items()}
