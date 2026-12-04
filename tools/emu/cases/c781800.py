"""0x781800 CAlias::ParseRawData(CString&) -> BOOL -- the hotkey/alias
definition splitter (exe 0x781800, ret 4; ours
?ParseRawData@CAlias@@QAEHAAVCString@@@Z = 0x48b050 via iwd2r.map -- QAEH =
thiscall returning int; listings /tmp/task-89-t3b12/x781800.txt +
o48b050.txt; evidence docs/evidence/781800.md; called only from
CAlias::CAlias 0x781720 at 0x781777).

Shape, verified instruction-by-instruction against both listings: field_4 =
FALSE; Find(":=") -> pos; gate1 pos <= 0 exit; field_8 = Left(pos+1) + '\\'
(the += runs unconditionally, exe 0x78187c / ours 0x48b0d7); gate2
len(s) <= pos+2 exit; loop gate len(a2) > 0 (exe reads [[esi]-8] 0x78189b,
ours the same via ebx 0x48b0f7); on entry past the gate field_4 = TRUE (exe
0x78189f / ours 0x48b0fa); loop: Find(';') -> pos2 >= 0 ? semi arm
(temp = Left(pos2), inline GetAt last-char check, maybe temp += '\\',
AddTail(temp), a2 = Right(len-pos2-1), ~Right) : no-semi arm (temp = a2 via
operator=(const CString&), the SAME inline GetAt check on the remainder,
maybe remainder += '\\', AddTail, a2 = "") -- and the loop gate exits both
arms (an empty Right remainder after a trailing ';' leaves WITHOUT the
no-semi arm and WITHOUT the a2 = "" call).  Exit: ~temp (always -- exe
0x7819d8 even on early gates, ours 0x48b2ab), return field_4 (exe
`mov ebx,[ebx+4]` 0x7819c9, ours `mov esi,[edi+4]` 0x48b2a5 -- the return
emerges from the real flag stores; ours additionally default-constructs the
temp ONCE at entry 0x48b07d, the exe plain-stores the empty singleton into
its esp slot 0x781823 -- inline_ok exclusion below).

Stub contract (the case's honesty statement, every CString method stubbed
on BOTH sides with the same name):
- operator=(const CString&) (exe 0x7fcd07 / ours 0x8fda70) and the
  copy/placement ctor (exe 0x7fc98f / ours 0x8fd950 -- ours' AddTail runs
  it per element, the exe's copies hide inside its stubbed AddTail):
  action `assign_ecx` -- store [stack_args[0]] through ECX.  Both real
  bodies reduce to that store and the loop gates read the len dword the
  store delivers, so the splitter's CONTROL FLOW runs for real on both
  sides.  The ctor stub is inline_ok (excluded from the call compare):
  ours calls it n times from the inlined AddTail, the exe never
  (same-direction as c768d50's ctor/Add exclusion).
- exe CStringList::AddTail 0x7fb5e6: inline_ok no-op (VC6 calls the real
  helper -- NewNode 0x7fb4da + operator= + list links; ours keeps AddTail
  INLINED: operator new + placement ctor + links at 0x48b178 and a second
  clone at 0x48b21a).  ours' operator new (ILT 0x408733 -> msvcrt
  ??2@YAPAXI@Z) is an ours-only inline_ok stub returning deterministic
  12-byte nodes from a stack pool (pop 0 -- cdecl, caller cleans).  Both
  list-internal paths are therefore excluded from the call compare, and
  every list write lands on the dropped stack side (see placement): the
  list bookkeeping itself is unmeasured here -- what pins the tail
  sequence is the RECORDED layer around it: the Find(';') rets, the
  Left/Right rets_writes piece pointers (blob allocation is deterministic
  and side-independent), the recorded += calls with their real byte
  writes, and the a2 stores on the arg cell.  The list LAYOUT was verified
  identical by listing (exe list+4/+8/+0xc = head/tail/count; ours field_C
  -> head/tail/count at this+0x10/+0x14/+0x18 -- x7fb5e6.txt vs o48b050),
  so nothing KNOWN-different is hidden by the drop.
- operator=(LPCTSTR) "" (exe 0x7fcd57 / ours 0x8fdac0): machine.py action
  `clear_len` -- write 0 at [[ECX]-8].  Real bodies not runnable (exe COW
  release machinery; ours' compat Release free()s a bump-allocated blob
  header).  The observable contract (len becomes 0 -> loop gate exits) is
  what the code reads; recorded (arg masked to the per-image literal,
  ret 0) on both sides.
- operator+=(char) '\\' (exe 0x7fcfd1 / ours 0x8fde10) and
  operator+=(LPCTSTR) (exe 0x7fcfaa / ours 0x8fde30): machine.py action
  `append_char`/`append_str` -- append at [[ECX]] and grow the len at
  [ptr-8].  In place is the honest COW shortcut: every blob touched is a
  case-owned fixture with nRefs -1 (locked) and spare nAllocLength, so
  neither side would allocate; recorded per byte on both sides.  THE
  GETAT CHECK IS REAL CODE in both listings (exe 0x781900-0x78190b, ours
  0x48b15d-0x48b169): they read ptr[len-1] (for an empty piece ptr[-1] =
  byte 3 of nAllocLength -- seeded 0x40 so it reads 0x00 != 0x5c) and
  branch around the += stub, so the evidence's backslash-doubling
  avoidance runs for real.
- ~CString: no-op recorded stub (default ret 0); the dtor CALL COUNT is
  part of the compare (exe 5 dtors for one semi + tail, ours the same 5
  plus its excluded entry default ctor).
- Find(":=") / Find(';') (exe 0x7fab62/0x7fd095, ours 0x8fe2e0/0x8fe270):
  `rets` = a build-time Python sim's find sequence over the same input,
  handed identically to both sides; the per-image ":=" literal is masked
  to a byte (arg_masks slot 1).  The sim ALSO computes the expected return
  (field_4 = loop entered), but the return is never forced -- it emerges
  from each side's real flag stores and is compared via returns 'u32'.
  A rets/count desync would desync every later scripted value and
  diverge the control flow -> DIFF; nothing is stepped around.

State placement: `this` sits ON THE STACK at S0 = 0x100FE7F0 (this_size
0x1C, seeded zeros -- a freshly constructed CAlias: empty list head/tail/
count, which ours' inlined AddTail really reads), so ALL this-relative
writes (field_4 flag, field_8 assign, list links) drop symmetric on both
sides.  Slots (E = ESP0-8 for the 1-arg thiscall): the a2 arg cell
A2SLOT = E+4 is BOTH sides' arg slot AND both sides' entry/semi Left sret
reused (exe [esp+0x28] 0x78184d / ours [ebp+8] 0x48b0ae -- 1-arg
coincidence); the mid-function temp TTEMP = E-0x10 (exe) / E-0x14 (ours
ebp-0x10); the semi-arm Right sret RTEMP = E-0x10 (exe [esp], ECX-held /
ours ebp-0x18 0x48b278).  All slot values are stack addresses and _norm
collapses them to 'STACK*' per side.  ours' node pool NPOOL = S0+0xA0 (8
x 12-byte nodes) is also stack-side dropped.

Unicorn 2.1.3 defect (uc_version = (2, 1, 33620479)): part of the STACK
region -- roughly 0x100f000..0x100fe00 -- is inaccessible COLD, on the
debug paths (uc_mem_read / uc_mem_write raise UC_ERR_*_UNMAPPED) AND for
executed code, and no warm-up heals it (bare-Uc repro, not ours).  The
CStringData blobs therefore live in the BLK region (blk_alloc(0x80) each:
nRefs -1 locked, nDataLength = len -- the REAL gate/check value,
nAllocLength 0x40), probe-verified cold-writable; the stack fixtures sit
in the top zone (S0..S0+0xF0, E-0x1C..E+4 -- probe11.py, all OK).  Stack
writes are dropped from the write sequence (machine.py keep), so the KEPT
writes are exactly the a2 object stores on the arg cell ('arg:a2', values
= deterministic blob ptrs), the append bytes + clear_len dword on the
blobs ('other') -- identical on both sides by construction.
"""

