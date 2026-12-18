"""0x768D50 CSpawnList::ParseData(const CString&, CStringArray&) -> int --
the event-section critters= splitter (exe 0x768D50, ret 8; ours
?ParseData@CSpawnList@@QAEHABVCString@@AAVCStringArray@@@Z = 0x7db880 via
iwd2r.map -- QAEH = thiscall returning int; listings
/tmp/task-89-t3b12/x768d50.txt + o7db880.txt; evidence docs/evidence/768D50.md;
sibling of 0x768840 CSpawnFile::ParseData -- case c768840).

Shape, verified instruction-by-instruction against both listings: copy-construct
sMutableData from sData, TrimLeft + TrimRight, gate on the length at
[m_pchData-8]; loop: FindOneOf(",.") -> pos >= 0 ? Left(pos) + Mid(pos+1) +
operator=(remainder <- mid) + ~Mid + TrimRight(left) + TrimLeft(remainder) --
THE TRIMS ARE THE DIFFERENCE FROM CSpawnFile::ParseData, which trims only on
entry -- and if the LEFT piece is non-empty (gate reads the LeftTemp object's
len at [ptr-8] on BOTH sides: exe 0x768e08 reads [E+8], ours 0x7db941 reads
[ebp+8]) ++count and append it (exe ++count BEFORE the out-of-line
CStringArray::SetAtGrow 0x7fbb6a, ours ++count before the same out-of-line
helper in compat/mfc_array.cpp, both stubbed) : ~Left.  pos < 0 -> tail arm: append the
remainder, ++count (exe between SetAtGrow and Empty at 0x768e48), Empty()
(exe 0x7fcba5 / ours ILT 0x4200bd -> 0x8fe1d0); after Empty the remainder len
is 0 so the loop gate exits -- and a split that leaves an EMPTY remainder
exits the loop WITHOUT the tail arm ("AB," -> count 1, no Empty call).
Exit: ~sMutableData, return count (exe `mov eax,ebp` 0x768e75 -- the exe runs
an esp-based SEH frame and keeps the count in ebp, ours a classic ebp frame
with the count in edi, `mov %edi,%eax` 0x7db9cf).  Slot reuse differs in
placement only (exe reuses the incoming slots: sMutableData @E+4, LeftTemp
@E+8, MidTemp @E-0x10; ours ebp = E-4: sMutableData @ebp+0xc = E+8, LeftTemp
@ebp+8 = E+4 -- the two are SWAPPED, MidTemp @E-0x14): pure compiled-
representation placement, every slot is a stack address and _norm collapses
stack addresses to 'STACK*' per side, so no masking is needed for any hook
arg except FindOneOf's per-image string literal (arg_masks slot 1).

Stub contract (identical to c768840 -- the case's honesty statement, every
CString method is stubbed on BOTH sides with the same name):
- ctor/copy-ctor (exe 0x7fc98f, ours 0x8fd950 through ILT 0x4141f5 -- the
  entry ctor AND ours' per-item placement ctors share the one body) and
  operator=(const CString&) (exe 0x7fcd07, ours 0x8fda70 via ILT 0x40ad9e):
  action `assign_ecx` -- store [stack_args[0]] through ECX.  Both real
  bodies reduce to that store and the loop gates read the len dword the
  store delivers, so the splitter's CONTROL FLOW runs for real on both
  sides.  Both sides run the copy ctor exactly once (the entry copy):
  the per-item slot copies live inside SetAtGrow on both sides, so the
  ctor call is compared, not inline_ok.
- CStringArray::SetAtGrow(nIndex, const CString&) (exe 0x7fbb6a = MFC
  array_s.cpp, SetSize 0x7fba21 + operator= 0x7fcd07 on the slot; ours
  compat/mfc_array.cpp, the same out-of-line shape since the CArray
  layout fix): compared no-op stub on both sides, args compared
  (Sections, nIndex = Sections.m_nSize from the frame -- stays 0 under
  the no-op -- and the piece).  The exe's ++count-vs-SetAtGrow statement
  order (and the WSO delta's tail-arm swap, see the evidence's WSO note)
  is therefore unobservable here; the count is measured via the return.
- Empty: machine.py action `clear_len` -- write 0 at [ECX deref]-8.  The
  real bodies are NOT runnable here: the exe path hits the COW release
  0x7fcb51 / operator=(LPCTSTR) machinery, ours' compat Release()
  (compat/mfc_string.cpp:58) free()s the header of any non-singleton
  buffer -- a bump-allocated blob would crash the CRT.  The observable
  contract (nDataLength becomes 0) is what the exit gate reads;
  symmetric, and recorded (args ['STACK*'], ret 0) on both sides.
- ~CString / TrimLeft / TrimRight: no-op recorded stubs (default ret 0).
  Trim inputs are whitespace-free in every set, so stub-vs-real is
  equivalent on both sides and the trim behaviour itself stays unmeasured
  (it is CString-internal, out of scope for the splitter) -- but the TRIM
  CALL ORDER (entry TL+TR; comma arm TR(left) then TL(rest)) is measured
  and is identical on both sides.
- Left/Mid (exe 0x7faa72/0x7fa93d, ours 0x8fe730/0x8fe890): rets deliver
  the temp's address in EAX (VC6 ctor-return convention; unobserved by
  real code but recorded -- both sides return their own temp slot, both
  normalize to 'STACK*'), rets_writes write the piece's blob pointer
  through the sret (stack_args[0]) so operator='s assign_ecx deref and
  the LeftTemp len gate read REAL values.
- FindOneOf: `rets` = a build-time Python sim's find sequence over the
  same input (first index of any char in ",.", else -1); identical list
  handed to both sides.  The sim ALSO computes the expected count, but
  the return value is never forced -- it emerges from each side's real
  control flow and is compared via returns 'u32'.

All state lives outside a unicorn 2.1.3 defect (uc_version =
(2, 1, 33620479)): part of the STACK region -- roughly 0x100f000..
0x100fe00 -- is inaccessible COLD, on the debug paths (uc_mem_read /
uc_mem_write raise UC_ERR_*_UNMAPPED) AND for executed code, and no
warm-up (bulk read, ascending reads or writes) heals it; reproduced in
bare Uc without machine.py, so it is not ours.  The c768840 seeding at
S0+0x100 = 0x100f7f0 sat inside that hole.  Fix (same as c768840): the
CStringData blobs are bump-allocated in the BLK region (blk_alloc(0x80)
each -- low BLK, verified cold for debug writes and executed reads), and
only the Sections CArray frame sits on the STACK, at S0 = 0x100FE7F0
(top-of-stack zone, cold-OK; m_nSize 0, m_nMaxSize 32 -- a valid MFC
frame, read only for SetAtGrow's nIndex arg).  Stack writes are dropped
from the write sequence (machine.py keep); neither side writes the frame
(SetAtGrow is stubbed); the clear_len write at [blob-8] is the one KEPT write and is
identical on both sides (blob allocation is deterministic and
side-independent).  The recorded side is the call list + return: e.g.
"A,B" -> [ctor, TrimLeft, TrimRight, FindOneOf, Left, Mid, operator=,
~Mid, TrimRight, TrimLeft, SetAtGrow, ~Left, FindOneOf, SetAtGrow, Empty,
~CString] with
EAX=2, identical on both sides.
"""

