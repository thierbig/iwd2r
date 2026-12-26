"""0x465F30 CGameAIBase::StartMovie() -- resolve a movie resource from
m_curAction's string 1 and hand it to the engine world: sMovieFileName
out-param filled by pProjector->ResolveMovieFileName(CResRef(
m_curAction.GetString1()), sMovieFileName); on failure return
ACTION_ERROR (-2) without touching the world; on success re-fetch
GetString1, convert again, g_pBaldurChitin->m_pEngineWorld->
ReadyMovie(CResRef(...), FALSE) and return ACTION_DONE (-1).

Evidence docs/evidence/465F30.md.  Exe body (SEH frame) disassembled
for this row, ours (?StartMovie@CGameAIBase@@QAEFXZ 0x4E7B30, same
SEH+cookie frame) at /tmp/r17.ours.dis -- call-for-call identical with
two absorbed asymmetries:

1. Temp plumbing: the exe pre-initialises the GetString1 sret slot
   with CString::CString(LPCTSTR) 0x7FCC88 passing the empty literal
   0x8C5CF8 (image bytes all zero), while ours default-constructs
   ??0CString@@QAE@XZ 0x943cb0 on sMovieFileName (src declares
   `CString sMovieFileName;`).  Different constructors/receivers, but
   both bodies issue exactly ONE CString ctor and TWO ~CString calls
   per path, all on stack temps -- stubbed inline_ok on both sides
   with the arity mismatch absorbed per side (Task 162 per-side
   arity doctrine).
2. Branch shape: the exe booleanises ResolveMovieFileName's return
   with neg/sbb/inc (bl = (eax == 0)) then tests bl; ours does a
   plain `test esi,esi / jne`.  Register-only, same predicate
   (any nonzero resolves), no fixture action needed.

Return constants verified against the exe image: the success tail
loads `mov si, word ptr [0x8485C4]` = 0xFFFF = -1 and the failure
tail `mov si, word ptr [0x8485CA]` = 0xFFFE = -2 -- exactly ours'
`const SHORT CGameAIBase::ACTION_DONE = -1` /
`ACTION_ERROR = -2` (src/CGameAIBase.cpp:46,55).  ours ors the world
pointer with -1 (`or esi, 0xffffffff`) for the success value; the
low 16 bits compare the same.

Global plumbing identical to c466030 (row 15): exe reads
g_pBaldurChitin at its .data literal 0x8CF6DC, ours through the build
map (?g_pBaldurChitin@@3PAVCBaldurChitin@@A); both planted with the
same chitin block.  Both binaries deref m_pEngineProjector at
[chitin+0x1C5C] and m_pEngineWorld at [chitin+0x1C88] (exe literals;
ours `mov edi,[eax+0x1c5c]` 0x4E7B77 and `mov esi,[eax+0x1c88]`
0x4E7BC3 -- same offsets, pinned in src/CBaldurChitin.h:165,176), so
one plant per offset serves both sides; the projector and world
blocks are per-side allocations with identical addresses (BLK_PTR
reset at the top of build()).

Out-of-scope contracts stubbed on both sides (c466030/c404090 seams):
GetString1 x1-or-x2 (sret = per-side stack temp -> mask 0; the exe
re-fetches on the success path exactly like ours), CString ctor /
~CString (stack temps, inline_ok), CResRef ctor (copy_ecx n=0 --
ours READS EAX right after the call 0x4E7B92->0x4E7B97 `push eax`,
same quirk c45fd20/c466030 fixed; exe's callee 0x43F060 also reads
the arg as a pointer, copying the CResRef into a local), and the two
engine seams -- ResolveMovieFileName 0x43F060 /
?ResolveMovieFileName@CBaldurProjector@@QAEHABVCResRef@@AAVCString@@@Z
(ours' thunk 0x419637 -> 0x4A08C0 confirms the pairing; VC6 argument
reuse: ours pushes sMovieFileName before the CResRef ctor and the
ctor's pop leaves it as ResolveMovieFileName's second argument --
`pop: 8` balances both sides; CResRef temp + CString& out are
per-side stack temps -> masks 0) and ReadyMovie 0x68E6E0 /
?ReadyMovie@CScreenWorld@@QAEEABVCResRef@@E@Z (thunk 0x4082D8 ->
0x7D34B0; the FALSE literal is pushed as a full dword by both sides
and compared; CResRef temp masked).

The varied axis is ResolveMovieFileName's return value -- the only
branch in the body: 0 (fail -> ACTION_ERROR, ReadyMovie absent from
the call stream), then four nonzero lanes proving the
any-nonzero-resolves predicate end to end: 1 (minimal TRUE), 2
(non-boolean TRUE), -1 (BOOL-true all-ones idiom), 0x80000000 (sign
bit).  The ready path also proves the FALSE literal reaches
ReadyMovie's second raw slot unchanged.
"""

