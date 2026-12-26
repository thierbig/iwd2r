"""0x4C6E20 CGameJournal::ChangeEntry -- 8 sets, trace.

ours: ?ChangeEntry@CGameJournal@@QAEXIVCString@@HE@Z
      (void ChangeEntry(UINT nIndex, CString szNewText, INT nChapter,
                        BYTE nCharacter))
      NOTE ours also has a 3-arg overload ?ChangeEntry@@QAEXIVCString@@@Z
      at 0x5946e0 -- this case binds the 4-arg one (0x594790).
Fix first (commit 6313ff6de): ours' walk was FIRST-MATCH while the exe
walks match-COUNTED with nIndex (exe 0x4C6F54-0x4C6F77: per node on a
match cmp cnt,nIndex BEFORE inc; stops at the nIndex-th match, 0-based;
on exhaustion keeps the LAST examined node as pEntry, jmp 0x4C6F80).
Fixed in src/CGameJournal.cpp to the counted loop keeping pEntry from
GetAt(pos); ours' old UB stand-in (mov edi,[ebp-0x80] = nChapter) is
gone -- ours now keeps pEntry=NULL on exhaustion, which fires its line
829 assert.  The exe's empty-list arm is UB there (0x4C6F79 loads the
szNewText data pointer as the never-initialized pEntry) so NO set runs
an empty list -- the UB is NOT copied (DELIBERATE DEVIATION rule).

exe lane (session CLOSED -- open/announce/send is MP-only, not
compared; exe checks [chitin+0x1032] directly at entry and again at
the 0x4C7019 tail gate, ours calls GetSessionOpen stub ret 0 twice):
  SEH head; strRes ctors: szText inline-init from shared-empty CString
  global 0x8C1758 (no ctor call on the exe side), cSound ctor 0x7A8BB0
  stubbed free; slot = m_aChapters[nChapter] ([this+4]+nChapter*4);
  assert1 slot!=NULL (0x32F/815, expr 0x8AB178) cdecl 0x780C00
  UtilAssert noreturn; counted walk over planted nodes (GetAt/GetNext
  header-inline BOTH sides, m_bCharacter at 0xE both sides);
  assert2 pEntry!=NULL (0x33D/829, expr 0x8AB198);
  0x4C6F9C GetLength via [param data ptr - 8]: len==0 -> empty arm,
  else 0x4C6FFB operator= 0x7FCD07 (dst=&strRes.szText,
  src=&szNewText param) then AddUserEntry 0x7B58D0(strref=[pEntry+0],
  &strRes) on receiver baldur+0x1D06 (exe computes m_override as
  baldur+0x1D06 inline; ours calls GetTlkTable stub then +0x82 --
  receiver value never dereferenced, masked);
  empty arm: Fetch 0x7B5690(strref, &strRes) BOOLEAN ret in al drives
  the branch -- hit plants textbuf into strRes.szText then Remove
  0x7B5A00(strref), miss skips Remove; BOTH then RemoveAt 0x7FB3E3
  (raw MFC CPtrList helper, list=slots[nChapter], pos=walk node);
  epilogue CSound dtor 0x7A8E20 + 2x CString dtor 0x7FCC1A, ret 0x10.
  The remove-hit/remove-miss pair is the control-flow-driving ret flip
  (al 1 vs 0 -> Remove record present vs absent).

Fixture: exe/ours RemoveAt are DIFFERENT callees (exe raw MFC helper
0x7FB3E3 vs ours typed ?RemoveAt@?$CTypedPtrList@...@@QAEXPAU__POSITION@@@Z
0x5958b0) with the same unlink shape -- stubbed BOTH sides with one
state-driven unlink action (callee-spelling waiver family Task 213);
MFC free-list lane not compared (COMPAT RULE).  CString operator= is
OUT-OF-LINE on both sides (exe 0x7FCD07, ours 0x907ba0) -- stubbed
both with one share action rec the shared data ptr.  ours-only stubs:
GetTlkTable (exe computes m_override inline), CString default ctor
(plants emptybuf; exe inlines from 0x8C1758 -- planted exe-side),
CSound ctor/dtor free stubs exe-only mirrors.  Compared calls: ua?,
addusr, fetch, remove, dtor x2.  Tail (session-open) lane not
compared; GetControl/GetPanel/GetManager/UpdateTextDisplay callees
never reached.

Zero sets: filter (chars 1,2,1 + nIndex 1 must SKIP n1 and stop at
n2 -- first-match would stop at n0), counted-vs-plain-index
(chars 2,1,1 + nIndex 1 stops at n2), exhaust-keeps-last-node
(nIndex 5 -> last examined node), Fetch hit/miss, NULL slot assert.
"""