import struct

E = 0x100FEFF8                      # entry esp: ESP0 - 8 (1 arg + ret)
S0 = (E - 0x800) & ~0xF             # 0x100FE7F0 stack fixture base ('this')
A2SLOT = E + 4                      # arg cell AND both sides' entry Left sret
TTEMP = {'orig': E - 0x10, 'ours': E - 0x14}   # mid-function temp CString
RTEMP = {'orig': E - 0x10, 'ours': E - 0x1C}   # semi-arm Right sret
NPOOL = S0 + 0xA0                  # ours' operator-new node pool (stack)
CASE = {
    'name': 'CAlias::ParseRawData',
    'short': 'AliasParseRawData',
    'exe': 0x781800,
    'ours': ('map', '?ParseRawData@CAlias@@QAEHAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'strings': [],
    'extra': {
        'ctor_orig': 0x7FC98F,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dctor_ours': ('map', '??0CString@@QAE@XZ'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'assign_orig': 0x7FCD07,
        'assign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'assignt_orig': 0x7FCD57,
        'assignt_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'fs_orig': 0x7FAB62,
        'fs_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        'fc_orig': 0x7FD095,
        'fc_ours': ('map', '?Find@CString@@QBEHD@Z'),
        'left_orig': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'right_orig': 0x7FA9F6,
        'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'appe_orig': 0x7FCFD1,
        'appe_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'apps_orig': 0x7FCFAA,
        'apps_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'addtail_orig': 0x7FB5E6,
    },
    'returns': 'u32',
}


def _sim(s):
    """Side-independent model of the exe's control flow over input s.

    Returns None when an entry gate fails (both sides return 0; only
    Find(":=") plus the final ~CString run -- the exe's plain-store temp
    init is not a call), else a dict:
      pos     -- the Find(":=") return
      finds   -- the Find(';') return sequence (one per loop iteration)
      lefts   -- the Left() piece per Left call in call order (entry first)
      rights  -- the Right() piece per Right call in call order (entry
                 first; the semi arm's Right ALWAYS runs, possibly on a
                 count of 0 -> '' -- a trailing ';' then exits at the
                 loop gate with NO no-semi arm)
      appends -- the +=(LPCTSTR) call count (the inline GetAt check runs
                 for real and branches around the stub -- the count
                 emerges from the seeded blob bytes, not from this model;
                 the model only pre-schedules the rets-free stubs, which
                 need no count)
      ret     -- the BOOL both sides must return (field_4 = loop entered)
    """
    pos = s.find(':=')
    if pos <= 0 or len(s) <= pos + 2:
        return None
    rem = s[pos + 2:]
    finds, lefts, rights = [], [s[:pos + 1]], [rem]
    while True:
        p = rem.find(';')
        finds.append(p)
        if p < 0:
            return dict(pos=pos, finds=finds, lefts=lefts, rights=rights,
                        ret=1)
        left, rem = rem[:p], rem[p + 1:]
        lefts.append(left)
        rights.append(rem)      # the semi-arm Right runs even when empty;
        if not rem:             # the loop gate (len(a2) == 0) then exits
            return dict(pos=pos, finds=finds, lefts=lefts, rights=rights,
                        ret=1)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = S0                          # the CAlias object lives on the stack
    a2obj = blk_alloc(4)               # arg1: the a2 CString object ('ref')
    s = inp['s']
    sim = _sim(s)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('a2', a2obj, 4, 'ref')])

    # ---- fixtures (identical bytes on both sides) ----
    def blob(text):
        # BLK bump, not the stack: the stack middle is dead in unicorn
        # 2.1.3 (docstring).  CStringData: nRefs@-12 (-1: locked -> the
        # in-place += shortcut never copies), nDataLength@-8 (the REAL
        # gate/check value), nAllocLength@-4 (0x40: an EMPTY piece's
        # inline GetAt reads ptr[-1] = byte 3 of this dword = 0x00, so
        # the += arm runs -- the exe's own empty-CString edge)
        base = blk_alloc(0x80)
        m.uc.mem_write(base, struct.pack('<iii', -1, len(text), 0x40)
                       + text.encode('latin-1') + b'\0')
        return base + 12

    b0 = blob(s)                       # a2's initial buffer
    m.uc.mem_write(S0, b'\0' * 0x1C)   # fresh CAlias: list head/tail/count 0
    m.uc.mem_write(a2obj, struct.pack('<I', b0))
    if sim is not None:
        leftptrs = [blob(t) for t in sim['lefts']]    # entry + per-semi Left
        rightptrs = [blob(t) for t in sim['rights']]  # entry + per-semi Right

    # ---- stubs (same name + shape both sides, per-side addresses) ----
    if side == 'ours':
        # ours-only entry default ctor of the temp (the exe plain-stores
        # the empty singleton, no call) -- excluded from the compare,
        # same direction as every ctor exclusion in this suite
        m.add_stub({'name': 'CString::CString(default)', 'kind': 'code',
                    'addr': addrs['dctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # ours-only operator new for the inlined AddTail's nodes: cdecl,
        # caller cleans (pop 0); deterministic 12-byte nodes out of the
        # dropped stack pool -- the exe's AddTail hides the equivalent
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['opnew_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    **{'rets': [NPOOL + 12 * i for i in range(8)]},
                    'inline_ok': True})
    m.add_stub({'name': 'CString::CString(copy)', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                # ours' inlined AddTail runs it per element; the exe's
                # copies hide inside its stubbed AddTail (docstring)
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx'})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['assignt_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'clear_len',
                # per-image "" literal (exe ds:0x8c5cf8 / ours ds:0xc454cb)
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::Find(str)', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # per-image ":=" literal (exe ds:0x8b99ec / ours ds:0xc461ec)
                'arg_masks': [None, 0],
                'rets': [sim['pos'] if sim is not None
                         else s.find(':=')]})
    m.add_stub({'name': 'CString::Find(char)', 'kind': 'code',
                'addr': addrs['fc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                **({'rets': list(sim['finds'])} if sim else {})})
    m.add_stub({'name': 'CString::Left', 'kind': 'code',
                'addr': addrs['left_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                **({'rets': [A2SLOT] * len(sim['lefts']),
                    'rets_writes': [[(0, [p])] for p in leftptrs]}
                   if sim else {})})
    m.add_stub({'name': 'CString::Right', 'kind': 'code',
                'addr': addrs['right_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                **({'rets': [A2SLOT] + [RTEMP[side]] * (len(sim['rights']) - 1),
                    'rets_writes': [[(0, [p])] for p in rightptrs]}
                   if sim else {})})
    m.add_stub({'name': 'CString::operator+=(char)', 'kind': 'code',
                'addr': addrs['appe_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_char',
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator+=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['apps_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'append_str',
                # per-image "\\" literal (exe ds:0x8ab8a4 / ours' own)
                'arg_masks': [None, 0], 'default': {'ret': 0}})
    if side == 'orig':
        # exe-only: the CStringList::AddTail helper (ours inlines it);
        # excluded from the call compare like the ctor -- the tail
        # sequence is pinned by the recorded layer around it (docstring)
        m.add_stub({'name': 'CStringList::AddTail', 'kind': 'code',
                    'addr': addrs['addtail_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    # no ':=' at all: Find returns -1 -> gate1, ret 0, only Find + ~CString
    'no-sep': dict(s='abc'),
    # ':=' at pos 0: gate1 is pos > 0 -> same early exit, ret 0
    'eq0': dict(s=':=x'),
    # entry trims + appends run but gate2 (len <= pos+2) exits, ret 0
    'short-tail': dict(s='a:=b'),
    # one semi split ('b\\') + no-semi tail ('c\\') -> ret 1, 5 dtors
    'single': dict(s='a:=b;c'),
    # two semi splits + tail -> three appends, finds [1, 1, -1]
    'multi': dict(s='a:=b;c;d'),
    # no semi at all: the no-semi arm runs on the whole remainder
    'dot-tail': dict(s='a:=bcd'),
    # the piece already ends in '\\' -> the inline GetAt check SKIPS the
    # += (the evidence's backslash-doubling avoidance), tail then runs on 'c'
    'existing-bs': dict(s='a:=b\\;c'),
    # empty middle piece: Left('') length 0 -> GetAt reads ptr[-1] (byte 3
    # of nAllocLength 0x40 = 0x00 != 0x5c) -> += '\\' still runs
    'empty-piece': dict(s='a:=b;;c'),
    # trailing ';': after the semi split the remainder is empty -> the loop
    # gate exits with NO no-semi arm and NO operator=(LPCTSTR) call
    'trailing-semi': dict(s='a:=b;'),
    # the evidence's historical hotkey line (docs/evidence/781800.md)
    'hd0': dict(s='HD0:=C:\\GOG Games\\Icewind Dale II'),
}
