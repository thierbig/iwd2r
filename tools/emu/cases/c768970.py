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

  UNDRIVEN ARMS (Get stub rets 0 on both sides, both sides skip them
  identically through their gates): the alias-list ParseData + CSpawn
  ctor/AddTail loop (768970.c:53-86), the interval ToNumberWrapper/
  atoi arm (768970.c:88-96, driven-side plumbing would need real
  CString returns from the Get stub -- out of scope here), the control
  CSpawnVar new arm (768970.c:98-129) and the spawn-times bit-parse
  (768970.c:131-155).  Their gate structure is what this case proves:
  Get fires 4x in the same order and every guarded store keeps its
  init value on both sides.  The mInterval < 15 clamp (768970.c:96
  region / ours Spawn.cpp:450) is driven only in its not-taken form:
  mInterval stays INT_MAX through it on both sides.

Fixture: zero-filled 0x3C receiver (exe CSpawnList and ours PDB layout
are offset-identical, both 0x3C); ini and name CStrings are dummy
blocks (GetSection/getval arg_masks [0,0]); the sec block carries
m_nCount at CPtrList::m_nCount (exe 0xC, ours from the PDB, row
0x7683E0 proved the two coincide) and mSectionName.m_pData at sec+0x1C
pointing at readable chars nothing derefs.  Three sets: no-main-section
(GetSection -> 0), empty-main-section (count 0), keys-missing
(count 3, the four Get calls fire).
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
    },
}


SETS = {
    'no-main-section':    {'hassec': 0},
    'empty-main-section': {'hassec': 1, 'count': 0},
    'keys-missing':       {'hassec': 1, 'count': 3},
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
    m.uc.mem_write(sec + off_count, struct.pack('<i', inp.get('count', 0)))
    # sec->mSectionName.m_pData (768970.c:47): planted at the exe offset
    # on both sides -- if ours CMemINISection::mSectionName sat anywhere
    # else the op= deref would read 0 and the state compare would DIFF.
    m.uc.mem_write(sec + 0x1C, struct.pack('<I', sec + 0x30))
    m.uc.mem_write(sec + 0x30, b'GHOULS\0')

    m.add_stub({'name': 'CMemINI::GetSection', 'kind': 'func',
                'addr': addrs['getsec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': sec if inp['hassec'] else 0}})
    m.add_stub({'name': 'CMemINISection::Get', 'kind': 'func',
                'addr': addrs['getval_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::op=', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'action': 'assign_ecx', 'deref': True,
                'nargs': 1, 'pop': 4})
    return m
