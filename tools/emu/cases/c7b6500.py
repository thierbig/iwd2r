"""0x7B6500 CTlkFileOverrideText::RemoveString vs ours.

exe decode (0x7B6500, thiscall `ret 4`, arg nOffset @ [ebp+8], void, SEH
frame with two unwind blocks that call 0x7FD179):
- 0x7B6528-0x7B6548 inlined CTlkFileOverrideTextEntry ctor at [ebp-0x224]
  (0x20C bytes: [+0]=0, [+4]=-1, m_text zeroed via rep stosd 0x80 dwords,
  [+0x208]=-1), nCurr=nPrev=arg (ebx / [ebp-0x14]).
- 0x7B654E-0x7B6558 Seek(0, begin) via vcall [vptr+0x28] on THIS (the
  object IS the CFile); 0x7B655D-0x7B6565 Read(&m_nNextFreeOffset, 4)
  via vcall [vptr+0x34] -- the loop control keeps ebx = the ARG, the
  Read deposit only feeds the tail's entry.m_nNextOffset link.
- Loop 0x7B6568: `cmp ebx,-1; je 0x7B65D5`; body 0x7B656D-0x7B65C5:
  nPrev=ebx; Seek(nCurr, begin) [vptr+0x28]; Read(&entry, 0x20C)
  [vptr+0x34]; nCurr = entry.m_nNextOffset (0x7B6594, [ebp-0x1c] =
  entry+0x208); memset(entry.m_text); Seek(nPrev, begin); Write(&entry,
  0x20C) [vptr+0x38] -- entries are written chain-REVERSE (deepest
  first).
- Tail 0x7B65D5: entry.m_nNextOffset = m_nNextFreeOffset ([esi+0x10]);
  Seek(nPrev, begin); Write(&entry, 0x20C); m_nNextFreeOffset = arg
  (0x7B660A [edi]=ecx); Seek(0, begin); Write(&m_nNextFreeOffset, 4).
ours (0x7e5db0, src/CTlkFileOverride.cpp 126-155): same shape, same
vcall slots for ours' own CFile vtable (Read +0x08, Write +0x0C, Seek
+0x10).  The clean RelWithDebInfo build OUTLINES the local entry ctor
(0x7e5100 via ILT 0x4038b4: [+0]=0, [+4]=-1, imported memset over
m_text, [+0x208]=-1) where the exe inlines it (rep stosd) — same final
bytes, the memset import stubbed with the stock 'fill' action below.

Fixture: fake vtable per side planted at this+0, routing each side's
slots to ONE shared hook per method so the call records compare by
name+vector (c7b6190 pattern); thiscall KEPT stubs (nargs = stack args
only, callee pops).  this = 0x16-byte block (exe sizeof, from
CTlkFileOverride m_text @0x36 + sizeof 0x4C; ours pinned by
offsetof(CTlkFileOverrideText, m_bOpen) == 0x14 under pack(2)).  File
content arrives through the read_buf stub action: the first blob fills
&m_nNextFreeOffset (4 bytes, a this-write the write lane compares), one
0x20C blob per entry Read carries the chain's m_nNextOffset at
entry+0x208 (exe literal from 0x7B6594; ours' live offset asserted
equal via layout.nested_offset so the fixture dies loudly if the entry
layout moves).  Entry-body writes are stack-lane and drop non-strict;
the observables are the Seek/Read/Write call vectors (real offsets) and
the two this-writes (Read deposit, final free-list store).
"""

import struct as _s

