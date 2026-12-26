"""0x4C66F0 CGameJournal::InsertEntryAfter -- 9 sets, trace.

ours: ?InsertEntryAfter@CGameJournal@@QAEHVCString@@IHHEG@Z
      (BOOL InsertEntryAfter(CString szText, UINT nIndex, UCHAR nChapter,
                             UCHAR nTime, WORD nCharacter, WORD nType))
Fix first: ours repeated GetSessionOpen() in the FeedBack gate (always
true) and passed FALSE where the exe pushes 1 (0x4C68D4); fixed in
src/CGameJournal.cpp to `!GetSessionOpen() || GetSessionHosting()` and
TRUE (commit with the case).

exe lane (session CLOSED -- the open/announce/send path is MP-only and
not compared):
  SEH head; CString len = [esp+0x24] data ptr, [eax-8] length;
  0x4C6722 GetLength: len==0 -> dtor 0x7FCC1A + return FALSE;
  slot = m_aChapters[nChapter] ([this+4]+nChapter*4);
  0x4C67FA assert slot!=NULL: push 0/0x8AB178/0x8AB118/0x1CE(462)
  cdecl 0x780C00 CUtil::UtilAssert noreturn (line+file masked, expr
  cstr compared -- c4c8a60 precedent);
  0x4C6802 walk is MATCH-COUNTED (MFC inline): ecx=0; per node:
  test esi,esi -> 0x4C6828 AddTail arm; cmp ecx,edi (cnt==nIndex) at
  0x4C6811 BEFORE the match test byte [eax+0xE],dl at 0x4C681C
  (nCharacter against CGameJournalEntry::m_bCharacter at 0xE both
  sides); inc ecx at 0x4C6821 only on match; exhaust (esi=0) ->
  AddTail 0x7FBE4E; stop -> esi=pos = the node AFTER the nIndex-th
  match -> InsertAfter 0x7FB3A6. ours src/CGameJournal.cpp implements
  the same counted loop (while (pos && cnt != nIndex) { test; ++cnt;
  GetNext; }) -- no filter-vs-index deviation;
  0x4C6828 entry build: tlk 0x7B5B10 CTlkFileOverride::Add(&CString)
  -> STRREF; push 0x10 + new 0x7FC95B; entry ctor INLINED in exe
  ([e]=strref, [e+4]=nTime, [e+0xC]=wType, [e+0xE]=0xFF, then
  nCharacter; +8 never written) -- ours runs its real out-of-line
  3-arg ctor (4 plain stores, same fields) on the same planted block;
  0x4C6864 InsertAfter/AddTail arms;
  0x4C68A6 FeedBack gate: gctl 0x5C1090 GetCharactersControlled,
  test bl,al; session-closed OR hosting -> 0x5C2630 CInfGame::FeedBack
  (wType, 0, TRUE) -- post-fix ours arg3 = 1 pins the fix;
  0x4C68DE UpdateTextDisplay gate ([chitin+0x1032]==1) skipped closed;
  epilogue param dtor 0x7FCC1A, returns TRUE.

Zero sets: all-or-nothing insert semantics (nIndex beyond match count
exhausts to AddTail), empty list -> AddTail, NULL slot -> UtilAssert
noreturn, empty CString -> early FALSE. Filter: entries whose
m_bCharacter != nCharacter are skipped by the walk (dl test).

Fixture: tlk+new stubs inline_ok (ours calls operator new BEFORE the
tlk arg eval, exe after -- arg-eval order absorbed). The list helpers
are stubbed BOTH sides with state-driven actions (rec=None ->
filtered): exe 0x7FB3A6/0x7FBE4E are out-of-line MFC helpers; ours
pairs compat CList<PAX,PAX>::InsertAfter / CPtrList::AddTail (same
link/count semantics; callee-spelling waiver family Task 213/220).
The node alloc parks on the dropped stack lane: ours' inline node
new returns rets[1]=NODE_SCRATCH; the stubbed exe helper allocates
no node; MFC free-list/pool lanes not compared (COMPAT RULE).
Compared calls: gctl, fb?, dtor.

Session-OPEN announce/send lane (0x4C6896-0x4C68A4 + send block):
non-compared, MP-only, needs full network objects.
"""

import struct

TLK_STRREF = 0x6001

