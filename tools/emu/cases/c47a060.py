"""CGameArea::sub_47A060 (exe 0x47A060) vs ours -- dump INIFile 'locals'
section into GLOBAL CVariables.

exe decode (0x47A060..0x47A137, no args, void; SEH frame fs:[0] swaps at
0x47a06e/0x47a12d, outside the kept-write windows):
- 0x47a085 CString("locals") temp via 0x7fcc88 (thiscall ctor taking the
  0x8a8578 literal).
- 0x47a09d call 0x6a0e40 CMemINI::GetSection(const CString&) with
  ecx = this+0xAEE (INIFile) and the temp pushed; result -> esi
  (0x47a0a6 mov esi,eax); temp dtor 0x7fcc1a at 0x47a0b0.
- 0x47a0b5 test esi,esi / 0x47a0be cmp [esi+0xC],0 (m_nCount) jle /
  0x47a0c0..0x47a0c5 mov eax,[esi+4] (m_pNodeHead) test je: three
  early-out gates, all present in ours (GetSection NULL, GetCount()
  <= 0, GetHeadPosition() NULL).
- Walk from 0x47a0c8: esi = node->data (+8, the CMemINIValue*),
  ebx = node->pNext (+0); NULL-data gate 0x47a0d1; CString("GLOBAL")
  temp 0x47a0dc; 0x47a0f4 call 0x4686c0 CGameAIBase::GetGlobalVariable
  (cdecl: push 0; push &value->mName [esi+4]; push &"GLOBAL" temp;
  add esp,0xC) -> edi; NULL gate 0x47a111; 0x47a117 push value->mValue
  ([esi+8]) / call 0x7e7b8e (exe's atoi) -> eax; 0x47a11f
  mov [edi+0x28],eax (CVariable::m_intValue); loop 0x47a122
  test ebx / jne 0x47a0c8; bare ret 0x47a137.

Ours (src/CGameArea.cpp sub_47A060) expresses the same shape; the list
walk is header-inline on both sides (compat/mfc_list.h GetHeadPosition/
GetNext, exe node layout pNext+0/prev+4/data+8), CString is a
{char*} wrapper on both sides, and CVariable::m_intValue == 0x28 is
pinned by the static_assert in src/CVariableHash.h.

Stub plan: the three content callees are twin-stubbed with all args
masked (every argument is an address into that side's own stack/rdata,
so nothing inside them can compare) and per-set returns:
- CString ctor/dtor (exe 0x7fcc88/0x7fcc1a; ours map
  ??0/??1CString@@...) -- call RECORDS only (2 ctor + 2 dtor per walk
  iteration), content never observed; inline_ok off so the counts
  compare.  If ours' build inlines the compat ctor the record flips
  single-side and the stub goes inline_ok on both sides (safe: the
  temps are stack scratch).
- CMemINI::GetSection (exe 0x6A0E40; ours map ?GetSection@CMemINI@@...)
  returns the planted section block or NULL per set.
- CGameAIBase::GetGlobalVariable (exe 0x4686C0; ours map ...@@SAPAV...)
  returns the planted CVariable block or NULL per set.
- atoi (exe 0x7E7B8E; ours ('import','atoi')) returns the per-set int.

Planted image: section block (head +0x4, count +0xC), CNode chain
(next +0 / prev +4 / data +8 -- identical fixture literals both sides,
layout per compat/mfc_list.h), CMemINIValue blocks (mName +4, mValue
+8, each a CString whose m_pchData aims at a small char buffer), and a
CVariable scratch slot INSIDE the this window at 0xB20 (fixture scratch
beyond either side's used interior -- c470d80 precedent) so the
mov [edi+0x28],eax store lands in the compared this block; it starts
0x5A5A5A5A so a stored 0 (or no store) is distinguishable.  Ours-side
member offsets come from the build PDB via layout.nested_offset
(INIFile, section head/count via CPtrList, mName/mValue, m_intValue).
"""

from struct import pack

