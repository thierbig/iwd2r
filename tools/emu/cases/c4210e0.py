"""0x4210E0 CAIUtil::RemoveAllWS(sret, CString str) -> CString.

Strip-everything-but-alnum-and-kept-punctuation walker: by-value CString
param, local sTemp accumulates kept chars, one loop over str with an
IsCharAlphaNumericA arm, a 12-case kept-punctuation switch, and a
double-slash special (prev == '/' -> return sTemp.Left(GetLength()-1)).

exe 0x4210E0 (end 0x421207, 295 bytes): sTemp="" is the exe's INLINED
default ctor -- `mov eax,[0x8c1758]; mov [esp+0x10],eax` (0x421102/
0x42110F, afxEmptyString static, no call); loop gate = inline GetLength
of the PARAM ([esp+0x38]-8 at 0x421113/0x421117, jle 0x421121 exit);
IsCharAlphaNumericA through the IAT (`mov ebp,[0x8474ec]` 0x421123,
`call ebp` 0x421135, caller cleans -> cdecl-shaped 1 arg); op+= char
0x7FCFD1 at 0x42114F (alnum arm) and 0x421182 (punct arm); punctuation
switch: movsx c, edi=c-0x21, `cmp edi,0x3e; ja 0x421192` (0x421161/
0x421164), byte table 0x421214 -> `jmp [edx*4+0x421208]` 0x42116E --
arm 0x421175 op+=(c), arm 0x42118D `cmp bl,0x2f; je 0x4211e6` (bl =
PREV char, init 0x20, updated 0x421192); special arm 0x4211E6: inline
GetLength on sTemp, dec, push n, push esi (=sret, [esp+0x34]), Left
0x7FAA72 with ITS sret = the function's sret (0x4211F4, thiscall [sret]
[n] retn 8), then jmp 0x4211b5 -> dtors; normal exit 0x42119D: esi =
sret, copy-ctor(sret <- &sTemp) 0x7FC98F 0x4211A8, dtor sTemp 0x7FCC1A
0x4211BE, dtor str (the by-value param, callee-destroyed) 0x4211CC,
mov eax,esi, bare ret 0x4211E5.  ours 0x4892e0 is the same shape with a
REAL out-of-line default ctor (0x489311 -> ILT 0x416176 ->
??0CString@@QAE@XZ), compat shim IsCharAlphaNumericA via thunk
0x4048ea (`call; add esp,4` 0x489334), op+= ILT 0x4042b9 at
0x489346/0x48936e,
same switch bounds/table (ja 0x48935a, table 0x4893fc -> 0x4893f0),
slash check `cmp bl,0x2f; je 0x4893b6` (0x489378), special arm Left via
ILT 0x40601e 0x4893c5 (sret pushed from esi=[ebp+8]), normal tail
copy-ctor ILT 0x413fe8 0x48938d + dtors 0x489395/0x48939d, special tail
dtors 0x4893cd/0x4893d5 -- same 1-copy-ctor-2-dtor normal / Left+2-dtor
special tails as the exe.  SA = cdecl static; the by-value param is one
dword of m_pchData on the stack, callee-destroyed by both.

ABI: 2 stack dwords (hidden sret, CString str object = its m_pchData).

Stubbing:
- IsCharAlphaNumericA: REAL import on the exe only (USER32 IAT slot
  0x8474EC, loaded 0x421123, called 0x421135); ours does NOT import
  it -- ours links a compat shim ?IsCharAlphaNumericA@@YAHD@Z
  (cdecl int(char)) reached through ILT 0x4048ea (`call 0x4048ea;
  add esp,4` 0x489334/0x489335).  So the stub is split per side: exe
  kind 'iat' (harness writes the hook into the IAT slot), ours a
  plain stub at the shim's map symbol -- SAME recorded name, nargs,
  rets.  The calling convention LEGITIMATELY differs: exe side is
  stdcall pop 4 (USER32 WINAPI; the callee pops -- see the build()
  comment for the listing proof), ours side cdecl pop 0.  No
  harness action matches "is this char alphanumeric", so the verdict
  is scripted with spec['rets'] -- a per-call return sequence
  computed in build() from the set's line ([1 if chr(b).isalnum()
  else 0 for b in line], ASCII isalnum == IsCharAlphaNumericA for
  these bytes).  The stub is RECORDED (not inline_ok): both sides
  call it once per char with the same char, so the stream pins the
  walk order and the per-char ask; a wrong or extra call desyncs the
  rets sequence and the arms split -- that desync is the check.
- op+= char: RECORDED on both sides with action 'append_char' and
  repoint=TEMP+12.  The real bodies are not runnable here (exe 0x7FCFAA
  GetBuffer/COW machinery, ours compat realloc); the primitive appends
  stack_args[0]'s low byte at the object's buffer and bumps [ptr-8], so
  the caller's inline GetLength gates (exe 0x421117/0x421195 [eax-8]
  off the param; ours 0x489321/0x489381 the same) and the special arm's
  GetLength-1 walk real fixture bytes on identical state.  repoint
  redirects the object's m_pchData through ECX to the case-owned TEMP
  blob -- needed on the exe, whose sTemp starts on its image static
  0x8c1758 (unrecorded store, same drop as the inline ctor's).
- sTemp init: ours' out-of-line default ctor is OURS-ONLY inline_ok
  with action 'init_cstr' val=TEMP+12 (the exe inlines its ctor -- no
  call exists to compare); the store lands in the object's own stack
  slot and drops from the write lane.
- copy-ctor RECORDED on both sides (exe 0x4211A8, ours 0x48938d -- the
  normal-exit tail only; the special arm skips it on BOTH sides, so the
  per-set call counts match).  ret 0 both sides; nothing derefs eax
  after (both sides immediately mov eax,sret).
- dtor RECORDED on both sides: exactly 2 per run on each side (sTemp +
  the by-value param) in both tails -- the counts compare.  No action:
  the parked SRC header is never released, nRefs stays as planted.
- Left RECORDED on both sides (thiscall 2 stack args [sret][n], pop 8),
  ret 0 both sides -- ours reloads the sret from esi and never uses eax
  (0x4893c5 pushes esi=[ebp+8]).  The recorded n arg pins the
  GetLength-1 arithmetic for real on both sides.

Fixtures: str's CStringData at SRC=0x10020000 (nRefs=0, len, len,
chars), sTemp's blob at TEMP=0x10021000 (nRefs=-1 locked, len 0,
alloc 0x400, chars at TEMP+0xC), sret parked at SRET=0x10030000.
Neither side writes SRC; the return value materializes in the recorded
write stream (append bytes + len bumps) rather than the sret slot,
whose 4 bytes stay parked on both sides (the stubs own every CString
write, so "which bytes were appended, how many times, and what n the
Left got" IS the result comparison).

Expected verdict: EQUAL per set.  Driven: all-alnum (every char kept
via the IsCharAlphaNumericA arm), whitespace/at drop (default arm only),
mixed keep+drop with a kept punct char, single slash (no append, no
special), double slash after 1 char (special arm, Left(0)), double
slash after 2 chars (special arm, Left(1)), empty line (jle exit, no
calls beyond ctor/copy/dtors).  Not driven: exe SEH unwind (no faults),
COW/refcount paths (every CString body is stubbed), chars > 0x7F
(locale-dependent verdicts scripted per set, never compared against a
real CRT).
"""