SETS = {
    # insert after the head node (first match), FeedBack fires
    'insert-first':    dict(nchars=(1, 1, 1), n_index=0, n_char=1, ctrl=1),
    # insert after 3rd node (3rd match), ctrl=0 -> FeedBack suppressed
    'insert-third':    dict(nchars=(1, 1, 1), n_index=2, n_char=1, ctrl=0),
    # nIndex beyond matches: walk exhausts -> AddTail arm
    'exhaust-addtail': dict(nchars=(1, 1, 1), n_index=3, n_char=1, ctrl=0),
    # m_bCharacter filter: chars (1,2,1,2); nIndex=1 -> cnt==1 after
    # the 1st match (n0), so the walk STOPS AT n1 before its own
    # char-2 test -> insert after the 2nd entry
    'filter-skip':     dict(nchars=(1, 2, 1, 2), n_index=1, n_char=1, ctrl=2),
    # discriminates counted walk vs plain index: chars (2,1,1) with
    # n_char=1 -> first entry does NOT match; nIndex=1 -> stop at the
    # node AFTER the 1st match (n2); plain FindIndex(1) would give n1
    'filter-pos':      dict(nchars=(2, 1, 1), n_index=1, n_char=1, ctrl=0),
    # nCharacter=3 matches all; nIndex=2 -> after 3rd entry; FeedBack on
    'nchar-multi':     dict(nchars=(3, 1, 2), n_index=2, n_char=3, ctrl=3),
    # empty chapter list -> AddTail arm on NULL head
    'empty-list':      dict(nchars=(), n_index=0, n_char=1, ctrl=0),
    # NULL slot -> UtilAssert 462 noreturn (exe 0x4C67FA)
    'null-list':       dict(nchars=(1,), n_index=0, n_char=1, ctrl=0,
                            null_list=True),
    # empty CString -> GetLength 0 -> dtor + return FALSE (0x4C6722)
    'empty-text':      dict(nchars=(1,), n_index=0, n_char=1, ctrl=0,
                            empty_text=True),
}

