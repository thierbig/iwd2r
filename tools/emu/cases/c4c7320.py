"""0x4C7320 CGameJournal::GetEntryText(DWORD nIndex) -> CString (sret).

exe 0x4C7320: chitin chain -> m_nChapter (0x1c6c/0x442), list =
m_aChapters[nChapter] (assert 0x3D3 = 979 if NULL), walk node chain to
the nIndex-th entry (exhausted walk keeps the LAST entry, same as ours),
assert 0x3DC = 988 on the entry pointer, then Fetch(entry->m_strText,
&local) 0x7941D0 and copy-ctor 0x7FC98F(sret, &local); tail dtor
0x7A8E20 + Free 0x7FCC1A, mov eax,esi (sret), ret 8.  Scoped CString
temp ctor 0x7A8BB0 at entry (exe-only artifact; ours' strRes STR_RES
local instead runs its own member ctors: szText CString + cSound
CSound, torn down at exit -- all construction/destruction stubbed
inline_ok on both sides, invisible).

ours (src/CGameJournal.cpp:540) identical shape; ours' codegen
(dis-ours-4C7320.txt): same walk, Fetch via GetTlkTable() call,
copy-ctor ??0CString@@QAE@ABV0@@Z(sret, &strRes.szText), eax = sret,
ret 8.  STR_RES.szText is a CString (src/CStrRes.h), so BOTH sides
return via a CString copy-ctor into the sret -- visible stub on both
sides, receiver = sret compared, source ptr ignored (stack frames).

UB arm documented, no set: empty list (head NULL) reads the
UNINITIALIZED pEntry.  exe artifact: edi = nIndex (deref'd as pointer
if > 0, assert 0x3DC if 0); ours artifact: esi = [ebp-0x7c] = the sret
pointer (deref'd as the entry).  Both are UB reads of an uninitialized
local -- different garbage by codegen accident, not copied; no set
covers this arm.  The assert line itself IS pinned by set3-null-entry
(a real node whose data pointer is NULL -> UTIL_ASSERT(pEntry != NULL)
fires on both sides without touching UB).

Sets:
  set1-mid        : chapter 0, 3 entries (strrefs 0x1001..), nIndex 1
                    -> Fetch sees 0x1002 (arg compared)
  set2-exhausted  : chapter 2, 2 entries, nIndex 9 -> last entry's
                    strref 0x2002 both sides
  set3-null-entry : chapter 5, one node with data == NULL, nIndex 0 ->
                    assert 988 noreturn UtilAssert both sides, expr
                    cstr compared
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_JOURNAL_CHAPTER = 0x442    # CScreenJournal::m_nChapter (ours live)
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>
EXE_FETCH = 0x7941D0           # CTlkTable::Fetch(DWORD, STR_RES&)
EXE_COPY = 0x7FC98F            # CString::CString(const CString&)

SRET = 0x10030000              # parked returned-CString slot (stack region)

SETS = {
    'set1-mid':        dict(chapter=0, refs=[0x1001, 0x1002, 0x1003],
                            index=1),
    'set2-exhausted':  dict(chapter=2, refs=[0x2001, 0x2002], index=9),
    'set3-null-entry': dict(chapter=5, refs=[0x3001], index=0,
                            null_data=True),
}

CASE = {
    'name': 'CGameJournal::GetEntryText',
    'short': 'CGameJournal-GetEntryText',
    'exe': 0x4C7320,
    'ours': ('map', '?GetEntryText@CGameJournal@@QAE?AVCString@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',            # sret on both sides -> STACK*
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
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'copy_orig': EXE_COPY,
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        # exe-only scoped CString temp (docstring)
        'strc': 0x7A8BB0,
        'strd': 0x7A8E20,
        'strf': 0x7FCC1A,
        # ours-only strRes member ctor/dtors (CString szText + CSound
        # cSound); stubbed inline_ok, invisible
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
    rblk = blk_alloc(4)          # sret slot value = parked SRET address
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('sret', rblk, 4, 'val'),
                                    ('nIndex', argcell, 4, 'val')])
    m.set_arg('sret', 0, struct.pack('<I', SRET))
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
    # rest stay empty vptr'd lists (count 0)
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
    # semantic calls, visible on BOTH sides: Fetch(DWORD strref, STR_RES&)
    # (receiver = &chitin->m_tlkTable embedded member -- layout drift exe
    # 0x1ccc vs ours 0x1cc8, masked; strref compared; &local stack ptr
    # ignored) and the return copy-ctor (receiver = sret compared, source
    # &local ignored)
    m.add_stub({'name': 'fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, 0],
                'action': 'free'})
    m.add_stub({'name': 'CString::copy-ctor', 'kind': 'code',
                'addr': addrs['copy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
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
        for nm in ('oct', 'odt', 'soc', 'sod'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m
