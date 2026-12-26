"""0x781720 CAlias::CAlias(CString&) -- the alias constructor (exe 0x781720,
ret 4; ours ??0CAlias@@QAE@AAVCString@@@Z = 0x4894f0 via iwd2r.map; listings
/tmp/task-147/a7817.txt + h27817.txt; sibling case c781800.py reuses the
blob() fixture; called from CAliasList::AddAlias 0x781a90 and the ??_G
scalar-delete pair 0x781790).

Both sides build a 0x28-byte object (ours' ??_GCAlias 0x489720 sized-deletes
0x28 at 0x48973e, push 0x28; the exe's ??_GCAlias 0x781790 calls the
1-arg operator delete 0x7fc984): {+0 vtable, +4 field_4 (UNTOUCHED by the
ctor on both sides -- seeded zero), +8 CString member, +0xC CStringList
(0x1C: vt, head, tail, count, pNodeFree, pBlocks, blockSize@0x24 = 10)}.

What the case runs REAL on both sides (everything except ParseRawData):
- gate: len(a2) <= 0 skips ParseRawData (exe reads [[esp+0x18]-8] at
  0x781782/0x781786, ours [[ebp+8]]->[[eax]-8] at 0x489560/0x489568;
  jle both sides) -- the set dimension.
- CString member init: the exe plain-stores the afxEmptyString singleton
  ([0x8c1758] -> [esi+8] at 0x781750/0x781753, NO call); ours CALLS the
  real default ctor (ILT 0x416176 -> 0x900990 -> 0x901490 = `call 0x901140;
  mov [ecx],eax; ret` where 0x901140 = `mov eax,0xea8cdc; ret` -- a constant
  getter, so the whole ours path is store-only).  Both stores carry an
  image-range pointer into this+8 -> vptr_norm zaps both to 0.
- CStringList init: the exe CALLS the real ctor 0x7fb43d (7 plain stores:
  [+0xC]=0x85fb60 vt, head/tail/count/pNodeFree/pBlocks = 0, [+0x24] = 10
  blockSize, verified h7817.txt); ours INLINES the same 7 stores (0x48952E
  -0x489558, list vt 0xc4a250 at 0x489558) -- the separate COMDAT
  ??0CStringList@@QAE@H@Z 0x4895f0 exists but is NOT called here.  Same
  fields written, different order -> EQUAL(state), not EQUAL.
- vtable store order: ours stores the CAlias vt 0xc4a264 EARLY (0x489523,
  before the member init), the exe stores 0x85dbb4 LATE (0x781760, after
  the list init).  vptr_norm zaps both.

Stub contract (one stub, recorded on both sides):
- ParseRawData (exe 0x781800 ret 4 / ours ?ParseRawData@CAlias@@QAEHAAVCString@@@Z
  0x48b050 ret 4): recorded no-op, default ret 0, thiscall pop 4.  Its
  internals are row 0x781800's own verified emu case (c781800.py, all
  EQUAL); the CTOR's contract is the gate + the call with &a2 as the stack
  arg (exe `push eax` 0x78178c = the CString OBJECT address -- QAEH takes
  CString& -- and ecx = this; ours push ecx at 0x489570).  The 'empty-str'
  set records ZERO ParseRawData calls on both sides, so a call-count
  desync would be a DIFF.

Fixtures: this = blk_alloc(0x28) (classified 'this' by machine._region, so
every field store lands in the compared state and final_state replays it);
a2 = 4-byte CString object {+0 = blob+12} in BLK; the CStringData blob
(c781800 blob() pattern: nRefs -1 locked @-12, nDataLength = len @-8 -- the
REAL gate value, nAllocLength 0x40 @-4, text, NUL) in BLK because unicorn
2.1.3 leaves the stack middle inaccessible cold (c781800 docstring).
Addresses are side-independent (BLK_PTR reset per build), so the recorded
arg values compare by value.
"""

import struct

CASE = {
    'name': 'CAlias::CAlias(CString&)',
    'short': 'AliasCtor',
    'exe': 0x781720,
    'ours': ('map', '??0CAlias@@QAE@AAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'vptr_norm': True,
    'extra': {
        'pr_orig': 0x781800,
        'pr_ours': ('map', '?ParseRawData@CAlias@@QAEHAAVCString@@@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x28)
    a2obj = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('a2', a2obj, 4, 'ref')])

    # ---- fixtures (identical bytes on both sides) ----
    s = inp['s']
    base = blk_alloc(0x80)
    m.uc.mem_write(base, struct.pack('<iii', -1, len(s), 0x40)
                   + s.encode('latin-1') + b'\0')
    m.uc.mem_write(a2obj, struct.pack('<I', base + 12))
    # this is Machine-zero-filled (0x28 zeros: fresh-object state; field_4
    # stays 0 -- the ctor writes it on NEITHER side)

    # ---- the one stub (same name + shape both sides) ----
    m.add_stub({'name': 'CAlias::ParseRawData', 'kind': 'code',
                'addr': addrs['pr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    # len 0 -> the gate skips ParseRawData on both sides (0 recorded calls;
    # the member + list init still run and are compared)
    'empty-str': dict(s=''),
    # len 1 -> gate taken, ParseRawData(&a2) recorded once
    'one-char': dict(s='x'),
    # a real alias-definition line (docs/evidence/781800.md flavor): text
    # content is inert here (ParseRawData is stubbed), only len drives flow
    'alias-line': dict(s='HD0:=C:\\GAMES\\ID2'),
}
