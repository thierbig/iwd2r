"""emu case 0x7B6140 CTlkFileOverrideHeader::FindKey(strId).

exe (listing-verified, /tmp/t152bin/disx.py 0x7B6140): `mov edi,[ecx+0x16]`
(m_nEntryCount), `div edi` -> start slot edx = strId % count (0x7B614B-53);
linear probe at 0x7B6155: loop head `test ebx,ebx` (ebx = full-wrap flag)
-> fail NULL; entry = [m_ppEntries + i*4] (m_ppEntries = [ecx+0x12],
0x7B6159-5C); NULL entry -> fail (empty slot terminates); `cmp [esi],ebp`
(entry->strId == strId) -> found 0x7B6179; else i++ with wrap
(cmp eax,edi / xor eax,eax 0x7B6167-6C), `cmp eax,edx` back at start ->
ebx=1 -> loop head -> NULL (0x7B6172-77).  Found: re-load ppEntries,
entry, `mov ecx,[eax+4]` (dwFlags), `test ch,0x80` -- the deleted flag
0x8000 -- deleted -> NULL else return entry (0x7B617F-89); `ret 4`.

ours (src/CTlkFileOverride.cpp:356): identical shape -- bDone flag for
the wrap, nIndex >= m_nEntryCount -> 0 wrap, deleted-flag check
`(dwFlags & 0x8000) == 0` returning entry or NULL, empty slot break.
The probe indexes/loads run REAL on both sides over a planted
m_ppEntries array.

Fixture notes:
1. Real m_ppEntries blk (4 slots) + real CTlkFileOverrideHeaderEntry
   blks (strId +0, dwFlags +4, layout-asserted on ours via
   layout.nested_offset; exe offsets 0x12/0x16 and 0/4 frozen from the
   listing).  Slots are populated per set (NULL where empty) so each
   probe path is driven end to end: direct hit, probe-next, empty-slot
   miss, wrap-around hit (exercises the i==count -> 0 wrap), full-miss
   (exercises the ebx=1 full-wrap termination), and deleted-flag hit.
2. m_nEntryCount = 4 on both sides; strId chosen per set so the start
   slot (strId % 4) lands where the scenario wants it.  No count=0 set
   -- both sides fault on the div (exe `div edi`, ours idiv); UB is
   not copied.
3. vptr-free this: FindKey only reads m_ppEntries/m_nEntryCount, no
   vptr is stored or loaded, so no vptr_norm lane is needed.
"""

import struct

CASE = {
    'name': 'CTlkFileOverrideHeader::FindKey',
    'short': 'TlkFileOverrideHeader::findkey',
    'exe': 0x7B6140,
    'ours': ('map', '?FindKey@CTlkFileOverrideHeader@@QAEPAVCTlkFileOverrideHeaderEntry@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideHeader',
    'this_size': 0x2E,
    'members': ('m_ppEntries', 'm_nEntryCount'),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {},
}

ENTRY_SIZE = 0x1C
COUNT = 4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    pdb = ctx['pdb']
    if side == 'orig':
        off_pp, off_count = 0x12, 0x16
        e_strid, e_flags = 0x0, 0x4
    else:
        off_pp = layout.nested_offset(pdb, 'CTlkFileOverrideHeader', ('m_ppEntries',))
        off_count = layout.nested_offset(pdb, 'CTlkFileOverrideHeader', ('m_nEntryCount',))
        assert (off_pp, off_count) == (0x12, 0x16), (off_pp, off_count)
        e_strid = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('strId',))
        e_flags = layout.nested_offset(pdb, 'CTlkFileOverrideHeaderEntry', ('dwFlags',))
        assert (e_strid, e_flags) == (0x0, 0x4), (e_strid, e_flags)

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argb = blk_alloc(4)
    pparr = blk_alloc(4 * COUNT)
    ents = [blk_alloc(ENTRY_SIZE) for _ in range(COUNT)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('strId', argb, 4, 'val'),))
    m.uc.mem_write(argb, struct.pack('<I', inp['strId'] & 0xFFFFFFFF))
    m.uc.mem_write(this + off_count, struct.pack('<I', COUNT))
    m.uc.mem_write(this + off_pp, struct.pack('<I', pparr))
    # slots: list of (entry index or None); entry strId/flags from the set.
    for slot, ent in enumerate(inp['slots']):
        ptr = ents[ent] if ent is not None else 0
        m.uc.mem_write(pparr + 4 * slot, struct.pack('<I', ptr))
    for ent, (strid, flags) in enumerate(inp['ents']):
        m.uc.mem_write(ents[ent] + e_strid, struct.pack('<I', strid & 0xFFFFFFFF))
        m.uc.mem_write(ents[ent] + e_flags, struct.pack('<I', flags & 0xFFFFFFFF))
    return m


SETS = {
    # start slot = strId % 4; slot[2] holds the target for start=2 sets.
    'hit-direct': dict(strId=6, slots=[None, None, 2, None],
                       ents=[(0, 0), (0, 0), (6, 0), (0, 0)]),
    'probe-next': dict(strId=6, slots=[None, None, 2, 3],
                       ents=[(0, 0), (0, 0), (99, 0), (6, 0)]),
    'empty-slot': dict(strId=6, slots=[None, None, 2, None],
                       ents=[(0, 0), (0, 0), (99, 0), (0, 0)]),
    'wrap-around': dict(strId=6, slots=[0, 1, 2, 3],
                        ents=[(6, 0), (98, 0), (97, 0), (96, 0)]),
    'full-miss': dict(strId=6, slots=[0, 1, 2, 3],
                      ents=[(96, 0), (97, 0), (98, 0), (99, 0)]),
    'deleted': dict(strId=6, slots=[None, None, 2, None],
                    ents=[(0, 0), (0, 0), (6, 0x8000), (0, 0)]),
}