import struct

E = 0x100FEFF4                      # entry esp: ESP0 - 12 (2 args + ret)
S0 = (E - 0x800) & ~0xF             # 0x100FE7F0 stack fixture base
LTEMP = {'orig': E + 8, 'ours': E + 4}     # exe [E+8] / ours [ebp+8]
MTEMP = {'orig': E - 0x10, 'ours': E - 0x14}
CASE = {
    'name': 'CSpawnList::ParseData',
    'short': 'SpawnListParseData',
    'exe': 0x768D50,
    'ours': ('map',
             '?ParseData@CSpawnList@@QAEHABVCString@@AAVCStringArray@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'ctor_orig': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'tl_orig': 0x7FAF47,
        'tl_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'tr_orig': 0x7FAEFB,
        'tr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'fo_orig': 0x7FD0D0,
        'fo_ours': ('map', '?FindOneOf@CString@@QBEHPBD@Z'),
        'left_orig': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'mid_orig': 0x7FA93D,
        'mid_ours': ('map', '?Mid@CString@@QBE?AV1@H@Z'),
        'sag_orig': 0x7FBB6A,
        'sag_ours': ('map', '?SetAtGrow@CStringArray@@QAEXHABVCString@@@Z'),
        'empty_orig': 0x7FCBA5,
        'empty_ours': ('map', '?Empty@CString@@QAEXXZ'),
    },
    'returns': 'u32',
}


