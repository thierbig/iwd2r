"""0x4C6970 CGameJournal::IsEntryChanged(DWORD nIndex) -> BOOL.

exe 0x4C6970: chitin chain -> m_nChapter (0x1c6c/0x442), list =
m_aChapters[nChapter] (assert 0x220 = 544 if NULL), walk the node chain
to the nIndex-th entry (exhausted walk keeps the LAST entry, same as
ours), assert 0x229 = 553 on the entry pointer, then load entry->m_strText
(+0) and return CTlkFileOverride::Fetch(m_strText, &strRes) 0x7B5690
(and eax,0xff).  strRes mechanics identical to RevertEntry/GetEntryText:
szText from shared empty global 0x8C1758, cSound ctor 0x7A8BB0 / dtor
0x7A8E20 + Free 0x7FCC1A -- all inline_ok, invisible.

ours (src/CGameJournal.cpp:262) identical shape; ours' codegen
(dis-ours-4C6970.txt): GetTlkTable() real call 0x41AFC3 once, Fetch
??Fetch@CTlkFileOverride@@ 0x40DE27 visible BOTH sides, strRes member
ctor/dtors inline_ok, ret 4.

UB arm documented, no set: empty list (head NULL) reads the
UNINITIALIZED pEntry -- exe artifact edi = [esp+0x84] (nIndex as the
entry pointer, 0x4C6A0B), ours artifact esi garbage.  Same family as
0x4C7320/0x4C70E0; the assert line itself IS pinned by
set3-null-entry.

Sets:
  set1-hit        : chapter 2, 2 entries (0x5001, 0x5002), nIndex 1,
                    Fetch returns TRUE -> function returns 1, Fetch
                    sees 0x5002 (arg compared)
  set2-miss       : chapter 3, one entry 0x5003, nIndex 0, Fetch
                    returns FALSE -> function returns 0
  set3-null-entry : chapter 5, one node with data == NULL, nIndex 0 ->
                    assert 553 noreturn UtilAssert both sides, expr
                    cstr compared
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_JOURNAL_CHAPTER = 0x442    # CScreenJournal::m_nChapter (ours live)
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>
EXE_FETCH = 0x7B5690           # CTlkFileOverride::Fetch(DWORD, STR_RES&)

SETS = {
    'set1-hit':        dict(chapter=2, refs=[0x5001, 0x5002], index=1,
                            hit=True),
    'set2-miss':       dict(chapter=3, refs=[0x5003], index=0,
                            hit=False),
    'set3-null-entry': dict(chapter=5, refs=[0x5004], index=0,
                            null_data=True),
}

CASE = {
    'name': 'CGameJournal::IsEntryChanged',
    'short': 'CGameJournal-IsEntryChanged',
    'exe': 0x4C6970,
    'ours': ('map', '?IsEntryChanged@CGameJournal@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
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
        # exe-only strRes mechanics (docstring)
        'strc': 0x7A8BB0,
        'strd': 0x7A8E20,
        'strf': 0x7FCC1A,
        # ours-only strRes member ctor/dtors + GetTlkTable call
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
    # at +0 (the only entry field this function reads besides the
    # pointer itself).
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
    # the semantic call, visible on BOTH sides: Fetch(DWORD strref,
    # STR_RES&) -- receiver masked (embedded-member layout drift exe
    # chitin+0x1D06 vs ours tlk+0x82), strref compared, &strRes stack
    # ptr ignored; per-set default ret IS the function return (exe
    # and eax,0xff -> eax; ours direct) so it is compared too
    m.add_stub({'name': 'fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'default': {'ret': 1 if inp.get('hit') else 0}})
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
