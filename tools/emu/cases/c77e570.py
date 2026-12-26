"""Emulate CRes::GetResRef (exe 0x77E570) against ours.

exe shape (iwd2.exe):
  0x77E576  lea ecx, [esp+4]; call 0x78A960   ; local CResRef() zeroes 8B
  0x77E57F  mov eax, [esi+0x10]               ; m_pDimmKeyTableEntry
  0x77E585  je 0x77E598                       ; null -> "" arm
  0x77E591  call 0x78AC30                     ; resRef = entry->resRef
            (operator=(const CResRef&) copies entry+0 8 bytes to the
            temp AND the dead hidden-sret arg1)
  0x77E5A6  call 0x78AD40                     ; resRef = "" (0x8C5CF8)
  0x77E5AB-B9  copy temp 8 bytes -> [esp+0x14] hidden sret
  0x77E5BF  ret 4

The hidden sret pointer is the caller's -- the case declares it as the
first (and only) stack arg ('ref' mode: the harness pushes the block
address), which also matches the exe's ret 4.  EAX ends = the sret
pointer itself ('ptr' return).

NOTE: the exe has NO IsValid test -- just the entry null check. ours
(src/CRes.cpp) adds entry->resRef.IsValid(); for an entry with an
all-zero resRef ours takes the "" arm, the exe copies the zeros --
both produce the same 8 zero bytes, so the guard is not observable.
No stubs: every callee (CResRef ctor / operator= pair) runs natively
on both sides.

Fixture: entry is a fixture-allocated block; resRef sits at entry+0 on
the exe (0x78AC30 reads [arg2]) -- ours' offset read live via
layout.our_offsets on CDimmKeyTableEntry.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CRes::GetResRef',
    'short': 'entry ? operator=(entry->resRef) : operator=(""); 8B sret',
    'exe': 0x77E570,
    'ours': 'CRes::GetResRef',
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'entry_off': 0x10,   # exe CRes::m_pDimmKeyTableEntry (ours live)
    },
    'returns': 'ptr',
}

# fixture keys: rr (8 raw resRef bytes as an int pair placeholder ->
# given as a bytes key below), entry (0 = null entry).
SETS = {
    's1_null':        dict(entry=0, rr=b'\0' * 8),
    's2_copy':        dict(entry=1, rr=b'AR1000\0\0'),
    's3_empty_entry': dict(entry=1, rr=b'\0' * 8),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cres = layout.our_offsets(pdb, 'CRes')
        off_entry = cres['m_pDimmKeyTableEntry'][0]
        ktab = layout.our_offsets(pdb, 'CDimmKeyTableEntry')
        off_rr = ktab['resRef'][0]
    else:
        off_entry = CASE['extra']['entry_off']
        off_rr = 0   # exe 0x78AC30 reads [arg2] (entry+0)

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    sbuf = blk_alloc(8)   # caller's hidden sret buffer (8-byte CResRef)
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('sret', sbuf, 8, 'ref')])

    entry = 0
    if inp['entry']:
        entry = blk_alloc(0x18)
        m.uc.mem_write(entry + off_rr, inp['rr'])
    m.uc.mem_write(vm + off_entry, pack('<I', entry & 0xFFFFFFFF))
    return m
