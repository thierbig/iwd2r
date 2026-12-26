"""0x584AA0 IcewindMisc::IsAberration(CGameSprite*) -> BOOLEAN [static].

Aberration race switch (end 0x584AED; `push esi` then arg1 = [esp+8]):
  1. `test esi,esi; jne` (0x584AA7) NULL guard -> UtilAssert 0x780C00
     ("pSprite != NULL", __LINE__ 0x111).  Not driven: the assert path
     aborts both sides by design, so every set passes a live sprite.
  2. vcall `call [eax+0x10]` (0x584AC5) GetAIType -> CAIObjectType&;
     `mov cl, byte [eax+6]` (0x584ACA) m_nRace.
  3. `add eax,-0x6b; cmp eax,0x56; ja` (0x584AD0..D6) -- race table
     spans [0x6B,0xC1]; byte-index table 0x584AF8 + dword jmp table
     0x584AF0 pick TRUE (0x584AE7) for the nine aberration races
     {ETTERCAP 0x6B, CARRION_CRAWLER 0x97, UMBERHULK 0xA6, BEHOLDER
     0xB1, HOOK_HORROR 0xB5, DRIDER 0xB6, R_184 0xB8, WILLOWISP 0xC0,
     OTYUGH 0xC1}, FALSE (0x584AEA) otherwise.

Fixture: fake CGameSprite blob with synthetic vtable -- slot +0x10 =
GetAIType hook returning a fixed aitype block (m_nRace byte +6 seeded
per set), every other slot a named noreturn tripwire (exe literals
0x26-free: only the vcall and the returned block are touched).  Ours
reads m_nRace at layout.our_offsets(CAIObjectType) inside the same
block.  Same fixture shape as IsOutsider (c584cb0) minus the direct
m_typeAI / anim / GetClassLevel lanes.  Return contract: BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsAberration',
    'short': 'IsAberration',
    'exe': 0x584AA0,
    'ours': ('map', '?IsAberration@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake CGameSprite blob (vtable ptr only)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nRace inside the GetAIType result block (0x584ACA).
_EXE_AI_RACE = 6


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x100)      # fake CGameSprite (arg1 + state anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    ai = blk_alloc(0x10)        # GetAIType result block
    cells = blk_alloc(4)        # the 1 scalar arg cell
    AIV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ai_race = layout.our_offsets(pdb, 'CAIObjectType')['m_nRace'][0]
    else:
        ai_race = _EXE_AI_RACE

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the aitype block's race byte; rest of the block stays zero.
    m.uc.mem_write(ai + ai_race, bytes([inp['race']]))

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


_BASE = dict(race=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # each of the nine TRUE table arms (exe table [0x6B,0xC1]):
    's1-ettercap':   dict(race=107),
    's2-carrion':    dict(race=151),
    's3-umberhulk':  dict(race=166),
    's4-beholder':   dict(race=177),
    's5-hook':       dict(race=181),
    's6-drider':     dict(race=182),
    's7-r184':       dict(race=184),
    's8-willowisp':  dict(race=192),
    's9-otyugh':     dict(race=193),
    # below the table floor (0x6B) -> FALSE.
    's10-below':     dict(race=106),
    # above the table ceiling (0xC1) -> FALSE.
    's11-above':     dict(race=194),
    # in-range hole (0x6C) -> FALSE via the default table entry.
    's12-hole':      dict(race=108),
    # zero race -> FALSE.
    's13-zero':      dict(race=0),
}.items()}
