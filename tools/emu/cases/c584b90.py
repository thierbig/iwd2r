"""0x584B90 IcewindMisc::IsFungus(CGameSprite*) -> BOOLEAN [static].

Race switch (end 0x584BAE; cdecl, arg1 = [esp+4]):
  1. vcall `call [eax+0x10]` (0x584B96) GetAIType -> CAIObjectType&;
     `mov cl, byte [eax+6]` (0x584B9B) m_nRace.
  2. `sub eax,0x9f; je` (0x584BA0) / `sub eax,3; je` (0x584BA7) --
     TRUE (0x584BAF) for races {MYCONID 0x9F, SHRIEKER 0xA2}, FALSE
     (xor al,al 0x584BAC) otherwise.

No NULL assert: the exe dereferences pSprite directly (0x584B94) and
ours has no UTIL_ASSERT either -- a NULL sprite faults both sides by
design, so every set passes a live sprite.

Fixture: fake CGameSprite blob with synthetic vtable -- slot +0x10 =
GetAIType hook returning a fixed aitype block (m_nRace byte seeded
per set; exe offset 6, ours layout-resolved), every other slot a
named noreturn tripwire (only the vcall and the returned block are
touched).  Same fixture shape as IsAberration (c584aa0).  Return
contract: BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsFungus',
    'short': 'IsFungus',
    'exe': 0x584B90,
    'ours': ('map', '?IsFungus@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake CGameSprite blob (vtable ptr only)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nRace inside the GetAIType result block (0x584B9B).
_EXE_AI_RACE = 6


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x100)      # fake CGameSprite (arg1 + state anchor)
    vt = blk_alloc(0x40)        # its synthetic vtable
    ai = blk_alloc(0x40)        # GetAIType result block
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
    # each TRUE arm:
    's1-myconid':    dict(race=159),   # 0x9F
    's2-shrieker':   dict(race=162),   # 0xA2 (0x9F + 3)
    # just below the first compare -> FALSE.
    's3-below':      dict(race=158),   # 0x9E
    # in-range hole between the two arms -> FALSE.
    's4-hole':       dict(race=160),   # 0xA0
    's5-hole2':      dict(race=161),   # 0xA1
    # just above the second arm -> FALSE.
    's6-above':      dict(race=163),   # 0xA3
    # zero race -> FALSE.
    's7-zero':       dict(race=0),
    # a TRUE race of the sibling IsAberration table -> FALSE here.
    's8-aberration': dict(race=193),   # 0xC1 OTYUGH
}.items()}