import struct

TLK_BASE = 0x7001


SETS = {
    # change the first match (head node), empty arm not taken
    'change-first':  dict(nchars=(1, 1, 1), n_index=0, n_char=1),
    # change the 3rd match
    'change-third':  dict(nchars=(1, 1, 1), n_index=2, n_char=1),
    # filter: chars (1,2,1); nIndex=1 -> first match n0 has cnt 0 != 1,
    # n1 (char 2) skipped by the test, stop at n2 (the 2nd MATCH) --
    # first-match semantics would have stopped at n0
    'filter-skip':   dict(nchars=(1, 2, 1), n_index=1, n_char=1),
    # discriminates counted walk vs plain index: chars (2,1,1) with
    # n_char=1 -> n0 does NOT match; nIndex=1 -> cnt==1 at n2 -> stop
    # there; plain FindIndex(1) would give n1
    'filter-pos':    dict(nchars=(2, 1, 1), n_index=1, n_char=1),
    # nIndex beyond match count: walk exhausts; BOTH sides keep the
    # last examined node as pEntry (exe jmp 0x4C6F80; ours keeps
    # pEntry from GetAt) -> AddUserEntry fires with entry[2]
    'exhaust-last':  dict(nchars=(1, 1, 1), n_index=5, n_char=1),
    # empty szNewText -> empty arm; Fetch HIT -> Remove(strref) record
    # + textbuf planted, then RemoveAt node[1] (nIndex 1 -> 2nd match)
    'remove-hit':    dict(nchars=(1, 1), n_index=1, n_char=1,
                          empty_text=True, hit=True),
    # Fetch MISS -> ret 0 -> no Remove record, RemoveAt node[0] still
    # runs (exe 0x4C6FDA reached from the miss jump too)
    'remove-miss':   dict(nchars=(1, 1), n_index=0, n_char=1,
                          empty_text=True, hit=False),
    # NULL slot -> UtilAssert 815 noreturn (exe 0x4C6F?? assert1)
    'null-list':     dict(nchars=(1,), n_index=0, n_char=1,
                          null_list=True),
}

