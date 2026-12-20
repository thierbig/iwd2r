"""0x4216D0 CAIUtil::ReadAfterChar(sret, CString& line, c) -> CString.

The suffix twin of ReadToChar (c4215f0), cloned from CAIScriptFile's
ReadAfterChar (c41dfe0): construct an empty local, call CString::Find(c)
for real, and on a hit assign sString the tail after that char -- exe
0x4216D0: temp="" via ctor 0x7FCC88 (empty literal 0x8C5CF8 at 0x4216EA),
Find 0x7FD095 at 0x421714, on idx < 0 the miss arm 0x42171D copy-ctors
the empty local into the sret (0x7FC98F); on a hit 0x421733 inlines
GetLength ([edx-8]), computes len-idx-1, calls Right 0x7FA9F6 with its
sret in a stack slot (0x42173C, REUSED stop-char arg slot region),
operator=(const CString&) 0x7FCD07 at 0x421752 into the local, dtor
0x7FCC1A on the Right temp; both arms converge on copy-ctor 0x7FC98F
sret <- local (0x42176F) + dtor local (0x421781), mov eax,esi, ret
(cdecl bare, args cleaned by caller).  this is unused (SA = cdecl
static; ours' src takes a non-const CString&, same one-pointer ABI).

ABI: 3 stack dwords (hidden sret, CString& line, char c).

Kept divergences (write shape only, all stubbed so they never run):
- ours NRVOs -- 0x488E70 constructs sString DIRECTLY in the sret slot
  (ctor 0x488EAF via ILT 0x40C7FC -> ??0CString@@QAE@PBD@Z, empty
  literal 0xC494EB), assigns into it (op-eq receiver = sret at
  0x488EEA), returns it -- no copy-ctor, no sString dtor, no local
  (one dtor for the Right temp at 0x488EFB via ILT 0x420266).  The exe
  local/copy-ctor/sString-dtor tail is exe-only mechanics.
- refcount vs deep copy: exe's real operator= 0x7FCD07 and ours' compat
  op= both allocate; BOTH are recorded stubs so the copy semantics
  never execute -- the stream pins receiver and arg only.
- Find runs REAL on both sides as far as the harness allows: exe
  0x7FD095 including its static CRT strchr (in-image, runs under the
  emulator), ours via ILT 0x4065EB -> ?Find@CString@@QBEHD@Z (map
  0x9011D0) with its guard chain and index arithmetic all running for
  real.  Only the CRT strchr LEAF is hooked on ours: the compat Find
  calls the imported strchr through the IAT, which the harness cannot
  execute -- the iat stub uses the harness' action:'strchr', a live
  scan over the same emulated fixture bytes the exe's static CRT
  really walks -- and ours' Find turns the returned pointer into the
  index itself -- if the compat Find's guards or index math disagreed
  with the exe's, the arms would split and the run would DIFF -- that
  is the point of leaving the rest of it real.

Fixtures: identical to c41df20/c41dfe0 -- line's CStringData (nRefs=0,
len, len, chars) at SRC=0x10020000, sret parked at SRET=0x10030000,
line's CString object a kept blk whose pch points at SRC+0xC; neither
side writes either.  GetLength is INLINED on both sides (exe [edx-8]
at 0x421735, ours [eax-8] at 0x488ED7), so the Right nCount arg is the
real len-idx-1 int on each side and the Right call stream pins the
suffix arithmetic exactly (receiver = the line blk address on both
sides, arg0 = each side's reused stack slot -> STACK*).

Stubs (default ret 0 on all): ctor recorded on BOTH sides, the empty
literal compared via its bytes (arg_cstr -- exe 0x8C5CF8 / ours image
literal 0xC494EB, both 'cstr:'); Right recorded on BOTH sides (thiscall
sret convention: 2 stack args, pop 8); op-eq recorded on BOTH sides
(1 arg, pop 4 -- exe pushes Right's eax, ours pushes eax too at
0x488EE9, so the scripted ret 0 compares as 0/0); dtor inline_ok on
BOTH sides -- exe calls it twice (Right temp 0x42175F + local temp
0x421781), ours once (Right temp), and inline_ok drops calls from both
lists unconditionally so the 2-vs-1 count never compares; copy-ctor
inline_ok on the exe side only (NRVO tail).  Plus the ours-only
CRT::strchr iat stub (kind 'iat' -- the harness writes the hook address
into the IAT slot so the compat Find's indirect jmp lands on it),
cdecl 2 args with action:'strchr' scanning live memory, pop 0 (MSVC
cdecl call sites clean their own args), inline_ok so ours' 1-vs-0 call
count never compares (the exe side's static CRT strchr runs for real
inside its image).

Unlike ReadToChar (c4215f0), stop-at-index0 IS drivable: the exe's
match arm is taken by a plain `jge` (0x42171B) and always calls Right
(no jle fold around Left), and ours likewise (js 0x488F00 only skips
the match body) -- Right(len-1) is real on both sides.

Expected verdict: EQUAL per set -- no kept writes (arg blocks
untouched), return STACK* (the parked sret) on both sides.  Driven:
suffix after a mid-string hit, suffix after a hit at index 0, hit at
the last char (Right(0) -- empty suffix), no-stop miss arm, empty line
miss arm, first-of-many hit.  Not driven: Right/operator= internals
(stubbed), exe SEH unwind paths (no faults raised), line nRefs<0
locked path (source never mutated by either side).
"""

