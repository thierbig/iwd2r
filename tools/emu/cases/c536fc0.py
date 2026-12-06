"""0x536FC0 CProjectile::IsTargetImmune(pSprite) [thiscall, one stack arg].

Strike's immunity gate (caller 0x57C1D0 at 0x57c22e): ask the target's
projectile-immunity list at sprite+0xAA8 (0x4E7120
CImmunitiesProjectile::OnList) with the WORD projectile type at
this+0x6E zero-extended; any non-zero answer returns TRUE.  Otherwise
the low BYTE of the DWORD spell level at this+0x186 decides: BYTE >= 9
(exe `cmp al,9; jae` at 0x536fe6) returns FALSE without touching the
table; BYTE <= 8 indexes the ten-dword spell-level table at
sprite+0xAFC with the BYTE and returns slot != 0.

OnList is stubbed with a per-set return value, so the recorded call
carries the real comparison: the zero-extended type argument, plus the
callee-this -- an interior pointer into the sprite whose offset IS the
per-side layout (exe sprite+0xAA8 = CDerivedStats base 0x920 + 0x188,
frozen listing literals; ours = m_derivedStats + 0x188, resolved LIVE
from the build PDB -- the landing literals 0x954 + 0x188 drifted with
the layout move), so it normalizes to different raw blk+offset strings
and arg_masks[0] masks it, the same callee-this layout-drift artifact
as the c4e5000 GetFrameSize stub.  (The case fixtures each side at its
own layout and measures the function's semantics: which list, the
zero-extended type, the BYTE bound and the slot index.)
The spell-level table is filled with a per-index pattern so a wrong
index reads a non-zero neighbour slot and diverges; sets that need the
FALSE path zero exactly the target slot.

this-class layout is field_mapped (m_projectileType exe 0x6E / ours
0x78, m_nSpellLevel exe 0x186 / ours 0x19C).  The sprite fixture is a
bare 0xB40 block -- only the two immunity offsets are ever touched.

Returns 'u8' -- BOOLEAN in EAL (exe `mov al,1` / `xor al,al`, ret 0x4;
upper EAX carries field debris).
"""

CASE = {
    'name': 'CProjectile::IsTargetImmune',
    'short': 'Projectile::IsTargetImmune',
    'exe': 0x536FC0,
    'ours': 'CProjectile::IsTargetImmune',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x1A0,
    'members': ('m_projectileType', 'm_nSpellLevel'),
    'field_mapped': True,
    'extra': {'onlist_orig': 0x4E7120,
              'onlist_ours':
                  ('map', '?OnList@CImmunitiesProjectile@@QAEHI@Z')},
    'returns': 'u8',
}

_SPRITE_SIZE = 0xB40
# sprite + CDerivedStats + immunity member; exe literals are frozen listing
# truth (0x920 + 0x188 / 0x1DC), ours side resolves LIVE from the build PDB
# in build() (the landing literals 0x954 + 0x188 / 0x1B8 drifted with the
# layout move -- c536fc0 rot).
_IMM_OFF = {'orig': 0xAA8}
_LVL_OFF = {'orig': 0xAFC}


def _ours_immunity_offsets(pdb):
    import layout
    dso = layout.our_offsets(pdb, 'CDerivedStats')
    stats = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
    return (stats + dso['m_cImmunitiesProjectile'][0],
            stats + dso['m_cImmunitiesSpellLevel'][0])


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from pathlib import Path
    BLK_PTR[0] = BLK_LO
    imm_off, lvl_off = _IMM_OFF.get(side), _LVL_OFF.get(side)
    if side == 'ours':
        imm_off, lvl_off = _ours_immunity_offsets(
            Path(pe.path).with_suffix('.pdb'))
    this = blk_alloc(0x1A0)
    spr = blk_alloc(_SPRITE_SIZE)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1A0,
                [('pSprite', spr, _SPRITE_SIZE, 'ref')])
    m.set_this(off['m_projectileType'], struct.pack('<H', inp['ptype']))
    m.set_this(off['m_nSpellLevel'], struct.pack('<I', inp['lvl'] & 0xFFFFFFFF))
    # spell-level table: per-index pattern, the set's target slot zeroed,
    # optional single-slot poke for magnitude extremes
    poke = inp.get('poke')
    for i in range(10):
        val = 0 if i == inp.get('zero_slot', -1) else 0x11110000 + i
        if poke and i == poke[0]:
            val = poke[1]
        m.uc.mem_write(spr + lvl_off + 4 * i, struct.pack('<I', val))

    # arg_masks[0] masks the callee's `this`: both sides pass the
    # m_cImmunitiesProjectile subobject at their own sprite offset, and
    # an interior pointer normalizes to a raw blk+offset string
    m.add_stub({'name': 'CImmunitiesProjectile::OnList', 'kind': 'code',
                'addr': addrs['onlist_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'default': {'ret': inp['imm']}})
    return m


import struct


def _s(**kw):
    base = dict(ptype=13, lvl=5, imm=0, zero_slot=-1, poke=None)
    base.update(kw)
    return base


SETS = {
    # the OnList gate: any non-zero ret wins before the level is read
    'onlist-hit': _s(imm=1),
    'onlist-ret-2': _s(imm=2),          # test eax,eax -- not ==TRUE
    'onlist-hit-type0': _s(ptype=0, imm=1),
    'onlist-hit-type-ffff': _s(ptype=0xFFFF, imm=1),
    'onlist-miss-high-type': _s(ptype=0x2A),
    # the table path: slot pattern is non-zero -> TRUE
    'lvl5-slot-hit': _s(),
    'lvl0-slot-hit': _s(lvl=0),
    'lvl8-slot-hit': _s(lvl=8),
    # slot-magnitude extremes still count as non-zero
    'lvl3-slot-msb': _s(lvl=3, poke=(3, 0x80000000)),
    'lvl3-slot-neg1': _s(lvl=3, poke=(3, 0xFFFFFFFF)),
    # the FALSE path: the indexed slot is exactly zero
    'lvl5-slot-empty': _s(zero_slot=5),
    'lvl0-slot-empty': _s(lvl=0, zero_slot=0),
    'lvl8-slot-empty': _s(lvl=8, zero_slot=8),
    'all-slots-zero': _s(lvl=7),
    # the BYTE >= 9 bound: FALSE even with the slot non-zero
    'lvl9-boundary': _s(lvl=9),
    'lvl9-high-byte': _s(lvl=0x109),    # BYTE 9 through the mask
    'lvl255': _s(lvl=255),              # no slot 255 -- must stay OOB-guarded
    'lvl-neg1': _s(lvl=-1),             # BYTE 0xFF -> bound
    # BYTE 8 with high bits: still indexes slot 8
    'lvl0x108': _s(lvl=0x108),
    'lvl0x108-empty': _s(lvl=0x108, zero_slot=8),
    'lvl0x1ff': _s(lvl=0x1FF),          # BYTE 0xFF -> bound
}
