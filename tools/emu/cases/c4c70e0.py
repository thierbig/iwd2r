"""0x4C70E0 CGameJournal::RevertEntry(DWORD nIndex).

exe 0x4C70E0: chitin chain -> m_nChapter (0x1c6c/0x442), list =
m_aChapters[nChapter] (assert 0x37A = 890 if NULL), walk the node chain
to the nIndex-th entry (exhausted walk keeps the LAST entry, same as
ours), assert 0x383 = 899 on the entry pointer, then
  if (entry->m_wType (WORD +0xC) != 0)
      if (m_override.Fetch(entry->m_strText (+0), &strRes) 0x7B5690)
          m_override.Remove(entry->m_strText) 0x7B5A00
exit: strRes cSound dtor 0x7A8E20 + szText Free 0x7FCC1A, ret 4.
strRes.szText ([esp+0xC]) is initialized from the shared empty-CString
global 0x8C1758 and its cSound ([esp+0x10]) from ctor 0x7A8BB0 -- all
construction/destruction stubbed inline_ok, invisible.

ours (src/CGameJournal.cpp:481) identical shape; ours' codegen
(dis-ours-4C70E0.txt): same walk, GetTlkTable() real call 0x41AFC3
then receiver [eax+0x82] = m_override (exe embeds it at chitin+0x1D06
-- masked, layout drift), Fetch ??Fetch@CTlkFileOverride@@ / Remove
??Remove@CTlkFileOverride@@ visible on BOTH sides (strref compared),
strRes member ctor/dtors (CString szText + CSound cSound) inline_ok.

UB arm: empty list (head NULL) leaves pEntry untouched.  exe
artifact: edi = the nIndex ARG passed through (0x4c717b) -- a
deterministic arg-as-pointer deref, not an uninitialized read; ours
(pre-2026-12-29) read an uninitialized local [ebp-0x7C].  Only
nIndex 0 is set-representable (both sides then assert 899 -- see
set5-empty-list); nIndex != 0 derefs [nIndex+0xc] on the exe ->
unmapped, stays uncovered.  ours now initializes pEntry = NULL so
no lane reads an uninitialized local.  The assert line itself is
also pinned by set4-null-entry (a real node whose data pointer is
NULL -> UTIL_ASSERT(pEntry != NULL) fires on both sides without
touching UB).

Sets:
  set1-revert     : chapter 2, 2 entries (0x5001, 0x5002), nIndex 1,
                    m_wType 1, Fetch hits -> Fetch sees 0x5002 AND
                    Remove(0x5002) runs
  set2-fetch-miss : chapter 3, one entry 0x5003, m_wType 2, Fetch
                    misses -> Fetch only, Remove NOT called
  set3-wtype-zero : chapter 4, one entry 0x5004, m_wType 0 -> neither
                    Fetch nor Remove called (the gate short-circuits)
  set4-null-entry : chapter 5, one node with data == NULL, nIndex 0 ->
                    assert 899 noreturn UtilAssert both sides, expr
                    cstr compared
  set5-empty-list : chapter 6, NO nodes, nIndex 0 -> exe's exhausted
                    walk passes the ARG through as pEntry (edi =
                    [esp+0x84] = 0 at 0x4c717b) so test edi,edi fails
                    -> assert 899; ours (pEntry = NULL init) asserts
                    899 the same way.  index != 0 on an empty list
                    stays uncovered: exe derefs [nIndex+0xc] (arg as
                    pointer, unmapped) -- UB, unrepresentable.
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_JOURNAL_CHAPTER = 0x442    # CScreenJournal::m_nChapter (ours live)
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>
EXE_FETCH = 0x7B5690           # CTlkFileOverride::Fetch(DWORD, STR_RES&)
EXE_REMOVE = 0x7B5A00          # CTlkFileOverride::Remove(DWORD)

SETS = {
    'set1-revert':     dict(chapter=2, refs=[0x5001, 0x5002], index=1,
                            wtype=1, hit=True),
    'set2-fetch-miss': dict(chapter=3, refs=[0x5003], index=0,
                            wtype=2, hit=False),
    'set3-wtype-zero': dict(chapter=4, refs=[0x5004], index=0,
                            wtype=0, hit=True),
    'set4-null-entry': dict(chapter=5, refs=[0x5005], index=0,
                            null_data=True),
    'set5-empty-list': dict(chapter=6, refs=[], index=0),
}

CASE = {
    'name': 'CGameJournal::RevertEntry',
    'short': 'CGameJournal-RevertEntry',
    'exe': 0x4C70E0,
    'ours': ('map', '?RevertEntry@CGameJournal@@QAEXI@Z'),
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
        'fetch_orig': EXE_FETCH,
        'fetch_ours': ('map',
                       '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'remove_orig': EXE_REMOVE,
        'remove_ours': ('map', '?Remove@CTlkFileOverride@@QAEXI@Z'),
        # exe-only strRes mechanics (docstring): cSound ctor/dtor +
        # szText Free from the shared empty global
        'strc': 0x7A8BB0,
        'strd': 0x7A8E20,
        'strf': 0x7FCC1A,
        # ours-only strRes member ctor/dtors + GetTlkTable call
        # (exe inlines the member offsets); all inline_ok, invisible
        'gtt': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'oct': ('map', '??0CString@@QAE@XZ'),
        'odt': ('map', '??1CString@@QAE@XZ'),
        'soc': ('map', '??0CSound@@QAE@XZ'),
        'sod': ('map', '??1CSound@@UAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('nIndex', argcell, 4, 'val')])
    m.set_arg('nIndex', 0, struct.pack('<I', inp['index']))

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

    # 7 chapter slots; the ACTIVE chapter gets a real node chain, the
    # rest stay empty vptr'd lists (count 0).  Entries carry m_strText
    # at +0 and m_wType (WORD) at +0xC -- the wType gate of this row.
    slots = blk_alloc(7 * 4)
    for i in range(7):
        lst = blk_alloc(0x1C)
        w(lst, struct.pack('<I', vt_list))          # vptr
        if i == inp['chapter']:
            n = len(inp['refs'])
            prev = 0
            for k in range(n - 1, -1, -1):          # build tail -> head
                node = blk_alloc(0xC)
                ent = 0
                if not (inp.get('null_data') and k == 0):
                    ent = blk_alloc(0x10)
                    w(ent + 0x0, struct.pack('<I', inp['refs'][k]))
                    w(ent + 0xC, struct.pack('<H', inp.get('wtype', 1)))
                w(node + 0x0, struct.pack('<I', prev))   # pNext
                w(node + 0x4, struct.pack('<I', 0))      # pPrev
                w(node + 0x8, struct.pack('<I', ent))    # data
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
    # semantic calls, visible on BOTH sides: Fetch(DWORD strref,
    # STR_RES&) -- receiver masked (embedded-member layout drift exe
    # chitin+0x1D06 vs ours tlk+0x82), strref compared, &strRes stack
    # ptr ignored; per-set hit -> Remove must (not) follow.  Remove --
    # receiver masked, strref compared; visible so set1 shows it ran
    # and set2/set3 show it did not.
    m.add_stub({'name': 'fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'default': {'ret': 1 if inp.get('hit') else 0}})
    m.add_stub({'name': 'remove', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'action': 'free'})
    # construction/destruction mechanics: invisible inline_ok stubs
    if side == 'orig':
        for nm, addr in (('strc', addrs['strc']),
                         ('strd', addrs['strd']),
                         ('strf', addrs['strf'])):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tlk = layout.our_offsets(pdb, 'CBaldurChitin')['m_cTlkTable'][0]
        m.add_stub({'name': 'gtt', 'kind': 'code', 'addr': addrs['gtt'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    'default': {'ret': chitin + tlk}, 'inline_ok': True})
        for nm in ('oct', 'odt', 'soc', 'sod'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m
