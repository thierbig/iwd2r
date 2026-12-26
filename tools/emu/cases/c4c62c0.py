"""0x4C62C0 CGameJournal::~CGameJournal -- ClearAllEntries + delete 7 lists.

exe decode (0x4C62C0-0x4C6351): SEH frame (tib dropped), ClearAllEntries
real 0x4C6B40 at 0x4C62E6, loop esi=0..0x1C step 4 over m_pData: NULL ->
UtilAssert(0xF8=248, 0x8AB118, 0x8AB160) 0x780C00 noreturn (0x4C6307);
otherwise virtual delete `push 1; call [vptr+4]` = scalar deleting dtor
of each CTypedPtrList (0x4C631D), then slot = NULL (0x4C6323); tail =
member dtor ~CPtrArray real 0x7FB811: base vptr 0x85FC88 restore
(0x7FB81F), `push [ecx+4]; call operator delete 0x7FC984` (0x7FB828/2C)
-- MFC leaves m_pData/m_nSize/m_nMaxSize stale, only frees the block.
Returns void.

Ours (src/CGameJournal.cpp:95): same shape; lists die through our
scalar deleting dtor ??_E (map-resolved, real code, empty-list
compat RemoveAll) + sized ??3@YAXPAXI@Z.  ONE KNOWN DIVERGENCE, out of
this case's scope by stub design: compat ~CArray is
`~CArray() { RemoveAll(); }` (compat/mfc_array.h:40) which NULLs
m_pData and zeroes m_nSize/m_nMaxSize before freeing, while exe 0x7FB811
frees the block and leaves the fields stale -- dead-object field
residue only, the block is freed either way; recorded in the evidence,
no code change (compat/ frozen this task).

Fixture: journal 0x18 with m_pData -> 7 zeroed 0x1C list blocks, each
+v0 = its class vtable (exe 0x84C4E8 ctor-written value; ours via map
??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@@@6B@) so the
virtual delete dispatches to the REAL deleting dtor on both sides;
blocks deterministic (BLK_PTR reset, same order both sides).  set2
nulls slot 3 -> the 0xF8 assert fires on both sides (expr cstr
`m_aChapters[i] != NULL` compared by content, c4c6b40 rule).  vptr_norm
zaps the vptr stores the dtors make (exe base-restore + per-list base
vptrs; ours equivalent) -- fixture pre-writes are not run-writes.
Deletes stubbed 'free' inline_ok (c4297c0 rule: exe 1-arg 0x7FC984 vs
ours sized/unsized/vector variants -- dead blocks drop from compare on
both sides equally).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameJournal::~CGameJournal',
    'short': 'CGameJournal-dtor',
    'exe': 0x4C62C0,
    'ours': ('map', '??1CGameJournal@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,          # c4c6b40 for this class (exe 0x14, ours 0x18)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'ua': 0x780C00,         # CUtil::UtilAssert
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'vt': 0x84C4E8,         # CTypedPtrList<CPtrList,CGameJournalEntry*> vtable
        'vt_ours': ('map',
                    '??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@@@6B@'),
        'del': 0x7FC984,        # scalar operator delete
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'del1_ours': ('map', '??3@YAXPAX@Z'),
    },
}

EXE_PD_OFF = 0x4

SETS = {
    'set1-empty7': dict(null_at=None),
    'set2-null3':  dict(null_at=3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if side == 'orig':
        off_pd = EXE_PD_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array

    slots = blk_alloc(7 * 4)
    for i in range(7):
        if inp['null_at'] == i:
            continue
        lst = blk_alloc(0x1C)
        # vptr so the loop's `call [edx+4]` dispatches to the REAL
        # scalar deleting dtor in each side's own image; rest = empty
        m.uc.mem_write(lst, struct.pack('<I', a('vt')))
        m.uc.mem_write(slots + i * 4, struct.pack('<I', lst))
    m.uc.mem_write(this + off_pd, struct.pack('<I', slots))

    # UtilAssert 0xF8 arm (set2): line/file dropped, expr compared
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': a('ua'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True,
                'default': {'ret': 0}})
    # deletes: freed blocks drop from the compare on both sides
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    if side != 'orig':
        m.add_stub({'name': 'operator delete1', 'kind': 'code',
                    'addr': a('del1'), 'conv': 'cdecl', 'nargs': 1,
                    'pop': 0, 'action': 'free', 'inline_ok': True})
    return m
