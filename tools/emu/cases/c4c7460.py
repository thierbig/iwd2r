"""0x4C7460 CGameJournal::GetEntryType(DWORD nIndex) -> WORD.

exe 0x4C7460 (returns AX = m_wType):
    nChapter  = [g_pBaldurChitin]->m_pEngineJournal->m_nChapter
                (exe 0x1C6C / 0x442; ours via live layout, known +2 drift)
    list      = m_aChapters[nChapter]                    ; assert 0x3F9 (1017) if NULL
    edi       = walk node->data from m_pNodeHead until counter==nIndex
                (exhausted walk keeps the LAST entry: same result as ours,
                which leaves pEntry = last GetNext)
    assert 0x402 (1026) if edi==0, then return [edi+0xC] word.

Fixture: chitin global + engine-journal block planted per side
(c4282c0 shape); 7 chapter slots (c4c6ba0 off_pd shape, live ours
layout); ACTIVE chapter's list carries a real node chain -- node shape
{pNext +0, pPrev +4, data +8} identical both sides (exe listing; ours
compat/mfc_list.h CNode field order, protected nested template so not in
the pdb -- c46d7e0 precedent).  Entries are plain CGameJournalEntry
blobs, m_wType at +0xC both sides (src/CGameJournal.h annotated layout,
no vptr).

exe-only: a scoped CString temp pair (ctor 0x7A8BB0, dtor 0x7A8E20,
Free 0x7FCC1A -- shared-empty global 0x8C1758) wrapped around the walk.
Ours has no such local (compat source has none), so the trio is stubbed
inline_ok on the exe side only: invisible to the compared call stream,
stack scratch is not compared.  No observable state either way (shared
empty string, alloc+free of nothing).

Sets:
  set1-mid       : chapter 0, 3 entries, nIndex 1 -> middle type (0x22)
  set2-exhausted : chapter 2, 2 entries, nIndex 9 -> BOTH sides return
                   the last entry's type (0x55): exe keeps the final
                   node's data, ours' pEntry holds the final GetNext
  set3-empty0    : chapter 5, 0 entries, nIndex 0 -> head NULL; exe
                   edi = nIndex = 0 -> assert 0x402 fires; ours pEntry
                   NULL -> assert fires; noreturn UtilAssert both sides,
                   expr cstr compared.
  (empty list with nIndex > 0 is exe UB -- edi = nIndex is deref'd as a
  pointer; ours asserts instead.  Not emulatable: exe side faults, so
  documented in evidence/4C7460.md, no set.)
"""

import struct

EXE_PD_OFF = 0x4              # exe m_aChapters: m_pData at this+4
EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_JOURNAL_CHAPTER = 0x442    # CScreenJournal::m_nChapter (ours 0x440)
EXE_VT_LIST = 0x84C4E8         # CTypedPtrList<CPtrList, CGameJournalEntry*>

SETS = {
    'set1-mid':       dict(chapter=0, types=[0x11, 0x22, 0x33], index=1),
    'set2-exhausted': dict(chapter=2, types=[0x44, 0x55], index=9),
    'set3-empty0':    dict(chapter=5, types=[], index=0),
}

CASE = {
    'name': 'CGameJournal::GetEntryType',
    'short': 'CGameJournal-GetEntryType',
    'exe': 0x4C7460,
    'ours': ('map', '?GetEntryType@CGameJournal@@QAEGI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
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
        # exe-only scoped CString temp (docstring): no ours counterpart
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
    # rest stay empty vptr'd lists (count 0)
    slots = blk_alloc(7 * 4)
    for i in range(7):
        lst = blk_alloc(0x1C)
        w(lst, struct.pack('<I', vt_list))          # vptr
        if i == inp['chapter']:
            n = len(inp['types'])
            prev = 0
            for k in range(n - 1, -1, -1):          # build tail -> head
                node = blk_alloc(0xC)
                ent = blk_alloc(0x10)
                w(ent + 0xC, struct.pack('<H', inp['types'][k]))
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
    # exe-only CString trio: inline_ok no-ops (retval 0, no bookkeeping)
    if side == 'orig':
        for nm, addr in (('strc', addrs['strc']),
                         ('strd', addrs['strd']),
                         ('strf', addrs['strf'])):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addr,
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m