import struct

EXE_OPEQ = 0x7FCFD1             # CString::operator+=(char)
EXE_COPY = 0x7FC98F             # CString::CString(const CString&)
EXE_DTOR = 0x7FCC1A             # CString::~CString
EXE_LEFT = 0x7FAA72             # CString::Left(int) -- thiscall [sret][n]

SRC = 0x10020000                # str's CStringData fixture (stack region)
TEMP = 0x10021000               # sTemp's case-owned blob (stack region)
SRET = 0x10030000               # parked returned-CString slot (stack region)

CASE = {
    'name': 'CAIUtil::RemoveAllWS',
    'short': 'RemoveAllWS: strip non-alnum, keep 12 punct chars, // special',
    'exe': 0x4210E0,
    'ours': ('map', '?RemoveAllWS@CAIUtil@@SA?AVCString@@V2@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 4,              # anchor = the str by-value param block
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',            # sret on both sides (mov eax,esi)
    'extra': {
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),   # ours-only (exe inlines)
        'opeq_orig': EXE_OPEQ,
        'opeq_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'copy_orig': EXE_COPY,
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'left_orig': EXE_LEFT,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'alnum_orig': 0x8474EC,   # exe USER32 IAT slot (exe-side literal OK)
        'alnum_ours': ('map', '?IsCharAlphaNumericA@@YAHD@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    line = inp['line'].encode('latin-1')
    sblk = blk_alloc(4)          # str by-value param: cell = m_pchData value
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    # cdecl static: anchor = the str block; hidden sret first, then the
    # by-value CString (a single pushed dword).
    m = Machine(side, pe, addrs[side], 'cdecl', sblk, 4,
                [('sret', rblk, 4, 'val'), ('str', sblk, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
    m.set_arg('str', 0, struct.pack('<I', SRC + 12))
    m.uc.mem_write(SRC, struct.pack('<iii', 0, len(line), len(line))
                   + line + b'\0' * 8)
    m.uc.mem_write(TEMP, struct.pack('<iii', -1, 0, 0x400) + b'\0' * 24)

    def stub(name, addr, nargs, pop, inline=False, **kw):
        d = {'name': name, 'addr': addr, 'conv': 'thiscall',
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0},
             'inline_ok': inline}
        d.update(kw)
        m.add_stub(d)

    # IsCharAlphaNumericA: exe = IAT import (kind 'iat', hook written
    # into the USER32 slot 0x8474EC); ours = plain stub at the compat
    # shim (ours has no such import).  Same recorded name/nargs/rets on
    # both sides, scripted verdicts per char (see docstring -- a
    # desynced call pattern splits the arms).  CALLING CONVENTION
    # DIFFERS by side and that is exe-true, not a fixture skew: the exe
    # calls the USER32 WINAPI/stdcall function -- callee pops its one
    # 4-byte arg (listing: `push edx` 0x421134, `call ebp` 0x421135,
    # then `mov eax,[esp+0x38]` 0x42113b reads the str arg slot
    # [E+8], which is only true with esp back at E-0x30; there is NO
    # add esp,4 anywhere in the loop body 0x421129-0x42119b).  ours
    # calls the compat shim cdecl with the caller cleaning (`call
    # 0x4048ea; add esp,4` 0x489334/0x489335).  So: orig stdcall pop 4,
    # ours cdecl pop 0.
    rets = [1 if chr(b).isalnum() else 0 for b in line]
    m.add_stub({'name': 'IsCharAlphaNumericA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['alnum_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'rets': rets, 'inline_ok': False})
    stub('CString::op+=', addrs['opeq_' + side], 1, 4,
         action='append_char', repoint=TEMP + 12)
    stub('CString::copy-ctor', addrs['copy_' + side], 1, 4)
    stub('CString::dtor', addrs['dtor_' + side], 0, 0)
    stub('CString::Left', addrs['left_' + side], 2, 8)
    if side == 'ours':
        # exe inlines its default ctor (0x421102/0x42110F); ours calls it.
        # inline_ok + init_cstr: point sTemp's m_pchData at TEMP+12 and
        # drop the 1-vs-0 call from the stream.
        stub('CString::ctor', addrs['ctor_ours'], 0, 0, inline=True,
             action='init_cstr', val=TEMP + 12)
    return m


SETS = {
    # all alnum: every char via the IsCharAlphaNumericA arm -> "Ab1X9"
    'alnum': dict(line='Ab1X9'),
    # default-arm drops only: space and @ -> "abc"
    'drop-ws': dict(line='a b@c'),
    # mixed: space dropped, ! kept via the switch -> "x1y!z"
    'mixed': dict(line='x1 y!z'),
    # single slash: prev != '/', no append, no special -> "AB"
    'slash-single': dict(line='A/B'),
    # double slash after 1 char: special arm, Left(0)
    'slash-double0': dict(line='A//'),
    # double slash after 2 chars: special arm, Left(1)
    'slash-double1': dict(line='AB//'),
    # empty line: jle 0x421121 / 0x489324 exit before any call
    'empty': dict(line=''),
}
