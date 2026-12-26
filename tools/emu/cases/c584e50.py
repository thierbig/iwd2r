"""0x584E50 IcewindMisc::IsNeutral(CGameSprite*) -> BOOLEAN [static].

Alignment switch (end 0x584E7F; cdecl, arg1 = [esp+4]):
  1. vcall `call [eax+0x10]` (0x584E56) GetAIType -> CAIObjectType&;
     `mov cl, byte [eax+0x15]` (0x584E5B) m_nAlignment.
  2. `add eax,-0x12; cmp eax,0x20; ja` (0x584E60-0x584E66) -- range
     check [0x12,0x32] with a byte-index jump table: FALSE index
     bytes at 0x584E88 pick target 0x584E7A (xor al,al; ret), TRUE
     index bytes pick 0x584E77 (mov al,1; ret).  Decoded table (TRUE
     set): {0x12 LAWFUL_NEUTRAL, 0x21 NEUTRAL_GOOD, 0x22 NEUTRAL,
     0x23 NEUTRAL_EVIL, 0x32 CHAOTIC_NEUTRAL} -- matches ours'
     five-case switch exactly.

No NULL assert: the exe dereferences pSprite directly (0x584E54) and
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
    'name': 'IcewindMisc::IsNeutral',
    'short': 'IsNeutral',
    'exe': 0x584E50,
    'ours': ('map', '?IsNeutral@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x100,         # fake CGameSprite blob (vtable ptr only)
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literal: m_nAlignment inside the GetAIType result block (0x584E5B).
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
    # each of the five TRUE table arms:
    's1-lawful-neutral':  dict(align=0x12),
    's2-neutral-good':    dict(align=0x21),
    's3-neutral':         dict(align=0x22),
    's4-neutral-evil':    dict(align=0x23),
    's5-chaotic-neutral': dict(align=0x32),
    # boundary rows just outside the [0x12,0x32] range -> FALSE.
    's6-below-range':     dict(align=0x11),
    's7-above-range':     dict(align=0x33),
    # in-range holes -> FALSE via the table's FALSE index bytes.
    's8-hole-lawful-evil': dict(align=0x13),
    's9-hole-chaotic-good': dict(align=0x31),
    # zero alignment -> FALSE.
    's10-zero':           dict(align=0x0),
}.items()}