def _sim(s):
    """Side-independent model of the exe's control flow over input s.

    Returns (finds, splits, tail, count): the FindOneOf return sequence,
    the (left, remainder) pieces per split, whether the tail arm ran
    (FindOneOf returned -1 on a non-empty remainder), and the value both
    sides must return (sum of non-empty lefts + 1 if the tail ran).
    """
    finds, splits, tail = [], [], False
    rem = s
    while True:
        i = min((rem.index(c) for c in ',.' if c in rem), default=-1)
        finds.append(i)
        if i < 0:
            tail = True                 # gate0 guarantees rem non-empty here
            break
        left, rem = rem[:i], rem[i + 1:]
        splits.append((left, rem))
        if not rem:
            break                       # loop gate fails -> exit, no tail
    count = (1 if tail else 0) + sum(1 for l, _ in splits if l)
    return finds, splits, tail, count


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    sdata_cell = blk_alloc(4)           # arg1: &sData ('ref' -> address)
    sec_cell = blk_alloc(4)             # arg2: &Sections ('val' -> S0)
    s = inp['s']
    finds, splits, tail, _count = _sim(s)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('sdata', sdata_cell, 4, 'ref'),
                 ('sec', sec_cell, 4, 'val')])

    # ---- fixtures (identical bytes on both sides) ----
    blobs = []                          # blob ptrs in allocation order

    def blob(text):
        # BLK bump, not the stack: the stack middle is dead in unicorn
        # 2.1.3 (docstring); low BLK is verified cold for debug writes
        # and executed reads
        base = blk_alloc(0x80)
        data = text.encode('latin-1') + b'\0'
        # CStringData: nRefs@-12 (rc=-1: locked, moot -- Empty is stubbed),
        # nDataLength@-8 (the REAL loop-gate value), nAllocLength@-4
        m.uc.mem_write(base, struct.pack('<iii', -1, len(text), 0x40) + data)
        ptr = base + 12
        blobs.append(ptr)
        return ptr

    sdblob = blob(s)                    # blob 0 = sData's buffer
    leftptrs = [blob(l) for l, _ in splits]
    midptrs = [blob(r) for _, r in splits]

    # CStringArray frame (STACK at S0): both sides are the exe's MFC
    # CArray<CString> shape since the CArray compat fix
    # (compat/mfc_array.h) -- +0 vptr-ish, +4 m_pData, +8 m_nSize (COUNT),
    # +0xC m_nMaxSize.  Both sides read m_nSize for SetAtGrow's nIndex and
    # leave the frame to the stubbed helper.
    elem = S0 + 0x10
    m.uc.mem_write(S0, struct.pack('<IIII', 0, elem, 0, 32))
    m.uc.mem_write(sdata_cell, struct.pack('<I', sdblob))
    m.uc.mem_write(sec_cell, struct.pack('<I', S0))

    # ---- stubs (same name + shape both sides, per-side addresses) ----
    m.add_stub({'name': 'CString::CString(copy)', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::TrimLeft', 'kind': 'code',
                'addr': addrs['tl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::TrimRight', 'kind': 'code',
                'addr': addrs['tr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::FindOneOf', 'kind': 'code',
                'addr': addrs['fo_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # per-image ",." literal (exe ds:0x8b9518 / ours ds:0xc74ea0)
                'arg_masks': [None, 0],
                **({'rets': list(finds)} if finds else {})})
    m.add_stub({'name': 'CString::Left', 'kind': 'code',
                'addr': addrs['left_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                **({'rets': [LTEMP[side]] * len(splits),
                    'rets_writes': [[(0, [p])] for p in leftptrs]}
                   if splits else {})})
    m.add_stub({'name': 'CString::Mid', 'kind': 'code',
                'addr': addrs['mid_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                **({'rets': [MTEMP[side]] * len(splits),
                    'rets_writes': [[(0, [p])] for p in midptrs]}
                   if splits else {})})
    # Both sides call the real out-of-line CStringArray::SetAtGrow(nIndex,
    # const CString&) (exe 0x7fbb6a; ours compat/mfc_array.cpp, the same
    # MFC array_s.cpp shape) with nIndex = Sections.m_nSize: a compared
    # no-op stub on both sides (the frame's m_nSize therefore stays 0, so
    # every append records index 0 on both sides -- the append COUNT is
    # the call count plus the u32 return).
    m.add_stub({'name': 'CStringArray::SetAtGrow', 'kind': 'code',
                'addr': addrs['sag_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::Empty', 'kind': 'code',
                'addr': addrs['empty_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'clear_len'})
    return m


SETS = {
    # empty input: entry gate (len 0) -> no FindOneOf, no tail, count 0
    'empty': dict(s=''),
    # single token: FindOneOf -1 on the first iteration -> tail arm only
    # (SetAtGrow + Empty + count 1)
    'single-tail': dict(s='A'),
    # one comma split: left "A" appended + tail "B" -> count 2
    'comma': dict(s='A,B'),
    # the dot separator works identically (FindOneOf char set ",.")
    'dot': dict(s='A.B'),
    # two splits, one comma one dot -> count 3, finds [1, 1, -1]
    'comma-dot': dict(s='A,B.C'),
    # empty middle piece: Left(0) skipped by the append gate (len 0) -> count 2
    'empty-middle': dict(s='A,,B'),
    # leading separator: pos 0 split with empty left skipped + tail -> count 1
    'leading-sep': dict(s=',AB'),
    # trailing separator: split then the loop gate exits on the empty
    # remainder -- NO tail arm, NO Empty call -> count 1
    'trailing-sep': dict(s='AB,'),
    # separators only: three empty-left splits, all skipped -> count 0,
    # finds [0, 0, 0], no tail
    'all-seps': dict(s=',,,'),
    # multi-char pieces + trailing separator -> three appends, no tail
    'mixed-trailing': dict(s='AA,BB.CC,'),
}