CASE = {
    'name': 'CGameJournal::ChangeEntry',
    'short': 'CGameJournal-ChangeEntry',
    'exe': 0x4C6E20,
    'ours': ('map', '?ChangeEntry@CGameJournal@@QAEXIVCString@@HE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        # callees named per ours' src comments (CALLEE NAMES rule)
        'opeq_orig': 0x7FCD07,
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'addusr_orig': 0x7B58D0,
        'addusr_ours': ('map',
                        '?AddUserEntry@CTlkFileOverride@@'
                        'QAEXIAAUSTR_RES@@@Z'),
        'fetch_orig': 0x7B5690,
        'fetch_ours': ('map',
                       '?Fetch@CTlkFileOverride@@QAEEIAAUSTR_RES@@@Z'),
        'remove_orig': 0x7B5A00,
        'remove_ours': ('map', '?Remove@CTlkFileOverride@@QAEXI@Z'),
        'rmat_orig': 0x7FB3E3,
        # ours: the slot list's typed RemoveAt instantiation (compat
        # headers); exe pairs the raw MFC CPtrList helper -- same
        # unlink, callee-spelling waiver family (Task 213)
        'rmat_ours': ('map',
                      '?RemoveAt@?$CTypedPtrList@VCPtrList@@'
                      'PAVCGameJournalEntry@@@@QAEXPAU__POSITION@@@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-only strRes mechanics (docstring)
        'strc_orig': 0x7A8BB0,   # CSound ctor (strRes.cSound)
        'strd_orig': 0x7A8E20,   # CSound dtor
        # ours-only (exe inlines / loads fields directly)
        'soc_ours': ('map', '??0CSound@@QAE@XZ'),
        'sod_ours': ('map', '??1CSound@@UAE@XZ'),
        'oct_ours': ('map', '??0CString@@QAE@XZ'),
        'gtt_ours': ('map', '?GetTlkTable@CBaldurChitin@@'
                            'QAEAAVCTlkTable@@XZ'),
        'so_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        # data symbols
        'gchitin': 0x8CF6D8,
        'gbaldur': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': 0x84C4E8,
        'vt_ours': ('map', '??_7?$CTypedPtrList@VCPtrList@@'
                    'PAVCGameJournalEntry@@@@6B@'),
        # exe-relative offsets / literals (exe-side only plants)
        'exe_session': 0x1032,   # CNetwork session-open byte
        'exe_empty': 0x8C1758,   # exe shared-empty CString data global
    },
}


def _w32(m, addr, val):
    val &= 0xFFFFFFFF
    m.uc.mem_write(addr, struct.pack('<I', val))
    m._rec_write(addr, 4, val)


def _rd32(m, addr):
    return struct.unpack('<I', bytes(m.uc.mem_read(addr, 4)))[0]


def _opeq_action(m, raw):
    """CString::operator=(const CString&) -- share semantics: dst
    m_pchData := src m_pchData (live read of the src cell); rec the
    shared DATA PTR, not the per-side stack addresses."""
    src = _rd32(m, raw[1])
    _w32(m, raw[0], src)
    return (raw[0], [src])


def _addusr_action(m, raw):
    """AddUserEntry(strref, STR_RES&): strref + the szText data ptr
    AFTER operator= compared; receiver (per-side m_override) masked."""
    return (0, [raw[1], _rd32(m, raw[2])])


def _remove_action(m, raw):
    """Remove(strref): strref compared."""
    return (0, [raw[1]])


def _rmat_action(m, raw):
    """RemoveAt(pos) on the slot list (lst=raw[0], node=raw[1]) --
    model the unlink/count writes from live state; rec=None ->
    filtered; link writes logged via _w32.  MFC free-list lane not
    compared (COMPAT RULE)."""
    lst = raw[0]
    node = raw[1]
    nxt = _rd32(m, node)                # node->pNext
    prv = _rd32(m, node + 4)            # node->pPrev
    if prv:
        _w32(m, prv, nxt)               # prv->pNext = nxt
    else:
        _w32(m, lst + 4, nxt)           # m_pNodeHead = nxt
    if nxt:
        _w32(m, nxt + 4, prv)           # nxt->pPrev = prv
    else:
        _w32(m, lst + 8, prv)           # m_pNodeTail = prv
    _w32(m, lst + 0xC, _rd32(m, lst + 0xC) - 1)
    return (0, None)


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'orig':
        off_pd = 0x4        # CArray<CObject*,CObject*>::m_pData
        off_strtext = 0x0   # CGameJournalEntry::m_strText (STRREF)
        off_bchar = 0xE     # CGameJournalEntry::m_bCharacter
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_pd = (layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
                  + layout.our_offsets(pdb, 'CArray<CObject *,CObject *>',
                                       sizeof=0x14)['m_pData'][0])
        o_entry = layout.our_offsets(pdb, 'CGameJournalEntry')
        off_strtext = o_entry['m_strText'][0]
        off_bchar = o_entry['m_bCharacter'][0]

    n_chapter = inp.get('n_chapter', 2)
    n_len = 0 if inp.get('empty_text') else 5

    # --- allocation order is side-agnostic (identical addresses) ---
    lenbuf = blk_alloc(0x10)          # [lenbuf]=len, string data at +8
    cells = [blk_alloc(4) for _i in range(4)]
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
    chitin = blk_alloc(0x1D80)
    baldur = blk_alloc(0x1D80)        # covers exe m_override baldur+0x1D06
    emptybuf = blk_alloc(8)
    textbuf = blk_alloc(64)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nIndex', cells[0], 4, 'val'),
        ('szNewText', cells[1], 4, 'val'),
        ('nChapter', cells[2], 4, 'val'),
        ('nCharacter', cells[3], 4, 'val'),
    ])
    w = m.uc.mem_write
    P = struct.pack

    # CString by-value: pushed dword = data pointer; length at ptr-8
    w(lenbuf, P('<I', n_len))
    w(cells[0], P('<I', inp['n_index']))
    w(cells[1], P('<I', lenbuf + 8))
    w(cells[2], P('<I', n_chapter))
    w(cells[3], P('<I', inp['n_char']))

    # m_aChapters[nChapter] = &lst (or NULL for the assert set)
    w(this + off_pd, P('<I', slots))
    for i in range(7):
        w(slots + i * 4,
          P('<I', lst if (i == n_chapter and lst is not None) else 0))
    if lst is not None:
        w(lst, P('<I', addrs['vt_' + side]))
        w(lst + 4, P('<I', nodes[0] if nodes else 0))    # m_pNodeHead
        w(lst + 8, P('<I', nodes[-1] if nodes else 0))   # m_pNodeTail
        w(lst + 0xC, P('<I', len(nodes)))
    # link nodes to NODES (prev/next), data -> entry; the walk reads
    # pNext/pPrev/data, so entry-to-entry links would be wrong
    for i, n in enumerate(nodes):
        e = entries[i]
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        w(n, P('<I', nxt))
        w(n + 4, P('<I', prv))
        w(n + 8, P('<I', e))
        w(e + off_strtext, P('<I', TLK_BASE + i))
        w(e + off_bchar, P('<B', inp['nchars'][i]))

    # globals + exe-side session / shared-empty plants
    gkey = '' if side == 'orig' else '_ours'
    w(addrs['gchitin' + gkey], P('<I', chitin))
    w(addrs['gbaldur' + gkey], P('<I', baldur))
    if side == 'orig':
        w(chitin + CASE['extra']['exe_session'], P('<B', 0))
        # exe's inline strRes.szText init reads this global
        w(CASE['extra']['exe_empty'], P('<I', emptybuf))

    # UtilAssert noreturn tripwire; expr cstr (arg 2) compared by
    # content, line/file masked (c4c66f0 verbatim)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})

    # construction/destruction mechanics: invisible inline_ok stubs
    if side == 'orig':
        for nm in ('strc_orig', 'strd_orig'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tlk = layout.our_offsets(pdb, 'CBaldurChitin')['m_cTlkTable'][0]
        m.add_stub({'name': 'gtt', 'kind': 'code', 'addr': addrs['gtt_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    'default': {'ret': baldur + tlk}, 'inline_ok': True})

        def rec_oct(m2, raw):
            # ours' CString default ctor for strRes.szText:
            # m_pchData := the shared empty buffer.  Returns this --
            # ours' call sites push the ctor's EAX back as the
            # temporary's address (exe inlines the init instead).
            _w32(m2, raw[0], emptybuf)
            return (raw[0], None)

        m.add_stub({'name': 'oct', 'kind': 'code', 'addr': addrs['oct_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': rec_oct, 'inline_ok': True})
        for nm in ('soc_ours', 'sod_ours'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})

    def _fetch_action(m2, raw):
        # Fetch(strref, STR_RES&) -> BOOLEAN: strref compared; on hit
        # plant the tlk text into strRes.szText (+0) and return 1; on
        # miss return 0 -- this ret DRIVES the Remove branch (the
        # remove-hit/remove-miss flip pair proves it).
        ret = 1 if inp.get('hit') else 0
        if ret:
            _w32(m2, raw[2], textbuf)
        return (ret, [raw[1]])

    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['opeq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _opeq_action})
    m.add_stub({'name': 'CTlkFileOverride::AddUserEntry', 'kind': 'code',
                'addr': addrs['addusr_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _addusr_action})
    m.add_stub({'name': 'CTlkFileOverride::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _fetch_action})
    m.add_stub({'name': 'CTlkFileOverride::Remove', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _remove_action})
    m.add_stub({'name': 'CTypedPtrList::RemoveAt', 'kind': 'code',
                'addr': addrs['rmat_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _rmat_action})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['so_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m
