"""0x50B620 CMessageSpriteEquipment::~CMessageSpriteEquipment().

Exe body: vptr = AutoDestructor, 51-dword zero loop over this+0xC
(m_equipment), CGameSpriteEquipment member dtor (0x712420), vptr back
to base CMessage -- the empty base dtor is inlined away (no call).

Ours (src/CMessage.cpp dtor: memset(&m_equipment, 0, sizeof)) matches:
memset thunk (IAT memset, 0xD4 bytes at this+0xC) + member dtor via ILT
0x41760c, then tail-jmp to the OUT-OF-LINE base dtor ??1CMessage@@UAE@XZ
(0x66f690).  That base-dtor call is an ours-only teardown artifact (exe
omits it) -- stubbed inline_ok ours-side (c403f10 precedent).  The
CGameSpriteEquipment member dtor is COMPARED no-op on both sides
(c597e20 pattern).  vptr_norm zaps the per-side vtable stores.  The
equipment block is preseeded with a 0xAA witness so EQUAL(state) proves
the zeroing ran rather than untouched memory.

this is 0xE4.  Returns 'void' (dtor).
"""

import struct
from pathlib import Path

THIS_SIZE = 0xE4
EQUIP_OFF = 0xC
EQUIP_SIZE = 0xD4

CASE = {
    'name': 'CMessageSpriteEquipment::~CMessageSpriteEquipment',
    'short': 'CMessageSpriteEquipment dtor zeroes the equipment block',
    'exe': 0x50B620,
    'ours': 'CMessageSpriteEquipment::~CMessageSpriteEquipment',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteEquipment',
    'this_size': THIS_SIZE,
    'members': ('m_equipment', 'm_nWeaponSet'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'memdtor_orig': 0x712420,
        'memdtor_ours': ('map', '??1CGameSpriteEquipment@@QAE@XZ'),
        'basedtor_ours': ('map', '??1CMessage@@UAE@XZ'),
        'msetiat_ours': ('import', 'memset'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    # 0xAA witness over the whole equipment block (set3: tail only)
    seed = b'\xaa' * EQUIP_SIZE if inp['seed'] == 'full' else (
        b'\x00' * (EQUIP_SIZE - 8) + b'\xaa' * 8)
    m.uc.mem_write(this + EQUIP_OFF, seed)

    # member dtor: unconditional on both sides -- COMPARED no-op
    m.add_stub({'name': 'CGameSpriteEquipment::~CGameSpriteEquipment',
                'kind': 'code',
                'addr': addrs['memdtor_' + ('ours' if side == 'ours' else 'orig')],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    if side == 'ours':
        # ours' memset thunk + tail-jmp to the out-of-line base dtor;
        # exe inlines both away -- single-side inline_ok (c403f10)
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['msetiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'fill', 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CMessage::~CMessage', 'kind': 'code',
                    'addr': addrs['basedtor_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    # full witness: every equipment byte seeded, dtor zeroes all 0xD4
    'set1-full': dict(seed='full'),
    # already-zero block: dtor is a no-op, state unchanged
    'set2-zero': dict(seed='none'),
    # tail witness: only the last 8 bytes (m_pSprite area) seeded
    'set3-tail': dict(seed='tail'),
}