CASE = {
    'name': 'CGameJournal::InsertEntryAfter',
    'short': 'CGameJournal-InsertEntryAfter',
    'exe': 0x4C66F0,
    'ours': ('map', '?InsertEntryAfter@CGameJournal@@QAEHVCString@@IHHEG@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        # exe callees named per ours' src comments (CALLEE NAMES rule)
        'tlk_add_orig': 0x7B5B10,
        'tlk_add_ours': ('map', '?Add@CTlkFileOverride@@QAEIABVCString@@@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'gctl_orig': 0x5C1090,
        'gctl_ours': ('map', '?GetCharactersControlled@CInfGame@@QAEEXZ'),
        'fb_orig': 0x5C2630,
        'fb_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'ia_orig': 0x7FB3A6,
        # ours: the slot list's InsertAfter instantiation (compat
        # headers) -- run3 proved ours does NOT call the typed mangle
        'ia_ours': ('map', '?InsertAfter@?$CList@PAXPAX@@QAEPAU__'
                    'POSITION@@PAU2@PAX@Z'),
        'at_orig': 0x7FBE4E,
        'at_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # ours-only (exe inlines / loads fields directly)
        'so_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'objg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        # data symbols
        'gchitin': 0x8CF6D8,
        'gbaldur': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': 0x84C4E8,
        'vt_ours': ('map', '??_7?$CTypedPtrList@VCPtrList@@'
                    'PAVCGameJournalEntry@@@@6B@'),
        # exe-relative offsets (exe-side only plants)
        'exe_session': 0x1032,   # CNetwork session-open byte
        'exe_objg': 0x1C54,      # CBaldurChitin::m_pObjectGame
        'exe_line': 0x1CE,       # assert __LINE__ 462
        'exe_wtype': 0x8518CE,   # CInfGame FEEDBACK_JOURNAL_UPDATE word
    },
}


# per-set scratch shared by the list-helper actions; build() fills it
CTX = {}


def _w32(m, addr, val):
    val &= 0xFFFFFFFF
    m.uc.mem_write(addr, struct.pack('<I', val))
    m._rec_write(addr, 4, val)


def _rd32(m, addr):
    return struct.unpack('<I', bytes(m.uc.mem_read(addr, 4)))[0]


def _ia_action(m, raw):
    """CList::InsertAfter(pos, entry) -- model the link/count writes
    from live state (lst=raw[0], pos=raw[1]); rec=None -> filtered."""
    lst = raw[0]
    pos = raw[1]
    node = CTX['node']
    nxt = _rd32(m, pos)                 # old->pNext
    if nxt:
        _w32(m, nxt + 4, node)          # old->pNext->pPrev = node
    else:
        _w32(m, lst + 8, node)          # m_pNodeTail = node
    _w32(m, pos, node)                  # old->pNext = node
    _w32(m, lst + 0xC, _rd32(m, lst + 0xC) + 1)
    return (node, None)


def _at_action(m, raw):
    """CPtrList::AddTail(entry) -- model the link/count writes from
    live state; node parks on the dropped stack lane."""
    lst = raw[0]
    node = CTX['node']
    tail = _rd32(m, lst + 8)
    if tail:
        _w32(m, tail, node)             # tail->pNext = node
    else:
        _w32(m, lst + 4, node)          # m_pNodeHead = node
    _w32(m, lst + 8, node)              # m_pNodeTail = node
    _w32(m, lst + 0xC, _rd32(m, lst + 0xC) + 1)
    return (node, None)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, ESP0, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # stack lane: ours' inline node new parks here (dropped by keep);
    # the stubbed exe helper never allocates a node
    NODE_SCRATCH = ESP0 - 0x30000
    CTX['node'] = NODE_SCRATCH

    if side == 'orig':
        off_pd = 0x4        # CArray<CObject*,CObject*>::m_pData
        off_bchar = 0xE     # CGameJournalEntry::m_bCharacter
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off_pd = (layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
                  + layout.our_offsets(pdb, 'CArray<CObject *,CObject *>',
                                       sizeof=0x14)['m_pData'][0])
        off_bchar = layout.our_offsets(
            pdb, 'CGameJournalEntry')['m_bCharacter'][0]

    n_chapter = inp.get('n_chapter', 2)
    n_len = 0 if inp.get('empty_text') else 5

    # --- allocation order is side-agnostic (identical addresses) ---
    lenbuf = blk_alloc(0x10)          # [lenbuf]=len, string data at +8
    cell_text = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])
    slots = blk_alloc(7 * 4)
    lst = None
    if not inp.get('null_list'):
        lst = blk_alloc(0x10)
    entries = []
    nodes = []
    for _c in inp['nchars']:
        entries.append(blk_alloc(0x10))   # CGameJournalEntry
        nodes.append(blk_alloc(0xC))      # CPtrList node
    entry_new = blk_alloc(0x10)       # operator-new target (every set)
    cells = [blk_alloc(4) for _i in range(6)]
    chitin = blk_alloc(0x1D80)
    baldur = blk_alloc(0x1D00)
    objg = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('szText', cells[0], 4, 'val'),
        ('nIndex', cells[1], 4, 'val'),
        ('nChapter', cells[2], 4, 'val'),
        ('nTime', cells[3], 4, 'val'),
        ('nCharacter', cells[4], 4, 'val'),
        ('nType', cells[5], 4, 'val'),
    ])
    w = m.uc.mem_write
    P = struct.pack

    # CString by-value: pushed dword = data pointer; length at ptr-8
    w(lenbuf, P('<I', n_len))
    w(cells[0], P('<I', lenbuf + 8))
    w(cells[1], P('<I', inp['n_index']))
    w(cells[2], P('<I', n_chapter))
    w(cells[3], P('<I', inp.get('n_time', 987654321)))
    w(cells[4], P('<I', inp['n_char']))
    w(cells[5], P('<I', inp.get('n_type', 3)))

    # m_aChapters[nChapter] = &lst (or NULL for the assert set)
    w(this + off_pd, P('<I', slots))
    for i in range(7):
        w(slots + i * 4, P('<I', lst if (i == n_chapter and lst is not None) else 0))
    if lst is not None:
        w(lst, P('<I', addrs['vt_' + side]))
        w(lst + 4, P('<I', nodes[0] if nodes else 0))    # m_pNodeHead
        w(lst + 8, P('<I', nodes[-1] if nodes else 0))   # m_pNodeTail
        w(lst + 0xC, P('<I', len(nodes)))
    # link nodes to NODES (prev/next), data -> entry; GetNext reads
    # pNext, so entry-to-entry links would be wrong
    for i, n in enumerate(nodes):
        e = entries[i]
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        w(n, P('<I', nxt))
        w(n + 4, P('<I', prv))
        w(n + 8, P('<I', e))
        w(e + off_bchar, P('<B', inp['nchars'][i]))

    # globals + exe-side session/object-game plants
    gkey = '' if side == 'orig' else '_ours'
    w(addrs['gchitin' + gkey], P('<I', chitin))
    w(addrs['gbaldur' + gkey], P('<I', baldur))
    if side == 'orig':
        w(chitin + CASE['extra']['exe_session'], P('<B', 0))
        w(baldur + CASE['extra']['exe_objg'], P('<I', objg))

    m.add_stub({'name': 'CTlkFileOverride::Add', 'kind': 'code',
                'addr': addrs['tlk_add_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': TLK_STRREF}, 'inline_ok': True})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': entry_new},
                'rets': [entry_new, NODE_SCRATCH], 'inline_ok': True})
    m.add_stub({'name': 'CInfGame::GetCharactersControlled', 'kind': 'code',
                'addr': addrs['gctl_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['ctrl']}})
    m.add_stub({'name': 'CInfGame::FeedBack', 'kind': 'code',
                'addr': addrs['fb_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0xFFFF, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CList::InsertAfter', 'kind': 'code',
                'addr': addrs['ia_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _ia_action})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': addrs['at_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _at_action})
    # (line, file, expr, NULL): line+file masked (ours' __LINE__ is
    # reconstruction-local; literal addresses differ per binary), expr
    # cstr compared, NULL arg4 raw-compares
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['so_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['objg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': objg}, 'inline_ok': True})
    return m
