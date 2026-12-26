"""0x453410 CMessageAddEffect::~CMessageAddEffect(this) -- deleting dtor.

Evidence docs/evidence/453410.md: SEH frame, `mov [esi],0x8487cc`
(base vptr first), `mov ecx,[esi+0xC]; test ecx,ecx; je` -- if
m_effect is non-null: `mov eax,[ecx]; push 1; call dword ptr [eax]`
(virtual deleting dtor, flag 1), then `[esi+0xC] = 0`; ours
(CMessage.cpp:11224) has the same null-check / delete / NULL shape.
The virtual call targets m_effect's vtable slot 0, so each set
plants a fake effect object whose vptr points at a real per-side
vftable (exe CMessageAddEffect 0x8487CC stand-in / ours CGameEffect
via map) and the deleting dtor is stubbed AT THE SLOT-0 ADDRESS READ
FROM THAT VFTABLE (no hand-pinned ours address; calls lane then
compares 1/1).  null-effect set leaves m_effect = 0: no call, no
writes beyond the zapped vptr store.
"""

import struct

CASE = {
    'name': 'CMessageAddEffect::~CMessageAddEffect',
    'short': 'CMessageAddEffect dtor',
    'exe': 0x453410,
    'ours': '??1CMessageAddEffect@@UAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CMessageAddEffect',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'vft_orig': 0x8487CC,
        'vft_ours': ('map', '??_7CGameEffect@@6B@'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    vft = addrs['vft_' + side]
    slot0 = struct.unpack('<I', m.uc.mem_read(vft, 4))[0]
    m.add_stub({'name': 'CGameEffect::deleting dtor', 'kind': 'code',
                'addr': slot0, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0xFF]})
    if inp.get('plant'):
        eff = blk_alloc(4)
        m.uc.mem_write(eff, struct.pack('<I', vft))
        m.set_this(0, b'\xAA' * 0xC + struct.pack('<I', eff))
    else:
        m.set_this(0, b'\xAA' * 0xC + b'\x00' * 4)
    return m


SETS = {
    'null-effect': dict(),
    'planted-effect': dict(plant=1),
}
