"""0x7683E0 CSpawnFile::CSpawnFile(CMemINI*) (thiscall, 661B) vs ours.

exe decode (Ghidra 7683E0.c; SEH frame stack-only):
- CPtrList_Construct(10) [0x7FB239] (m_pNodeFree/m_pBlocks = NULL,
  m_nBlockSize = 10) then vptr store [zapped by vptr_norm] then
  CObList_RemoveAll [0x7FB278] (head/tail/count = 0): base-list init.
  Live PDB: ours CSpawnFile is offset-identical to the exe (base
  m_pNodeHead +4 / m_pNodeTail +8 / m_nCount +0xC / m_pNodeFree +0x10 /
  m_pBlocks +0x14 / m_nBlockSize +0x18, sizeof 0x28) and writes the
  same cells with the same values (compat CList ctor + inline
  RemoveAll), so both base callees run for real on both sides.
- mpExitList/mpEnterList (in_ECX[7]/[8] = +0x1C/+0x20) zeroed; the
  UtilAssert arm fires only when pMemINI == NULL -- every set passes a
  non-NULL CMemINI, so the assert stays undriven on both sides.
- GetSection(MainSectionKey) [0x6A0E40]; gate section != 0 &&
  0 < *(section + 0xC): the CALLER derefs the count cell on both
  sides, so the stub returns a planted block whose m_nCount is seeded
  per set.  count == 0 / section == 0 skip the whole body.
- Inside the branch: Section::Get(EventListKey) [0x6A1400] -> NULL in
  every set, so the ParseData/CStringArray/CSpawnList deep arms stay
  undriven here (row 0x768970 owns the CSpawnList ctor depth); the
  mid-branch mpExitList/mpEnterList = NULL re-stores ARE driven (they
  show as the doubled +0x1C/+0x20 writes) and land in the mapped
  members.  Exit/Enter arms: Get(ExitEventKey)/Get(EnterEventKey) ->
  NULL -> no operator_new(0x3c).
- m_bInSpawn (+0x24) = 0.

Deliberate shape splits (not compared, state carries the behavior):
- ours NOTE: Uninline -- GetINIKey is a real out-of-line ours helper
  (?GetINIKey@CSpawnFile@@...) that runs for real and calls the
  stubbed CMemINISection::Get; the exe inlined it (direct Get calls).
  Unstubbed callees are not call-compared; the NULL-key behavior shows
  in final state.
- CString stack temps (exe empty-singleton copies, ours std::string)
  are stack scratch on both sides.

Layout: field_mapped with exe offsets from the src comments and ours
from the live build PDB (they coincide).  pMemINI is a fixture block
('ref' arg), masked at the GetSection stub together with the per-side
CString& key.
"""

from struct import pack

CASE = {
    'name': 'CSpawnFile::CSpawnFile', 'short': 'CSpawnFileCtor',
    'exe': 0x7683E0,
    'ours': ('map', '??0CSpawnFile@@QAE@PAVCMemINI@@@Z'),
    'convention': 'thiscall', 'this_class': 'CSpawnFile',
    'this_size': 0x28,
    'members': ('mpExitList', 'mpEnterList', 'm_bInSpawn'),
    'field_mapped': True, 'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'getsec_orig': 0x6A0E40,
        'getsec_ours': ('map',
                        '?GetSection@CMemINI@@QAEPAVCMemINISection@@'
                        'ABVCString@@@Z'),
        'getval_orig': 0x6A1400,
        'getval_ours': ('map',
                        '?Get@CMemINISection@@QAEPAVCMemINIValue@@'
                        'ABVCString@@@Z'),
    },
}

SETS = {
    # GetSection -> NULL: whole branch skipped (1 GetSection call only).
    'no-main-section':    {'hassec': 0},
    # section m_nCount == 0: caller-side count gate skips the branch.
    'empty-main-section': {'hassec': 1, 'count': 0},
    # count > 0: branch entered, all three Get() -> NULL so the deep
    # parse arms stay out; drives the mid-branch member re-stores and
    # the GetINIKey/Get NULL-key paths on both sides.
    'keys-missing':       {'hassec': 1, 'count': 3},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ini = blk_alloc(0x20)
    sec = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pMemINI', ini, 4, 'ref')])

    if side == 'orig':
        off_count = 0xC                  # CPtrList::m_nCount
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off_count = layout.nested_offset(pdb, 'CPtrList', ('m_nCount',))
    m.uc.mem_write(sec + off_count, pack('<i', inp.get('count', 0)))

    m.add_stub({'name': 'CMemINI::GetSection', 'kind': 'func',
                'addr': addrs['getsec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': sec if inp['hassec'] else 0}})
    m.add_stub({'name': 'CMemINISection::Get', 'kind': 'func',
                'addr': addrs['getval_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    return m
