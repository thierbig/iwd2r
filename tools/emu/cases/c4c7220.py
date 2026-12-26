"""0x4C7220 CGameJournal::SetQuestDone(STRREF strRef) -> void.

exe 0x4C7220: chitin chain -> m_nChapter (0x1c6c/0x442, no clamp), list =
m_aChapters[nChapter] (assert 0x3A8 = 936 if NULL), then a VALUE walk:
entry = node data, break when entry->m_strText (+0) == strRef ([esp+0x80]
arg) -- no index, walk-exhausted KEEPS THE LAST entry (same shape as
ours).  assert 0x3B1 = 945 on the entry pointer, then the only effect:
`cmp word ptr [entry+0xC],1 / mov word ptr [entry+0xC],si` (si = 2) --
m_wType == 1 -> m_wType = 2.  strRes mechanics (szText from shared empty
global 0x8C1758, cSound ctor 0x7A8BB0 / dtor 0x7A8E20 + Free 0x7FCC1A)
present but UNUSED -- inline_ok, invisible.  ret 4, no return value.

ours (src/CGameJournal.cpp:513) identical shape; ours has NO strRes at
all (no ctor/dtor/GetTlkTable calls) so the exe-side strRes mechanics
are one-sided inline_ok.  The ONLY semantic observable is the m_wType
store into the entry fixture -- compared per byte by state_diff.

UB arm documented, no set: empty list (head NULL) -- exe loads
ecx = [esp+0x80] (the strRef ARG as the entry pointer, 0x4C72B5), ours
leaves pEntry uninitialized.  Same family as 0x4C7320/0x4C70E0/0x4C6970.
A data-NULL node also cannot pin assert 945: exe derefs entry->m_strText
(cmp [ecx],edx) BEFORE the entry NULL check, so it faults in-walk
instead of asserting (ours walks with GetNext and compares after, also
faulting on the same fixture) -- documented, no set.

Sets:
  set1-hit-break    : chapter 2, 3 entries [(0x5001,w1),(0x5002,w1),
                      (0x5003,w1)], strRef 0x5002 -> middle entry
                      1 -> 2 AND the outer two STAY 1 (state pins both
                      the break-on-match and the m_wType gate)
  set2-keep-last    : chapter 3, one entry (0x5004,w1), strRef 0x5FFF
                      matches nothing -> walk exhausts, LAST entry still
                      1 -> 2 (exhausted-walk-keeps-last pinned)
  set3-gate-not-one : chapter 4, one entry (0x5005,w2) == strRef ->
                      m_wType != 1 -> NO store, state unchanged
  set4-null-list    : chapter 5, active chapter SLOT left NULL
                      (m_aChapters[5] == NULL) -> assert 936 noreturn
                      UtilAssert both sides, expr cstr compared

Second UB arm, no set: active slot non-NULL but list EMPTY (head NULL,
count 0) -- both sides load the strRef ARG as the entry pointer (exe
ecx = [esp+0x80] at 0x4C72B5, ours eax = [ebp+8] at 0x594E47) and fault
dereffing [strRef+0xC] -- the artifacts MATCH (same value) but the run
dies as READ_UNMAPPED on both sides, so no EQUAL set is possible.
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_JOURNAL_CHAPTER = 0x442    # CScreenJournal::m_nChapter (ours live)
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>

SETS = {
    'set1-hit-break':    dict(chapter=2, strref=0x5002,
                              entries=[(0x5001, 1), (0x5002, 1),
                                       (0x5003, 1)]),
    'set2-keep-last':    dict(chapter=3, strref=0x5FFF,
                              entries=[(0x5004, 1)]),
    'set3-gate-not-one': dict(chapter=4, strref=0x5005,
                              entries=[(0x5005, 2)]),
    'set4-null-list':    dict(chapter=5, strref=0x5006,
                              entries=[(0x5006, 1)], null_list=True),
}

CASE = {
    'name': 'CGameJournal::SetQuestDone',
    'short': 'CGameJournal-SetQuestDone',
    'exe': 0x4C7220,
    'ours': ('map', '?SetQuestDone@CGameJournal@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': EXE_VT_LIST,
        'vt_ours': ('map',
                    '??_7?$CTypedPtrList@VCPtrList@@PAVCGameJournalEntry@@'
                    '@@6B@'),
        # exe-only strRes mechanics (docstring): unused, inline_ok
        'strc': 0x7A8BB0,
        'strd': 0x7A8E20,
        'strf': 0x7FCC1A,
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('strRef', argcell, 4, 'val')])
    m.set_arg('strRef', 0, struct.pack('<I', inp['strref']))

    if side == 'orig':
        off_pd = EXE_PD_OFF
        a_journal = EXE_ENGINE_JOURNAL
        j_chapter = EXE_JOURNAL_CHAPTER
        vt_list = addrs['vt_orig']
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array
        a_journal = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineJournal'][0]
        j_chapter = layout.our_offsets(pdb, 'CScreenJournal')['m_nChapter'][0]
        vt_list = addrs['vt_ours']

    # chitin global -> chitin block -> engine journal -> m_nChapter
    chitin = blk_alloc(0x1C70)
    j_obj = blk_alloc(0x450)
    w = m.uc.mem_write
    w(addrs['chitin_' + side], struct.pack('<I', chitin))
    w(chitin + a_journal, struct.pack('<I', j_obj))
    w(j_obj + j_chapter, struct.pack('<i', inp['chapter']))

    # 7 chapter slots; the ACTIVE chapter gets the node chain (set4
    # leaves the SLOT itself NULL -> assert 936).  Entries carry
    # m_strText at +0 and m_wType (WORD) at +0xC -- the m_wType store is
    # the semantic observable and is compared by state_diff.
    slots = blk_alloc(7 * 4)
    for i in range(7):
        if i == inp['chapter'] and inp.get('null_list'):
            w(slots + i * 4, struct.pack('<I', 0))   # NULL slot -> 936
            continue
        lst = blk_alloc(0x1C)
        w(lst, struct.pack('<I', vt_list))          # vptr
        if i == inp['chapter']:
            n = len(inp['entries'])
            prev = 0
            for k in range(n - 1, -1, -1):          # build tail -> head
                node = blk_alloc(0xC)
                ent = blk_alloc(0x10)
                ref, wt = inp['entries'][k]
                w(ent + 0x0, struct.pack('<I', ref))       # m_strText
                w(ent + 0x4, struct.pack('<I', 0))         # m_nTime
                w(ent + 0x8, struct.pack('<I', 0))         # m_dwFlags
                w(ent + 0xC, struct.pack('<H', wt))        # m_wType
                w(ent + 0xE, struct.pack('<H', 0))         # m_bCharacter
                w(node + 0x0, struct.pack('<I', prev))     # pNext
                w(node + 0x4, struct.pack('<I', 0))        # pPrev
                w(node + 0x8, struct.pack('<I', ent))      # data
                prev = node
            w(lst + 0x4, struct.pack('<I', prev))        # m_pNodeHead
            w(lst + 0x8, struct.pack('<I', prev))        # m_pNodeTail
            w(lst + 0xC, struct.pack('<i', n))           # m_nCount
        w(slots + i * 4, struct.pack('<I', lst))
    w(this + off_pd, struct.pack('<I', slots))

    # UtilAssert noreturn tripwire; expr cstr (arg 2) compared by content
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})
    # exe-only construction/destruction mechanics: unused strRes,
    # invisible inline_ok stubs (ours has none of these calls)
    if side == 'orig':
        for nm, addr in (('strc', addrs['strc']),
                         ('strd', addrs['strd']),
                         ('strf', addrs['strf'])):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m