import struct

EXE_CTOR = 0x7FCC88             # CString::CString(const char*)
EXE_FIND = 0x7FD095             # CString::Find(char) -- runs REAL, no stub
EXE_RIGHT = 0x7FA9F6            # CString::Right(int)
EXE_OPEQ = 0x7FCD07             # CString::operator=(const CString&)
EXE_COPY = 0x7FC98F             # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A             # CString::~CString

CASE = {
    'name': 'CAIUtil::ReadAfterChar',
    'short': 'ReadAfterChar: the line suffix after the first stop char',
    'exe': 0x4216D0,
    'ours': ('map', '?ReadAfterChar@CAIUtil@@SA?AVCString@@AAV2@D@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 4,              # anchor = the line ref block, never dereferenced
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # sret on both sides -> STACK*
    'extra': {
        'ctor_orig': EXE_CTOR,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'right_orig': EXE_RIGHT,
        'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'opeq_orig': EXE_OPEQ,
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'copy_orig': EXE_COPY,   # exe-only NRVO tail (inline_ok)
        'dtor_orig': EXE_DTOR,   # both sides, inline_ok (2 vs 1 calls)
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'strchr_ours': ('import', 'strchr'),  # compat Find's CRT leaf
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    line = inp['line'].encode('latin-1')
    stop = inp['stop']
    sblk = blk_alloc(4)          # line CString object: pch -> SRC + 0xC
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    cblk = blk_alloc(4)          # stop char
    # cdecl static: anchor = first ref block (sline); hidden sret first
    m = Machine(side, pe, addrs[side], 'cdecl', sblk, 4,
                [('sret', rblk, 4, 'val'), ('line', sblk, 4, 'ref'),
                 ('stop', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('line', 0, struct.pack('<I', SRC + 12))
    m.set_arg('stop', 0, struct.pack('<I', ord(stop)))
    hdr = struct.pack('<iii', 0, len(line), len(line))
    m.uc.mem_write(SRC, hdr + line + b'\0' * 8)

    def stub(name, addr, nargs, pop, cstr=None, inline=False):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        if cstr is not None:
            d['arg_cstr'] = cstr
        m.add_stub(d)

    stub('CString::ctor', addrs['ctor_' + side], 1, 4, cstr=[None, 1])
    stub('CString::Right', addrs['right_' + side], 2, 8)
    stub('CString::op-eq', addrs['opeq_' + side], 1, 4)
    stub('CString::dtor', addrs['dtor_' + side], 0, 0, inline=True)
    # Find: deliberately NO function-level stub -- real call on both
    # sides (see docstring).  But ours' compat Find reaches the CRT
    # strchr through the IAT, which the harness cannot execute: hook
    # just that leaf with the harness' action:'strchr' scan over the
    # live emulated fixture bytes (same contract as the exe's in-image
    # static CRT, which really scans).  pop 0: MSVC cdecl call sites
    # clean their own args, so the stub must not pop or esp skews by 8
    # and the next ret fetches garbage.
    if side == 'ours':
        m.add_stub({'name': 'CRT::strchr', 'kind': 'iat',
                    'addr': addrs['strchr_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'strchr',
                    'inline_ok': True})
    if side == 'orig':
        # exe-only NRVO tail: copy-ctor into the sret
        stub('CString::copy-ctor', EXE_COPY, 1, 4, inline=True)
    return m


SRC = 0x10020000                # line CStringData fixture (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)


SETS = {
    # hit mid-string: Find=5, Right(10-5-1)=4 -> "REST"
    'stop-mid': dict(line='DAVAI#REST', stop='#'),
    # first of many hits: Find=1, Right(3) -> "B#C"
    'stop-first-of-many': dict(line='A#B#C', stop='#'),
    # stop char absent: miss arm, empty result
    'no-stop': dict(line='REST', stop='#'),
    # hit at index 0: Right(4) -> the whole tail "REST" (no exe fold here)
    'stop-at-index0': dict(line='#REST', stop='#'),
    # empty line: Find misses, miss arm
    'empty-line': dict(line='', stop='#'),
    # hit at the LAST char: Right(0) -> empty suffix
    'stop-last': dict(line='REST#', stop='#'),
}
