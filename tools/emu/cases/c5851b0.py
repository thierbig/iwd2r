"""0x5851B0 IcewindMisc::IsChaotic(CGameSprite*) -> BOOLEAN [static].

Alignment range check (end 0x5851C6; cdecl, arg1 = [esp+4]):
  1. vcall `call [eax+0x10]` (0x5851B6) GetAIType -> CAIObjectType&;
     `mov al, byte [eax+0x15]` (0x5851B9) m_nAlignment.
  2. `cmp al,0x31; jb` (0x5851BC) / `cmp al,0x33; ja` (0x5851C0) --
     unsigned range [0x31,0x33]: TRUE (mov al,1 0x5851C4) for
     {0x31 CHAOTIC_GOOD, 0x32 CHAOTIC_NEUTRAL, 0x33 CHAOTIC_EVIL},
     FALSE (jb/ja tail 0x5851C7 = xor al,al; ret) otherwise.

No NULL assert: the exe dereferences pSprite directly (0x5851B4) and
ours has no UTIL_ASSERT either -- a NULL sprite faults both sides by
design, so every set passes a live sprite.

Fixture: fake CGameSprite blob with synthetic vtable -- slot +0x10 =
GetAIType hook returning a fixed aitype block (m_nAlignment byte
seeded per set; exe offset 0x15, ours layout-resolved), every other
slot a named noreturn tripwire.  Same fixture shape as IsAberration
(c584aa0) reading m_nAlignment instead of m_nRace.  Return contract:
BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsChaotic',
    'short': 'IsChaotic',
    'exe': 0x5851B0,
    'ours': ('map', '?IsChaotic@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake CGameSprite blob (vtable ptr only)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nAlignment inside the GetAIType result block (0x5851B9).
_EXE_AI_ALIGN = 0x15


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
        ai_align = layout.our_offsets(pdb, 'CAIObjectType')['m_nAlignment'][0]
    else:
        ai_align = _EXE_AI_ALIGN

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the aitype block's alignment byte; rest of the block stays zero.
    m.uc.mem_write(ai + ai_align, bytes([inp['align']]))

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


_BASE = dict(align=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # each TRUE arm of the [0x31,0x33] range:
    's1-chaotic-good':    dict(align=0x31),
    's2-chaotic-neutral': dict(align=0x32),
    's3-chaotic-evil':    dict(align=0x33),
    # boundary rows just outside the range -> FALSE.
    's4-below-range':     dict(align=0x30),
    's5-above-range':     dict(align=0x34),
    # neutral/lawful rows the range must reject -> FALSE.
    's6-neutral':         dict(align=0x22),
    's7-lawful-good':     dict(align=0x11),
    # zero alignment -> FALSE.
    's8-zero':            dict(align=0x0),
}.items()}
