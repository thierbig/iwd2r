"""0x465F30 CGameAIBase::StartMovie() -- resolve a movie resource from
m_curAction's string 1 and hand it to the engine world: sMovieFileName
out-param filled by pProjector->ResolveMovieFileName(CResRef(
m_curAction.GetString1()), sMovieFileName); on failure return
ACTION_ERROR (-2) without touching the world; on success re-fetch
GetString1, convert again, g_pBaldurChitin->m_pEngineWorld->
ReadyMovie(CResRef(...), FALSE) and return ACTION_DONE (-1).

Evidence docs/evidence/465F30.md.  Exe body 0x465F30..0x46602D (SEH
frame) and ours (?StartMovie@CGameAIBase@@QAEFXZ, same SEH+cookie
frame) disassembled again for Task 260 and read call for call: no
code difference.  Frame slots -- exe sMovieFileName E-0x1C (ctor
0x465F56), GetString1 temp E-0x18 (twice: 0x465F70 and 0x465FEE's
argument), CResRef temp E-0x14 (twice); ours ebp-0x20 / ebp-0x1C /
ebp-0x18 -- the same reuse on both sides.  What the old sets never
compared is the MOVIE NAME -- GetString1's by-value CStrings were
masked, the CResRef arguments were masked pointers and sMovieFileName
was masked as well.  Now:

  GetString1 x2        planted CString answers per set ('a' the first
                       call, 'b' the second; the game answers the same
                       member twice -- two different answers tell the
                       lanes apart).  The stub stores the data pointer
                       through the sret slot and hands the slot back.
  CString ctor         exe: ECX = sMovieFileName, one stack arg = the
                       "" literal 0x8C5CF8 (0x7FCC88, the inlined
                       default ctor); ours: default ctor on ECX only.
                       Both stubbed to point sMovieFileName at a
                       planted EMPTY CStringData, inline_ok.
  CResRef ctor         runs FOR REAL on both sides (reads only the
                       planted bytes -- c78a970): upcase, clip at 8,
                       zero-fill.  ours' memcpy import is a stub,
                       inline_ok against the exe's rep movs.
  ResolveMovieFileName records the 8 resref bytes of its first argument
                       and the content of the out-param BEFORE the call
                       ('cstr:' = still empty), then writes the per-set
                       'out' answer into it (a resolved file name) and
                       returns inp['resolve']
  ReadyMovie           records the 8 resref bytes and the flag
  ~CString             records the content of the destroyed string, so
                       the out-param must be the local that is destroyed

Notes with no observable effect:
1. Branch shape: the exe booleanises ResolveMovieFileName's return
   with neg/sbb/inc (bl = (eax == 0), 0x465F9F) then tests bl; ours
   does a plain `test esi,esi / jne`.  Same predicate: any nonzero
   resolves (sets 1, 2, -1, 0x80000000 all take the ready path).
2. Member-read order: the exe loads m_pEngineProjector AFTER the first
   GetString1 (0x465F75) and m_pEngineWorld after the second
   (0x465FDB); the source's `pProjector = ...` line makes ours load
   the projector first and the world before the second GetString1.
   A member read has no side effect.
3. Return constants verified against the exe image: the success tail
   loads `mov si, word ptr [0x8485C4]` = 0xFFFF = -1 and the failure
   tail `mov si, word ptr [0x8485CA]` = 0xFFFE = -2 -- exactly ours'
   `const SHORT CGameAIBase::ACTION_DONE = -1` /
   `ACTION_ERROR = -2` (src/CGameAIBase.cpp:46,55).  ours ors the
   world pointer with -1 (`or esi, 0xffffffff`) for the success
   value; the low 16 bits compare the same.

Global plumbing identical to c466030: exe reads g_pBaldurChitin at
its .data literal 0x8CF6DC, ours through the build map
(?g_pBaldurChitin@@3PAVCBaldurChitin@@A); both planted with the same
chitin block.  Both binaries deref m_pEngineProjector at
[chitin+0x1C5C] and m_pEngineWorld at [chitin+0x1C88] (exe literals;
ours `mov edi,[eax+0x1c5c]` and `mov esi,[eax+0x1c88]` -- same
offsets, pinned in src/CBaldurChitin.h), so one plant per offset
serves both sides; the projector and world blocks are per-side
allocations with identical addresses (BLK_PTR reset at the top of
build()).

One-sided flips of ours (Task 260), all caught: second GetString1
call removed (5 DIFF: ReadyMovie and the dtor see 'a' where the exe
sees 'b'), first GetString1 call removed (6 ERROR: ours' real CResRef
ctor reads the NULL temp), out-param pointer moved to the temp
(5 DIFF: 'out-before' is no longer empty, the resolved name dies in
the temp), jne -> je (6 DIFF: swapped return values), ReadyMovie
flag 0 -> 1 (5 DIFF).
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
        'memcpy_ours': ('import', 'memcpy'),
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


def cstr_blob(m, text):
    """A planted CStringData (nRefs 1, nDataLength at chars-8,
    nAllocLength at chars-4) + the chars + NUL in one case block; returns
    m_pchData (the char pointer)."""
    from machine import blk_alloc
    d = blk_alloc(12 + len(text) + 1)
    m.uc.mem_write(d, struct.pack('<iii', 1, len(text), len(text))
                   + bytes(text) + b'\0')
    return d + 12


def cstr_obj(m, obj):
    """'cstr:<text>' of the CString OBJECT at obj (a CString& argument)."""
    d = struct.unpack('<I', m.uc.mem_read(obj, 4))[0]
    if not d:
        return 'cstr:<null>'
    try:
        return m._cstr_at(d)
    except Exception:
        return 'cstr:<unreadable %#x>' % d


def resref_of(m, ptr):
    """'resref:<8 bytes>' of the CResRef object at ptr (NULs trimmed)."""
    try:
        res = bytes(m.uc.mem_read(ptr, 8)).rstrip(b'\0').decode('latin-1')
    except Exception:
        res = '<unreadable %#x>' % ptr
    return 'resref:' + res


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

    # what m_curAction.GetString1() answers ('a', then 'b'), the empty
    # CStringData sMovieFileName starts as, and the resolved file name
    # ResolveMovieFileName writes back ('out')
    pa = cstr_blob(m, inp['a'])
    pb = cstr_blob(m, inp['b'])
    pempty = cstr_blob(m, b'')
    pout = cstr_blob(m, inp['out'])

    # CString temp plumbing: exe ctor-from-literal (0x465F41: ECX =
    # the local, one stack arg = the "" literal 0x8C5CF8, masked) vs
    # ours default ctor (0x511EF0: ECX only) -- both point sMovieFileName
    # at the planted empty CStringData.
    if side == 'orig':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'arg_masks': [0],
                    'action': 'init_cstr', 'val': pempty})
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'action': 'init_cstr', 'val': pempty})
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],       # sret = per-side stack temp
                'ret': 'arg0',
                'rets_writes': [[(0, [pa])], [(0, [pb])]]})
    # CResRef::CResRef(const CString&) runs FOR REAL on both sides (no
    # stub; c78a970).  Its one call: ours' memcpy import (honest 3-arg
    # copy, cdecl; the exe's inline rep movs 0x78ACEE is its counterpart).
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'addr': addrs['memcpy_' + side],
                    'kind': 'iat', 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy'})

    def resolve(m, raw):
        """BOOL ResolveMovieFileName(const CResRef&, CString&): raw =
        [projector, &CResRef, &out].  Record the resref bytes and what
        the out-param holds before the call, then answer with 'out'."""
        rec = [m._norm(raw[0]), resref_of(m, raw[1]),
               'out-before:' + cstr_obj(m, raw[2])]
        m.uc.mem_write(raw[2], struct.pack('<I', pout))
        return inp['resolve'], rec

    m.add_stub({'name': 'CBaldurProjector::ResolveMovieFileName', 'kind': 'code',
                'addr': addrs['rmf_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'action': resolve})
    # void ReadyMovie(const CResRef&, BOOLEAN): resref bytes + flag.
    m.add_stub({'name': 'CScreenWorld::ReadyMovie', 'kind': 'code',
                'addr': addrs['rdy_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'action': lambda m, raw: (0, [m._norm(raw[0]),
                                              resref_of(m, raw[1]),
                                              '%#x' % raw[2]])})
    # ~CString: the content of the string that dies (the out-param must
    # be the local destroyed at the end).
    m.add_stub({'name': '~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'action': lambda m, raw: (0, ['cstr-dtor:' + cstr_obj(m, raw[0])])})
    return m


# resolve = ResolveMovieFileName's answer; a / b = what
# m_curAction.GetString1() answers the first / the second time; out = the
# file name ResolveMovieFileName writes into sMovieFileName.
SETS = {
    'error-resolve-0': dict(resolve=0, a=b'ar1000', b=b'ar1000',
                            out=b'NOTFOUND'),
    'done-resolve-1': dict(resolve=1, a=b'ar1000', b=b'ar1000',
                           out=b'movies\\ar1000.wbm'),
    'done-resolve-2': dict(resolve=2, a=b'X', b=b'Y', out=b'x.wbm'),
    'done-resolve-minus1': dict(resolve=0xFFFFFFFF, a=b'LONGNAME12',
                                b=b'LONGNAME34', out=b'long'),
    'done-resolve-signbit': dict(resolve=0x80000000, a=b'', b=b'',
                                 out=b''),
    'done-empty-then-name': dict(resolve=3, a=b'', b=b'AR2000',
                                 out=b'o'),
}