_CASE = {
    'name': 'CTlkFileOverrideText::RemoveString',
    'short': 'TlkFileOverrideText::RemoveString',
    'exe': 0x7B6500,
    'ours': ('map', '?RemoveString@CTlkFileOverrideText@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CTlkFileOverrideText',
    'this_size': 0x16,
    'members': ('m_nNextFreeOffset', 'm_bOpen'),
    'field_mapped': False,
    'returns': 'void',
    # ours' outlined entry ctor zero-fills m_text through the CRT memset
    # import (`jmp *[.idata slot]` thunk at 0xbc9269); the harness leaves
    # IAT slots unmapped, so it is stubbed via the established
    # ('import', name) + kind 'iat' idiom (c42adf0 precedent).
    'extra': {
        'memset_ours': ('import', 'memset'),
    },
}

CASE = _CASE

# shared hook literals (c7b6190 pattern) + exe file-format literals
H_SEEK = 0x200
H_READ = 0x210
H_WRITE = 0x220
ENTRY_SIZE = 0x20C     # exe push 0x20c (0x7B6589/0x7B65BA/0x7B65FA)
ENTRY_NEXT_OFF = 0x208  # entry.m_nNextOffset: 0x7B6594 reads [entry+0x208]


def _entry(nxt):
    b = bytearray(ENTRY_SIZE)
    b[ENTRY_NEXT_OFF:ENTRY_NEXT_OFF + 4] = _s.pack('<I', nxt & 0xFFFFFFFF)
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    import layout
    # exe file-format literal 0x208 vs ours' live entry record
    eo = layout.nested_offset(ctx['pdb'], 'CTlkFileOverrideTextEntry',
                              ('m_nNextOffset',))
    assert eo == ENTRY_NEXT_OFF, (
        f'stale entry layout: ours m_nNextOffset {hex(eo)} != exe '
        f'{hex(ENTRY_NEXT_OFF)}')
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                (('nOffset', argb, 4, 'val'),))
    m.uc.mem_write(argb, _s.pack('<I', inp['nOffset'] & 0xFFFFFFFF))
    # each side routes ITS OWN slots to the shared hooks
    slots = {'orig': (0x28, 0x34, 0x38), 'ours': (0x10, 0x08, 0x0C)}[side]
    fvt = blk_alloc(0x40)
    m.uc.mem_write(this, _s.pack('<I', fvt))
    m.uc.mem_write(fvt + slots[0], _s.pack('<I', STUB_PAGE + H_SEEK))
    m.uc.mem_write(fvt + slots[1], _s.pack('<I', STUB_PAGE + H_READ))
    m.uc.mem_write(fvt + slots[2], _s.pack('<I', STUB_PAGE + H_WRITE))
    m.add_stub({'name': 'CFile::Seek', 'kind': 'func',
                'addr': STUB_PAGE + H_SEEK, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # script = the file's bytes: [free-list head] + [entry per chain hop]
    script = [_s.pack('<I', inp['freeHead'] & 0xFFFFFFFF)]
    script += [_entry(nxt) for nxt in inp['chain']]
    m.add_stub({'name': 'CFile::Read', 'kind': 'func',
                'addr': STUB_PAGE + H_READ, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'read_buf',
                'script': list(script), 'default': {'ret': 1}})
    m.add_stub({'name': 'CFile::Write', 'kind': 'func',
                'addr': STUB_PAGE + H_WRITE, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 1}})
    if side == 'ours':
        # the outlined entry ctor's memset(&entry.m_text, 0, 0x200): exe
        # zero-fills inline (rep stosd), so this stub is single-side and
        # must be inline_ok; 'fill' is the stock memset(dst,val,n) action.
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


SETS = {
    # nOffset = -1 -> immediate tail: link m_nNextFreeOffset (0x230 from
    # the Read deposit) into the entry, free-list head := nOffset
    'tail-only': dict(nOffset=-1, freeHead=0x230, chain=[]),
    # one entry at 0x20C, empty free list -> one Seek/Read + two Writes
    'one-entry': dict(nOffset=0x20C, freeHead=-1, chain=[-1]),
    # chain 0x20C -> 0x418 -> end: entries written chain-reverse
    'two-entries': dict(nOffset=0x20C, freeHead=0x230, chain=[0x418, -1]),
    # start mid-chain at the second entry (0x418) -> only it is rewritten
    'mid-chain': dict(nOffset=0x418, freeHead=-1, chain=[-1]),
}
