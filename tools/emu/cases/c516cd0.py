"""0x516CD0 CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate
(this, sprite, caller, target) -- the sender-side spell-level immunity
update ctor (evidence docs/evidence/516CD0.md; ported src/CMessage.cpp
`CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate`).

exe shape, from the listing in the evidence: SEH prologue; the inlined
CMessage(caller, target) base stores ([esi+8] = arg2 at 0x516cf5, then
[esi+4] = arg3 at 0x516cf8 -- source before target, the same order our
CMessage::CMessage 0x10233-line body compiles to: +8/+4 both sides,
src/CMessage.h pins m_targetId +4 / m_sourceId +8); the derived vtable
0x84d580 folds over the base stamp at 0x516d09; if arg1 (the sprite,
[esp+0x18]) is non-NULL the ten-BOOL block at pSprite+0xAFC is copied
into this+0xC through CImmunitiesSpellLevel::operator= 0x4e7030;
`ret 0xC`.  pSprite+0xAFC = m_derivedStats(+0x920)+0x1DC =
CDerivedStats::m_cImmunitiesSpellLevel (frozen exe literals).  Ours'
offsets resolve LIVE from the build PDB: m_derivedStats and
m_cImmunitiesSpellLevel (the landing literals 0x954 + 0x1B8 = 0xB0C
both drifted +0x24 with the layout move -- c509730 rot; the block now
sits at +0xB54), so the fixture block is seeded where ours' real
operator= reads it (each side's sprite pointer is its own fixture
image: exe at the heap base, ours +0xd14 like c405e00).

Everything runs REAL on both sides -- no stubs at all: the operator=
is the plain ten-dword loop (exe 0x4e7030 vs ours
CImmunitiesSpellLevel::operator=, src/CImmunities.cpp, m_levels[10]
flat 0x28 both sides), the base ctor is inlined on both sides, and the
message is flat POD past the vtable.  The scope-scratch and SEH-chain
stores are stack/TIB writes (dropped from the diff by default).

Sets: NULL-sprite guard (zero calls to operator=, ids still stored),
typical copy, all-ones, all-zeros (proves the copy really runs), and
id extremes (-1 / 0x7fffffff).  Expected verdict EQUAL(state,layout):
returns 'ptr' (eax = this), vtable stamps normalize (vptr_norm).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate',
    'short': 'CMessageSpellLevelImmumityUpdate::ctor',
    'exe': 0x516CD0,
    'ours': 'CMessageSpellLevelImmumityUpdate::CMessageSpellLevelImmumityUpdate',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x34,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    caller = blk_alloc(4)
    target = blk_alloc(4)
    zero4 = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    sprite = m.preseed_heap(0x2000, b'\x00' * 0x1FFF, 0)
    pobj = sprite if side == 'orig' else sprite + 0xD14

    # Source block = CDerivedStats::m_cImmunitiesSpellLevel, per side's
    # own layout: exe walks pSprite+0x920 (m_derivedStats) +0x1DC = +0xAFC
    # (frozen listing literals); ours resolves LIVE from the build PDB --
    # the landing literals 0x954 + 0x1B8 = 0xB0C drifted +0x24 with the
    # layout move (c509730 rot pattern).
    if side == 'orig':
        blk = pobj + 0xAFC
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        blk = pobj + (layout.our_offsets(pdb, 'CGameSprite')
                      ['m_derivedStats'][0]
                      + layout.our_offsets(pdb, 'CDerivedStats')
                      ['m_cImmunitiesSpellLevel'][0])
    m.uc.mem_write(blk, struct.pack('<10I', *inp['levels']))

    m.uc.mem_write(caller, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.uc.mem_write(target, struct.pack('<I', inp['target'] & 0xFFFFFFFF))

    if inp['null_sprite']:
        m.arg_blocks = [('pSprite', zero4, 4, 'val'),
                        ('caller', caller, 4, 'val'),
                        ('target', target, 4, 'val')]
    else:
        m.arg_blocks = [('pSprite', pobj, 4, 'ref'),
                        ('caller', caller, 4, 'val'),
                        ('target', target, 4, 'val')]
    return m


W = dict(levels=[1, 0, 1, 1, 0, 0, 1, 0, 0, 1], caller=7, target=0x1234,
         null_sprite=False)

SETS = {
    # Non-NULL sprite: the operator= copy runs, ids land at +4/+8.
    'copy-typical': dict(W),
    # NULL sprite: the guard skips the copy; the message is just
    # vtable + ids (+ the member region already zero from blk_alloc).
    'null-sprite': dict(W, null_sprite=True),
    # All ten levels set: the copy has no zero shortcuts.
    'copy-all-ones': dict(W, levels=[1] * 10),
    # All ten zero: proves the copy really executes (identical to the
    # untouched member region, so only the write stream shows it).
    'copy-all-zero': dict(W, levels=[0] * 10),
    # Id extremes: caller -1, target 0x7fffffff (the broadcast/no-id
    # corners the senders actually use).
    'ids-extremes': dict(W, caller=-1, target=0x7FFFFFFF),
}
