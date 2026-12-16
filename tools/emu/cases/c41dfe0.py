"""0x41DFE0 CAIScriptFile::ReadAfterChar(sret, sLine, c) -> CString.

The suffix twin of ReadToChar (c41df20): construct an empty local, call
CString::Find(c) for real, and on a hit assign sString the tail after
that char -- exe 0x41E043: inline GetLength ([edx-8]), ecx = len-idx-1,
Right 0x7FA9F6 with its sret in the REUSED stop-char arg slot
[entry+0xC] (stack region), push eax, operator=(const CString&)
0x7FCD07 into the local, dtor 0x7FCC1A on the Right temp; the miss arm
0x41E02D just copy-ctors the empty local into the sret.  Both arms
converge on copy-ctor 0x7FC98F sret <- local, dtor local, mov eax,esi,
ret 0xC.  this (ECX) is unused.

ABI: ret 0xC = 3 stack dwords (sret, const CString& sLine, char c).

Kept divergences (write shape only, both stubbed so they never run):
- ours NRVOs -- 0x488A50 constructs sString DIRECTLY in the sret slot
  (ctor 0x488a8d via ILT 0x40C973 -> 0x8FBC00 ??0CString@@QAE@PBD@Z,
  empty literal 0xC444EB), assigns into it (op-eq receiver = sret at
  0x488ac8), returns it -- no copy-ctor, no sString dtor, no local.
  The exe local/copy-ctor/sString-dtor tail is exe-only mechanics.
- refcount vs deep copy: exe's real operator= 0x7FCD07 and ours' compat
  0x8FBCB0 both allocate; BOTH are recorded stubs so the copy semantics
  never execute -- the stream pins receiver (STACK* both sides: exe
  local, ours parked sret) and arg only.
- Find runs REAL on both sides as far as the harness allows: exe
  0x7FD095 including its static CRT strchr (in-image, runs under the
  emulator), ours via ILT 0x4066AE -> 0x8FC4B0 ?Find@CString@@QBEHD@Z
  -> 0x8FC4D0 Find(char, nStart) with its guard chain (nStart < 0 ->
  -1, nStart > length -> -1, ch == 0 -> -1) and its `sub eax,[esi]`
  index arithmetic all running for real.  Only the CRT strchr LEAF is
  hooked on ours: the compat Find calls the imported strchr through
  the IAT (`call 0xBC411B` = `jmp DWORD PTR ds:0x10319F8`), and the
  harness cannot run the real VCRUNTIME140.dll export.  The iat stub
  uses the harness' action:'strchr' -- a live scan over the same
  emulated fixture bytes the exe's static CRT really walks -- and
  ours' Find turns the returned pointer into the index itself -- if
  the compat Find's guards or index math disagreed with the exe's, the
  arms would split and the run would DIFF -- that is the point of
  leaving the rest of it real.

Fixtures: identical to c41df20 -- sLine's CStringData (nRefs=0, len,
len, chars) at SRC=0x10020000, sret parked at SRET=0x10030000, sLine's
CString object a kept blk whose pch points at SRC+0xC; neither side
writes either.  GetLength is INLINED on both sides (exe [edx-8] at
0x41e045, ours [eax-8] at 0x488ab5), so the Right nCount arg is the
real len-idx-1 int on each side and the Right call stream pins the
suffix arithmetic exactly (receiver = the sLine blk address on both
sides, arg2 = each side's reused stack slot -> STACK*).

Stubs (default ret 0 on all): ctor recorded on BOTH sides, the empty
literal compared via its bytes (arg_cstr -- exe 0x8C5CF8 / ours image
literal 0xC444EB, both 'cstr:'); Right recorded on BOTH sides (thiscall
sret convention: 2 stack args, pop 8); op-eq recorded on BOTH sides
(1 arg, pop 4 -- exe pushes Right's eax, ours pushes eax too at
0x488ac7, so the scripted ret 0 compares as 0/0); dtor inline_ok on
BOTH sides -- exe calls it twice (Right temp 0x41e06f + local temp
0x41e091), ours once (Right temp, ILT 0x4205D6 -> 0x8FBCA0
??1CString@@QAE@XZ), and inline_ok drops calls from both lists
unconditionally so the 2-vs-1 count never compares.  Plus the
ours-only CRT::strchr iat stub (kind 'iat' -- the harness writes the
hook address into IAT slot 0x10319F8 so the compat Find's indirect jmp
lands on it), cdecl 2 args with action:'strchr' scanning live memory,
pop 0 (MSVC cdecl call sites clean their own args), inline_ok so ours'
1-vs-0 call count never compares (the exe side's static CRT strchr
runs for real inside its image).

Expected verdict: EQUAL per set -- no kept writes (arg blocks
untouched), return STACK* (the parked sret) on both sides.  Driven:
suffix after a mid-string hit, suffix after a hit at index 0, hit at
the last char (Right(0) -- empty suffix), no-stop miss arm, empty line
miss arm, first-of-many hit.  Not driven: Right/operator= internals
(stubbed), exe SEH unwind paths (no faults raised), sLine nRefs<0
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
    'name': 'CAIScriptFile::ReadAfterChar',
    'short': 'ReadAfterChar: the sLine suffix after the first stop char',
    'exe': 0x41DFE0,
    'ours': ('map', '?ReadAfterChar@CAIScriptFile@@QAE?AVCString@@ABV2@D@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScriptFile',
    'this_size': 0x10,           # never dereferenced by either side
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
    this = blk_alloc(0x10)
    line = inp['line'].encode('latin-1')
    stop = inp['stop']
    sblk = blk_alloc(4)          # sLine CString object: pch -> SRC + 0xC
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    cblk = blk_alloc(4)          # stop char
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('sret', rblk, 4, 'val'), ('sline', sblk, 4, 'ref'),
                 ('stop', cblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('sline', 0, struct.pack('<I', SRC + 12))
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

    stub('CString::ctor', addrs['ctor_' + ('orig' if side == 'orig'
                                          else 'ours')],
         1, 4, cstr=[None, 1])
    stub('CString::Right', addrs['right_' + ('orig' if side == 'orig'
                                             else 'ours')],
         2, 8)
    stub('CString::op-eq', addrs['opeq_' + ('orig' if side == 'orig'
                                            else 'ours')],
         1, 4)
    stub('CString::dtor', addrs['dtor_' + ('orig' if side == 'orig'
                                           else 'ours')],
         0, 0, inline=True)
    # Find: deliberately NO function-level stub -- real call on both
    # sides (see docstring).  But ours' compat Find reaches the CRT
    # strchr through the IAT, which the harness cannot execute: hook
    # just that leaf with the harness' action:'strchr' scan over the
    # live emulated fixture bytes (same contract as the exe's in-image
    # static CRT, which really scans).  pop 0: MSVC cdecl call sites
    # clean their own args (`add esp,8` at 0x8fc4f8), so the stub must
    # not pop or esp skews by 8 and the next ret fetches garbage.
    if side == 'ours':
        m.add_stub({'name': 'CRT::strchr', 'kind': 'iat',
                    'addr': addrs['strchr_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'strchr',
                    'inline_ok': True})
    if side == 'orig':
        # exe-only NRVO tail: copy-ctor into the sret
        stub('CString::copy-ctor', EXE_COPY, 1, 4, inline=True)
    return m


SRC = 0x10020000                # sLine CStringData fixture (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)


SETS = {
    # hit mid-string: Find=5, Right(10-5-1)=4 -> "REST"
    'stop-mid': dict(line='DAVAI#REST', stop='#'),
    # first of many hits: Find=1, Right(3) -> "B#C"
    'stop-first-of-many': dict(line='A#B#C', stop='#'),
    # stop char absent: miss arm, empty result
    'no-stop': dict(line='REST', stop='#'),
    # hit at index 0: Right(4) -> the whole tail "REST"
    'stop-at-index0': dict(line='#REST', stop='#'),
    # empty line: Find misses, miss arm
    'empty-line': dict(line='', stop='#'),
    # hit at the LAST char: Right(0) -> empty suffix
    'stop-last': dict(line='REST#', stop='#'),
}
