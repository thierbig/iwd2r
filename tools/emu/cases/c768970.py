"""CASE 0x768970 CSpawnList::CSpawnList(CMemINI*, const CString&) -> void

(ours ??0CSpawnList@@QAE@PAVCMemINI@@ABVCString@@@Z, src/CSpawn.cpp:401;
 builds the per-area spawn list from the INI section <area>.  Body
 decode, docs/evidence/768970.md + ghidra-exports/decompile/768970.c:

  - base CPtrList(10) construction + CObList::RemoveAll run REAL on the
    exe (0x7FB239/0x7FB278 region); ours compat CList ctor is an inline
    m_nBlockSize=10 store and RemoveAll() is the real ours compat fn --
    both write the same zeroed base cells on a zero-filled receiver.
  - member init BEFORE the base/RemoveAll on both sides: mInterval
    (this+0x34) = INT_MAX, field_20/24/28 (+0x20/+0x24/+0x28) = 0,
    CheckSpawnTimes (+0x2C) = 0, SpawnTimeOfDay (+0x30) = 0,
    pControlVar (+0x38) = NULL.  mSectionAlias (+0x1C) starts as the
    empty-CString singleton store on both sides (exe inlines the
    [0x8C1758] dword, ours calls the real ??0CString) -- both store an
    image dword, so vptr_norm zaps the cell symmetrically; the real
    op= below then overwrites it.
  - assert gate (768970.c:42 / ours Spawn.cpp:419 UTIL_ASSERT_MSG
    pMemINI != NULL "Empty INI"): pMemINI is non-NULL in every set, the
    assert arm is skipped on both sides.
  - pMemINI->GetSection(sSection) (768970.c:45, stubbed); branch gate
    `pSection != 0 && *(int*)(pSection + 0xC) > 0` reads
    CPtrList::m_nCount through the returned pointer on both sides.
  - inside the branch: mSectionAlias = pSection->GetSectionName()
    (768970.c:47 CString::operator= with arg pSection+0x1C; ours
    GetSectionName is an inline const-ref so the same op= shape fires).
    The op= is STUBBED on both sides with the assign_ecx action
    (c409090 precedent): [dst m_pData] = [src m_pData], so the state
    compare proves both sides sourced the alias from sec+0x1C -- a live
    layout claim on ours CMemINISection::mSectionName (asserted against
    the ours PDB below).  Content-copy machinery (exe CStringData vs
    ours TString refcount) is deliberately not exercised; nothing in
    the driven arms derefs the alias.

  DEVIATION (NOTE: Uninline in src/CSpawn.h): exe inlines its
  CSpawnList::GetINIKey, ours calls the real out-of-line
  ?GetINIKey@CSpawnList@@QAEHPAVCMemINISection@@ABVCString@@AAV1@@Z
  (unstubbed, runs on both-sides-equal fixture state).  With every
  CMemINISection::Get stubbed to 0 the four Get calls happen in the
  same order (alias-list, interval, control, control -- 768970.c:51,
  88, 98, 131 vs ours AliasListKey/IntervalKey/ControlKey/ControlKey)
  and with equal counts on both sides, so the strict stubbed-call
  compare still holds.

  UNDRIVEN ARMS (Get stub rets 0 on both sides in the three base sets,
  both sides skip them identically through their gates): the alias-list
  ParseData + CSpawn ctor/AddTail loop (768970.c:53-86), the interval
  ToNumberWrapper/atoi arm (768970.c:88-96, driven-side plumbing would
  need real CString returns from the Get stub -- out of scope here) and
  the control CSpawnVar new arm (768970.c:98-129).  Their gate
  structure is what the base sets prove: Get fires 4x in the same
  order and every guarded store keeps its init value on both sides.
  The mInterval < 15 clamp (768970.c:96 region / ours Spawn.cpp:450)
  is driven only in its not-taken form: mInterval stays INT_MAX
  through it on both sides.

  DRIVEN in the spawn-times-empty set: the 4th arm, the spawn-times
  read (exe 0x768c73-0x768ceb / ours Spawn.cpp:468).  Exe shape:
  CheckSpawnTimes (+0x2C) = 0 BEFORE the Get (0x768c7e -- the same
  ControlKey global 0x8FA85C the 3rd arm Gets, on BOTH 3rd-arm paths:
  3rd miss je 0x768c77 falls straight in); on a hit op=(const
  CString&) 0x7fcd07, TrimRight 0x7faefb, TrimLeft 0x7faf47,
  MakeLower 0x7fd102, then the mask parse: len at [m_pData-8], mask
  edi=0 bit ecx=0, n=len-1 clamped to 31 (0x768cbe jle / 0x768cc3),
  empty exit jl 0x768ce8, loop body 0x768cd0-0x768ce6 (skip '0' 0x30
  and 'o' 0x6f, else edi |= 1<<ecx), unconditionally [esi+0x30]=edi
  (0x768ce8) and CheckSpawnTimes=TRUE (0x768ceb).  OURS pre-fix
  stopped after MakeLower -- no mask parse, no CheckSpawnTimes=TRUE --
  which the empty-value set exposes as a DIFF on +0x2C (+0x30): the
  hour gate CSpawnList::Execute (0x768FA0 / ours Spawn.cpp:542) never
  armed on either 3rd-arm path, so ControlKey-carrying spawn sections
  spawned at any hour.  Fixed in ours (see the fix commit); the set
  stays to hold the fix.

  The emu drives the arm with an EMPTY value only: the exe's emitted
  parse loop walks the text ASCENDING from min(len-1,31) with a
  sign-only exit (0x768cd0 mov al,[edx+ebp]; ...; 41 42 79 e8 = inc
  ecx; inc edx; jns 0x768cd0) -- it scans past the NUL for any
  non-empty value and only terminates on len 0 (0x768cce jl), so a
  non-empty set faults the exe machine on unmapped memory instead of
  comparing; the repair (descending text index, ascending bit) is a
  DEVIATION in ours documented in the fix, and this case pins the
  terminating shape: empty value -> SpawnTimeOfDay=0 written
  (0x768ce8) + CheckSpawnTimes=TRUE (0x768ceb) on both sides.

  The 4th-arm CString helpers are stubbed on BOTH sides with the same
  shape (c768d50 precedent): ~CString / TrimLeft / TrimRight /
  MakeLower are recorded no-ops (default ret 0 -- ours' compat
  Release() free()s the header of any non-singleton buffer, a
  bump-allocated blob would crash the CRT; the exe path hits the COW
  release machinery).  The value blob carries nRefs=-1 and
  nDataLength=0 at [ptr-8] (the value the parse's len read and
  ours' GetLength both consume); the op= stays the shared assign_ecx
  deref stub, so [sValue.m_pData] = blob ptr on both sides.

Fixture: zero-filled 0x3C receiver (exe CSpawnList and ours PDB layout
are offset-identical, both 0x3C); ini and name CStrings are dummy
blocks (GetSection/getval arg_masks [0,0]); the sec block carries
m_nCount at CPtrList::m_nCount (exe 0xC, ours from the PDB, row
0x7683E0 proved the two coincide) and mSectionName.m_pData at sec+0x1C
pointing at readable chars nothing derefs.  Four sets: no-main-section
(GetSection -> 0), empty-main-section (count 0), keys-missing
(count 3, the four Get calls fire) and spawn-times-empty (count 3 +
Get rets [0,0,0,val] -- the 4th, control-key Get hits a planted
CMemINIValue whose mValue is an EMPTY CString blob, reaching the
spawn-times arm).
"""