import struct

CASE = {
    'name': 'CGameAIBase::StartMovie',
    'short': 'StartMovie: ResolveMovieFileName gate -> ReadyMovie(res, FALSE); ACTION_ERROR/-DONE',
    'exe': 0x465F30,
    'ours': ('map', '?StartMovie@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u16',
    'extra': {
        'gpc_orig': 0x8CF6DC,
        'gpc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ctor_orig': 0x7FCC88,
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'crr_orig': 0x78A970,
        'crr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'rmf_orig': 0x43F060,
        'rmf_ours': ('map', '?ResolveMovieFileName@CBaldurProjector@@QAEHABVCResRef@@AAVCString@@@Z'),
        'rdy_orig': 0x68E6E0,
        'rdy_ours': ('map', '?ReadyMovie@CScreenWorld@@QAEEABVCResRef@@E@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x5A0
CURACTION = 0x476             # m_curAction (read by both, no compare needed)
MPROJECTOR = 0x1C5C           # CBaldurChitin::m_pEngineProjector (exe + ours disasm)
MWORLD = 0x1C88               # CBaldurChitin::m_pEngineWorld (exe + ours disasm)
CHITIN_SIZE = 0x2000
PROJ_SIZE = 0x100
WORLD_SIZE = 0x100


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    pg = blk_alloc(CHITIN_SIZE)      # CBaldurChitin
    proj = blk_alloc(PROJ_SIZE)      # CBaldurProjector
    world = blk_alloc(WORLD_SIZE)    # CScreenWorld

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.set_this(0, b'\xAA' * THIS_SIZE)

    # g_pBaldurChitin = chitin block on both sides (exe .data literal
    # 0x8CF6DC; ours via the build map -- no ours address literal),
    # then the two engine members the body derefs (same offsets in
    # both binaries -- pinned in src/CBaldurChitin.h).
    m.uc.mem_write(addrs['gpc_' + side], struct.pack('<I', pg))
    m.uc.mem_write(pg + MPROJECTOR, struct.pack('<I', proj))
    m.uc.mem_write(pg + MWORLD, struct.pack('<I', world))

    # CString temp plumbing: exe ctor-from-literal (nargs 1) vs ours
    # default ctor (nargs 0) -- per-side specs, one call each path.
    if side == 'orig':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'arg_masks': [0]})          # the "" literal temp
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0]})       # sret = per-side stack temp
    # ours READS EAX right after this call (0x4E7B92 -> 0x4E7B97
    # `push eax`) and passes the CResRef by value as the pointer;
    # copy_ecx with n=0 returns ECX (= temp both sides).
    m.add_stub({'name': 'CResRef::CResRef(CString const&)', 'kind': 'code',
                'addr': addrs['crr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'copy_ecx', 'n': 0, 'ret': 'ecx'})
    # The varied axis: BOOL ResolveMovieFileName(const CResRef&,
    # CString&).  Raw args [projector, &CResRef temp, &CString out] --
    # both stack temps masked; return = inp['resolve'].
    m.add_stub({'name': 'CBaldurProjector::ResolveMovieFileName', 'kind': 'code',
                'addr': addrs['rmf_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, 0],
                'default': {'ret': inp['resolve']}})
    # void ReadyMovie(const CResRef&, BOOLEAN): the FALSE literal is
    # a full-dword push on both sides -> compared; CResRef temp masked.
    m.add_stub({'name': 'CScreenWorld::ReadyMovie', 'kind': 'code',
                'addr': addrs['rdy_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0, None]})
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'arg_masks': [0]})             # receiver = stack temp
    return m


SETS = {
    'error-resolve-0': dict(resolve=0),
    'done-resolve-1': dict(resolve=1),
    'done-resolve-2': dict(resolve=2),
    'done-resolve-minus1': dict(resolve=0xFFFFFFFF),
    'done-resolve-signbit': dict(resolve=0x80000000),
}
