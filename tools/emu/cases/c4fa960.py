"""0x4fa960 CMessageColorUpdate::CMessageColorUpdate(sprite, caller, target)
-- ctor.

Evidence docs/evidence/4FA960.md: thiscall ret 0xC (3 stack args); vptr
0x847b40 -> 0x84d484 (0x4fa9d0), base CMessage(caller, target) writes
+4 (target) / +8 (caller), CPtrList_Construct 0x7fb239 on both embedded
lists (CColorRanges +0xC vtable 0x8484a8, CColorEffects +0x28 vtable
0x848538), then a NULL-sprite guard (test ebp,ebp at 0x4fa9d6; je
0x4fa9f4) skips the two list copies CColorRanges::operator= 0x442f10
(from sprite+0xE94) and CColorEffects::operator= 0x443130 (from
sprite+0xEB0); returns this.

Fixture plants EMPTY source lists (head/tail/count/free/blocks all
zero) at the exe's frozen sprite offsets and at ours' live
CGameSprite::m_derivedStats + CDerivedStats offsets (per-image seam,
c4fa370 precedent).  A NON-empty source would need MFC-CPlex-vs-new
allocation parity (BLOCKED-LAYOUT family) -- the copy mechanics belong
to CColorRanges/CColorEffects::operator=, separate units; here the
ctor's structural job (base fields, embedded list construction, guard
arm) is what is under test.  this_size = 0x28 + 0x1C = 0x44.
"""

CASE = {
    'name': 'CMessageColorUpdate::CMessageColorUpdate',
    'short': 'ColorUpdate ctor: base(caller,target) + embedded lists '
             '+ NULL-sprite guard',
    'exe': 0x4fa960,
    'ours': 'CMessageColorUpdate::CMessageColorUpdate',
    'convention': 'thiscall',
    'this_class': 'CMessageColorUpdate',
    'this_size': 0x44,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    import struct
    this = blk_alloc(CASE['this_size'])
    # Garbage preseed: the ctor must overwrite every observable byte
    # it is responsible for (stale bytes are caught by the final state
    # compare, incl. list free/blocks slots).
    sb = blk_alloc(4)
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSprite', sb, 4, 'val'), ('caller', cb, 4, 'val'),
                 ('target', tb, 4, 'val')])
    m.uc.mem_write(this, b'\xaa' * CASE['this_size'])
    if inp['sprite_null']:
        m.uc.mem_write(sb, struct.pack('<I', 0))
        return m

    spr = blk_alloc(0x1000)     # covers +0xE94 / +0xEB0 + 0x1C
    m.uc.mem_write(sb, struct.pack('<I', spr))

    # Per-image layout seam: source lists inside the sprite's derived
    # stats (exe frozen literals; ours live from the PDB, c4fa370
    # precedent).
    EXE_RANGES = 0xE94          # sprite+0xE94: CColorRanges source
    EXE_EFFECTS = 0xEB0         # sprite+0xEB0: CColorEffects source
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ds_base = (layout.our_offsets(pdb, 'CGameSprite')
                   ['m_derivedStats'][0])
        ds = layout.our_offsets(pdb, 'CDerivedStats')
        ranges_off = ds_base + ds['m_appliedColorRanges'][0]
        effects_off = ds_base + ds['m_appliedColorEffects'][0]
    else:
        ranges_off, effects_off = EXE_RANGES, EXE_EFFECTS

    # Empty CTypedPtrList: head/tail/count/m_pNodeFree/m_pBlocks = 0
    # (c442e50 layout: +4 head, +8 tail, +0xC count, +0x10 free,
    # +0x14 blocks; CNode unused at count 0).
    empty = struct.pack('<IIIII', 0, 0, 0, 0, 0)
    m.uc.mem_write(spr + ranges_off, empty)
    m.uc.mem_write(spr + effects_off, empty)
    return m


SETS = {
    'set1-plain': dict(caller=0x11223344, target=0x55667788,
                       sprite_null=False),
    'set2-null-sprite': dict(caller=0x11111111, target=0x22222222,
                             sprite_null=True),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000,
                         sprite_null=False),
}