import struct

CASE = {
    'name': 'CSpawnList::CSpawnList',
    'short': 'CSpawnListCtor',
    'exe': 0x768970,
    'ours': ('map', '??0CSpawnList@@QAE@PAVCMemINI@@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawnList',
    'this_size': 0x3C,
    'members': ('mSectionAlias', 'field_20', 'field_24', 'field_28',
                'CheckSpawnTimes', 'SpawnTimeOfDay', 'mInterval',
                'pControlVar'),
    'field_mapped': True,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'getsec_orig': 0x6A0E40,
        'getsec_ours': ('map', '?GetSection@CMemINI@@QAEPAVCMemINISection@@ABVCString@@@Z'),
        'getval_orig': 0x6A1400,
        'getval_ours': ('map', '?Get@CMemINISection@@QAEPAVCMemINIValue@@ABVCString@@@Z'),
        'opass_orig': 0x7FCD07,
        'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'tl_orig': 0x7FAF47,
        'tl_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'tr_orig': 0x7FAEFB,
        'tr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'ml_orig': 0x7FD102,
        'ml_ours': ('map', '?MakeLower@CString@@QAEXXZ'),
    },
}


SETS = {
    'no-main-section':    {'hassec': 0},
    'empty-main-section': {'hassec': 1, 'count': 0},
    'keys-missing':       {'hassec': 1, 'count': 3},
    'spawn-times-empty':  {'hassec': 1, 'count': 3, 'control_hit': 1},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ini = blk_alloc(0x20)
    sec = blk_alloc(0x40)
    name = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pMemINI', ini, 4, 'ref'), ('sSection', name, 4, 'ref')])
    # dummy const CString& name object (m_pData at +0, chars behind)
    m.uc.mem_write(name, struct.pack('<I', name + 4) + b'DRAGONS\0')
    if side == 'orig':
        off_count = 0xC                  # exe CPtrList::m_nCount
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off_count = layout.nested_offset(pdb, 'CPtrList', ('m_nCount',))
        ours_alias_src = layout.nested_offset(pdb, 'CMemINISection',
                                              ('mSectionName',))
        # the exe operator= arg is sec+0x1C; ours must deref the same cell
        assert ours_alias_src == 0x1C, ours_alias_src
        # exe Get returns pValue then does `add eax,0x8` -> &mValue;
        # ours' inline GetValue() must hand out the same address
        assert layout.nested_offset(pdb, 'CMemINIValue', ('mValue',)) == 8
    m.uc.mem_write(sec + off_count, struct.pack('<i', inp.get('count', 0)))
    # sec->mSectionName.m_pData (768970.c:47): planted at the exe offset
    # on both sides -- if ours CMemINISection::mSectionName sat anywhere
    # else the op= deref would read 0 and the state compare would DIFF.
    m.uc.mem_write(sec + 0x1C, struct.pack('<I', sec + 0x30))
    m.uc.mem_write(sec + 0x30, b'GHOULS\0')

    # spawn-times-empty: the 4th Get (ControlKey) hits a planted
    # CMemINIValue (+0 vptr slot nothing reads, +8 mValue CString ->
    # EMPTY blob: nRefs=-1 locked, nDataLength=0 at [ptr-8]) -- exactly
    # the shape the exe's `add eax,0x8` hand-out expects.  The arm reads
    # only the length: a non-empty value is UNDRIVABLE (the exe parse
    # loop is raw bytes 41 42 79 e8 = ascending index, sign-only exit --
    # it runs past the NUL and faults the machine).
    val = 0
    if inp.get('control_hit'):
        val = blk_alloc(0x20)
        base = blk_alloc(0x80)
        m.uc.mem_write(base, struct.pack('<iii', -1, 0, 0x40))
        m.uc.mem_write(val, struct.pack('<I', 0))
        m.uc.mem_write(val + 8, struct.pack('<I', base + 12))

    m.add_stub({'name': 'CMemINI::GetSection', 'kind': 'func',
                'addr': addrs['getsec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': sec if inp['hassec'] else 0}})
    m.add_stub({'name': 'CMemINISection::Get', 'kind': 'func',
                'addr': addrs['getval_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                **({'rets': [0, 0, 0, val]} if val else
                   {'default': {'ret': 0}})})
    m.add_stub({'name': 'CString::op=', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'action': 'assign_ecx', 'deref': True,
                'nargs': 1, 'pop': 4})
    # Spawn-times arm CString helpers (c768d50 doctrine): recorded no-ops
    # on BOTH sides.  ours' real ~CString -> Release() std::free()s the
    # header of any non-singleton buffer, so a planted blob would crash
    # the CRT; Trim/MakeLower real bodies are no-ops at length 0 anyway.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::TrimRight', 'kind': 'code',
                'addr': addrs['tr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::TrimLeft', 'kind': 'code',
                'addr': addrs['tl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::MakeLower', 'kind': 'code',
                'addr': addrs['ml_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m