CASE = {
    'name': 'CGameArea::sub_47A060',
    'short': 'c47a060',
    'exe': 0x47A060,
    'ours': 'CGameArea::sub_47A060',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB60,    # covers INIFile 0xAEE.. and the CVariable scratch slot 0xB20..0xB4C
    'members': (),
    'field_mapped': False,
    'extra': {
        'ctor_orig': 0x7FCC88,
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'getsec_orig': 0x6A0E40,
        'getsec_ours': ('map',
                        '?GetSection@CMemINI@@QAEPAVCMemINISection@@ABVCString@@@Z'),
        'ggv_orig': 0x4686C0,
        'ggv_ours': ('map',
                     '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@'
                     'ABVCString@@0H@Z'),
        'atoi_orig': 0x7E7B8E,
        'atoi_ours': ('map', '?iwd2r_atol@@YAHPBD@Z'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

# exe listing literals (0x47a09d / 0x47a0be / 0x47a0c0 / 0x47a11f);
# node/value CString +0 fields are compat-fixed {char*} heads.  Ours
# resolves every real member from the build PDB.
_EXE_OFFS = {
    'ini': 0xAEE,     # CGameArea::INIFile
    'head': 0x4,      # CPtrList::m_pNodeHead
    'count': 0xC,     # CPtrList::m_nCount
    'nnext': 0x0,     # CNode::pNext   (fixture node buffers,
    'nprev': 0x4,     # CNode::pPrev    compat-verified layout both
    'ndata': 0x8,     # CNode::data     sides)
    'vname': 0x4,     # CMemINIValue::mName
    'vvalue': 0x8,    # CMemINIValue::mValue
    'int': 0x28,      # CVariable::m_intValue
}

_VAR_OFF = 0xB20        # scratch CVariable slot inside the this window
_VAR_INIT = 0x5A5A5A5A

_SETS_BASE = {
    'hassec': 1,   # GetSection returns the planted section (else NULL)
    'count': 1,    # section m_nCount
    'head': 1,     # section m_pNodeHead -> node1 (else NULL)
    'hasvar': 1,   # GetGlobalVariable returns the CVariable (else NULL)
    'atoi': 42,    # atoi stub return
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'ini': layout.nested_offset(pdb, 'CGameArea', ('INIFile',)),
            'head': layout.nested_offset(pdb, 'CPtrList', ('m_pNodeHead',)),
            'count': layout.nested_offset(pdb, 'CPtrList', ('m_nCount',)),
            'vname': layout.nested_offset(pdb, 'CMemINIValue', ('mName',)),
            'vvalue': layout.nested_offset(pdb, 'CMemINIValue', ('mValue',)),
            'int': layout.nested_offset(pdb, 'CVariable', ('m_intValue',)),
            # fixture node buffers -- compat CNode layout (pNext +0 /
            # pPrev +4 / data +8, mfc_list.h), identical on both sides
            'nnext': _EXE_OFFS['nnext'],
            'nprev': _EXE_OFFS['nprev'],
            'ndata': _EXE_OFFS['ndata'],
        }
        assert off['int'] == _EXE_OFFS['int'], hex(off['int'])
    else:
        off = dict(_EXE_OFFS)
    assert off['ini'] + 4 <= CASE['this_size']
    assert _VAR_OFF + off['int'] + 4 <= CASE['this_size']
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # section block + node chain + CMemINIValue blocks
    sec = blk_alloc(0x20)
    node1 = blk_alloc(0x10)
    node2 = blk_alloc(0x10)
    val1 = blk_alloc(0x10)
    val2 = blk_alloc(0x10)
    nb1 = blk_alloc(8)
    vb1 = blk_alloc(8)
    nb2 = blk_alloc(8)
    vb2 = blk_alloc(8)
    for buf, text in ((nb1, b'NAME1'), (vb1, b'VAL1'),
                      (nb2, b'NAME2'), (vb2, b'VAL2')):
        m.uc.mem_write(buf, text + b'\0')

    n = inp['count']
    m.uc.mem_write(sec + off['head'],
                   pack('<I', node1 if inp['head'] else 0))
    m.uc.mem_write(sec + off['count'], pack('<i', n))
    m.uc.mem_write(node1 + off['nnext'],
                   pack('<I', node2 if n >= 2 else 0))
    m.uc.mem_write(node1 + off['nprev'], pack('<I', 0))
    m.uc.mem_write(node1 + off['ndata'],
                   pack('<I', 0 if inp.get('ndata-null') else val1))
    m.uc.mem_write(node2 + off['nnext'], pack('<I', 0))
    m.uc.mem_write(node2 + off['nprev'], pack('<I', node1))
    m.uc.mem_write(node2 + off['ndata'], pack('<I', val2))
    for val, namebuf, valbuf in ((val1, nb1, vb1), (val2, nb2, vb2)):
        m.uc.mem_write(val + 0, pack('<I', 1))    # vptr (unused: stubbed)
        m.uc.mem_write(val + off['vname'], pack('<I', namebuf))
        m.uc.mem_write(val + off['vvalue'], pack('<I', valbuf))

    # CVariable scratch slot inside the this window (kept-write
    # compared); the exe store is var+0x28 = m_intValue.
    var = this + _VAR_OFF
    m.set_this(_VAR_OFF, pack('<I', _VAR_INIT))

    m.add_stub({
        'name': 'CString::CString(char const*)',
        'kind': 'func', 'addr': addrs['ctor_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'arg_masks': [0, 0], 'ret': 0,
    })
    m.add_stub({
        'name': 'CString::~CString',
        'kind': 'func', 'addr': addrs['dtor_' + side],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'arg_masks': [0], 'ret': 0,
    })
    m.add_stub({
        'name': 'CMemINI::GetSection',
        'kind': 'func', 'addr': addrs['getsec_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        # this (= INIFile) and the temp CString& are per-side -> masked
        'arg_masks': [0, 0],
        'ret': sec if inp['hassec'] else 0,
    })
    m.add_stub({
        'name': 'CGameAIBase::GetGlobalVariable',
        'kind': 'func', 'addr': addrs['ggv_' + side],
        'conv': 'cdecl', 'nargs': 3, 'pop': 0xC,
        # scope temp, &mName and the 0 sentinel are per-side -> masked
        'arg_masks': [0, 0, 0],
        'ret': var if inp['hasvar'] else 0,
    })
    m.add_stub({
        'name': 'atoi',
        'kind': 'func', 'addr': addrs['atoi_' + side],
        'conv': 'cdecl', 'nargs': 1, 'pop': 4,
        'arg_masks': [0],
        'ret': inp['atoi'],
    })
    return m


SETS = {
    # one node, atoi 42 -> m_intValue = 42 (0x5A5A5A5A overwritten).
    # stub counts: ctor 2, dtor 2, GetSection 1, GGV 1, atoi 1.
    'one-var': dict(_SETS_BASE),
    # two-node chain, atoi -5 -> stored twice as 0xFFFFFFFB.
    'two-vars': {**_SETS_BASE, 'count': 2, 'atoi': -5},
    # GetSection NULL -> 0x47a0b5 gate: ctor 1 + dtor 1 only.
    'no-section': {**_SETS_BASE, 'hassec': 0},
    # section count 0 -> 0x47a0be jle: ctor/dtor/GetSection only.
    'empty-section': {**_SETS_BASE, 'count': 0},
    # head NULL -> 0x47a0c5 je: same shape as empty-section.
    'null-head': {**_SETS_BASE, 'head': 0},
    # node data NULL -> 0x47a0d1 gate skips the iteration: no GGV/atoi.
    'null-value': {**_SETS_BASE, 'ndata-null': 1},
    # GetGlobalVariable NULL -> 0x47a111 gate: no store, no atoi.
    'no-variable': {**_SETS_BASE, 'hasvar': 0},
    # atoi 0 -> m_intValue = 0 (proves the store happened: the slot
    # starts 0x5A5A5A5A).
    'atoi-zero': {**_SETS_BASE, 'atoi': 0},
}
