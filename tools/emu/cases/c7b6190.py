"""0x7B6190 CTlkFileOverrideHeader::Marshal vs ours.

exe decode (0x7B6190, thiscall, void, SEH-framed with two unwind blocks):
- 0x7B61B5-0x7B61C7 Seek(0, begin) via vcall [vptr+0x28] args (0,0).
- Loop 0x7B61CA-0x7B6219, index edi, written counter ebx (packed):
  bound [esi+0x16] = m_nEntryCount; per slot m_ppEntries[edi]:
  NULL -> skip (0x7B61D5-0x7B61D7 je 0x7B6218);
  tombstone -> skip: 0x7B61D9-0x7B61DF `mov ecx,[eax+4]; test ch,0x80;
  jne 0x7B6218` (entry->dwFlags bit 0x8000);
  live entry -> Seek(0x14 + 28*written, begin) (0x7B61E3-0x7B61F8:
  lea eax,[ebx*8]; sub eax,ebx; lea ecx,[eax*4+0x14], vcall [vptr+0x28]),
  Write(entry, 0x1c) (vcall [vptr+0x38] 0x7B6208, args pushed 0x1c,entry),
  written++ (0x7B6211, running offset kept in [ebp-0x14]).
- Tail: Seek(0, begin) 0x7B621B-0x7B6223; then via the EH resume chain
  (0x7B6236/0x7B623C): m_header.nEntryCount = written ([esi+0x26],ebx
  0x7B6246), m_header.nFileType = "TLK " (0x204b4c54 -> [esi+0x1a]
  0x7B6249), Write(&m_header, 0x14) (vcall [vptr+0x38] 0x7B6256),
  SetLength(writtenBytes + 0x14) (vcall [vptr+0x2C] 0x7B627E; arg =
  [ebp-0x14]+0x14, writtenBytes tracked as written*0x1c).
  SetLength slot note: vcall slot +0x2C sits between Seek +0x28 and
  Write +0x38.
- Tombstones are NOT written and do NOT leave gaps: written entries are
  packed from 0x14 (Seek offset uses the WRITTEN counter, not the loop
  index).
ours (0x7e5b90, from src/CTlkFileOverride.cpp Marshal): identical shape
-- Seek(0,begin) vcall [vptr+0x10] 0x7e5b9f-0x7e5ba1; loop 0x7e5bae-
0x7e5be6 with the same packed-offset accumulator (first iteration lea
ebx,[edi+0x14] 0x7e5bb3 == 0x14, then +0x1c per write 0x7e5bdb); the
tombstone skip was MISSING (only the NULL check 0x7e5bb9-0x7e5bbd je
0x7e5be2) and is now added per 0x7B61D9-0x7B61DF; tail 0x7e5beb-0x7e5c17
matches store-for-store ([esi+0x26]=written 0x7e5c00 BEFORE [eax]="TLK "
0x7e5c03, same order as the exe) with ours' own CFile vtable slots Seek
+0x10 / Write +0x0C / SetLength +0x1C.

Fixture: fake vtable per side planted at this+0, routing each side's
slots to ONE shared hook per method (exe +0x28/+0x2C/+0x38, ours
+0x10/+0x1C/+0x0C) so the call records compare by name+vector; all
three stubs are thiscall KEPT (nargs = stack args only, callee pops).
this = zeroed 0x2E block; m_ppEntries +0x12 -> 240-byte bump array,
m_nEntryCount +0x16 = count; entries are bump 0x1C blocks ([+0]=strId,
[+4]=dwFlags).  Returns void; write lane compares the nEntryCount and
"TLK " header stores plus every seeded field write the loop makes.
"""

import struct as _s

_CASE = {
    'name': 'CTlkFileOverrideHeader::Marshal',
    'short': 'TlkFileOverrideHeader::Marshal',
    'exe': 0x7B6190,
    'ours': ('map', '?Marshal@CTlkFileOverrideHeader@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideHeader',
    'this_size': 0x2E,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}

CASE = _CASE

COUNT = 4
# hook literals shared by both sides' fake vtables
H_SEEK = 0x200
H_SETLEN = 0x210
H_WRITE = 0x220


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    arr = blk_alloc(4 * COUNT)
    ents = []
    for spec in inp['entries']:
        e = blk_alloc(0x1C)
        ents.append(e)
    fvt = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                ())
    # each side routes ITS OWN slots to the shared hooks
    slots = {'orig': (0x28, 0x2C, 0x38), 'ours': (0x10, 0x1C, 0x0C)}[side]
    m.uc.mem_write(this, _s.pack('<I', fvt))
    m.uc.mem_write(fvt + slots[0], _s.pack('<I', STUB_PAGE + H_SEEK))
    m.uc.mem_write(fvt + slots[1], _s.pack('<I', STUB_PAGE + H_SETLEN))
    m.uc.mem_write(fvt + slots[2], _s.pack('<I', STUB_PAGE + H_WRITE))
    for hook, name, nargs, pop in ((H_SEEK, 'CFile::Seek', 2, 8),
                                   (H_SETLEN, 'CFile::SetLength', 1, 4),
                                   (H_WRITE, 'CFile::Write', 2, 8)):
        m.add_stub({'name': name, 'kind': 'func',
                    'addr': STUB_PAGE + hook, 'conv': 'thiscall',
                    'nargs': nargs, 'pop': pop, 'default': {'ret': 0}})
    m.uc.mem_write(this + 0x12, _s.pack('<I', arr))
    m.uc.mem_write(this + 0x16, _s.pack('<I', len(inp['entries'])))
    for k, (sid, flg, present) in enumerate(inp['entries']):
        if present:
            m.uc.mem_write(arr + 4 * k, _s.pack('<I', ents[k]))
            m.uc.mem_write(ents[k], _s.pack('<II', sid, flg))
    return m


SETS = {
    # two live entries -> two packed writes + header tail
    'default': dict(entries=[(1, 0, True), (2, 0, True)]),
    # middle entry is a 0x8000 tombstone -> skipped, no gap
    'tombstone-skip': dict(entries=[(1, 0, True), (2, 0x8000, True),
                                    (3, 0, True)]),
    # tombstone first, NULL slot, two live entries at the end
    'null-and-tomb': dict(entries=[(1, 0x8000, True), (0, 0, False),
                                   (3, 0, True), (4, 0, True)]),
    # nothing written -> header-only tail, SetLength(0x14)
    'all-skipped': dict(entries=[(1, 0x8000, True), (0, 0, False)]),
}
