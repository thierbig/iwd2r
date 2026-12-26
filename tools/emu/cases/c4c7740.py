"""0x4C7740 CGameJournal::Save(int iChapter) -- 7 sets, trace.

ours: ?Save@CGameJournal@@QAEXH@Z
      (void Save(int iChapter), this_size 0x18)
Fix first (commit bdfa72e06): the exe joins the journal line as
  sTime += " : " + strRes.szText
(exe 0x4C79B9 pushes the literal 0x8AA954 " : " for friend
operator+(LPCTSTR, const CString&) 0x7FCED7 at 0x4C79C3, then
operator+= 0x7FCFE6 at 0x4C79D5) while ours dropped the separator.
Fixed in src/CGameJournal.cpp; compat already had the exact
op+(LPCTSTR, const CString&) out-of-line variant, so ours compiles to
the same two-call lane.

exe lane (0x4C7740, ret 4, all conventions read off the disasm):
  slot assert 0x4C7766 -> UtilAssert(0, 0x8AB220, 0x8AB118, 1122)
  noreturn 0x780C00; GetDirSaveRoot 0x5C09C0 thiscall pop 4 (sret
  [esp+0x30], receiver [baldur+0x1C54] inline -- no GetObjectGame call
  either side); sBase = temp1 + SAVE_NAME + "\\Chapter" through free
  operator+ 0x7FCDFD (sret-stdcall pop 0xC, raw=[sret,&s1,&s2], the
  exe pushes EAX of each op+ on as the next call's src) and 0x7FCE63
  ([sret,&lhs,lpsz 0x8AB214]); sPath.Format("%s%2d.txt", sBase, ich)
  via AFX_CDECL 0x7FAEE8 pop 0 with `this` as stack arg 0 (deferred
  `add esp,0x18` 0x4C782C also covers fopen); fopen 0x7E8AAB pop 0,
  NULL arm 0x4C7833 early-exits (2 dtors, no fclose); sResRef =
  "chapters" via operator=(LPCSTR) 0x7FCD57, CResRef ctor 0x78A970;
  GetChapterText 0x543C80 thiscall pop 8 returns the CList<STRREF,
  STRREF>* (NULL -> UtilAssert 1149 @0x4C78A8 arm); GetCount [esi+0xC]
  jle (SIGNED >0 test, header-inline both sides) gates FetchString
  0x427B60 (cdecl pop 0, raw=[sret,strref=[head+8]]) whose EAX the exe
  feeds to operator=(const CString&) 0x7FCD07 -- ours' C++17 elision
  has no such call, so that exe-side op= is inline_ok; delete pList
  0x4C7907 = virtual scalar dtor through the vtbl (`mov eax,[esi];
  push 1; call [eax+4]`) -- stubbed at a planted fake vtbl slot
  (STUB_PAGE+0x300) on both sides (ours' ?_E?$CList@II@@UAEPAXI@Z is
  the same virtual-dtor shape); fputs(sChapter)/fputs(":\\n\\n") 0x7E8973;
  GetCharactersControlled 0x5C1090 thiscall pop 0 -> al drives the
  walk filter `test byte [entry+0xE], dl` (m_bCharacter at 0xE both
  sides, GetHeadPosition/GetNext header-inline both sides); per match:
  Fetch 0x7941D0 thiscall pop 8 (receiver lea ecx,[baldur+0x1CAC]
  inline exe-side, ours calls GetTlkTable stub -- receiver never
  rec'd), GetCurrentTimeString 0x54F1D0 cdecl pop 0 raw=[m_nTime,
  0x3E6C, &sTime], the fixed op+ 0x7FCED7 / op+= 0x7FCFE6 line lane,
  sub_4C7600 0x4C7600 cdecl pop 0 (STUBBED both sides -- it is its own
  function with its own wrapping lane, out of scope here; the stub recs
  the sTime blob pointer so the accumulated line content is compared
  end to end), fputs("\\n\\n"); fclose 0x7E89FD pop 0; epilogue dtors.

Fixture doctrine: every CString plumbing stub is marked inline_ok and
does its real work on side-agnostic bump/blk buffers -- the exe's image
literals (0x8AB214 "\\Chapter", 0x8AA954 " : ", 0x8A7898 "chapters",
0x8AB200/0x8AB1FC fputs literals) and ours' own literals never compare
as pointers, so the call RECORDS of those lanes are dropped and the
comparison is carried by (a) the recorded blob writes (identical bytes
both sides), (b) arg_cstr content tokens on fputs/fopen ("wt"), and
(c) the compared real calls: ua (arg 2 cstr), gct (iChapter + the
plist ret driving the 1149 assert), fetchstr (strref), fetch (strref),
gcts (m_nTime + 0x3E6C), sub (stream + sTime blob ptr), fopen (ret
token driving the NULL arm), GetCharactersControlled (ret nchar
driving the walk count -- the char-filter/save-ch1 pair is the
control-flow-driving ret flip, proved with --verbose record counts),
and the fake-vtbl delete (rec [lst, 1]).  CString dtor/strc/strd
(CSound ctor/dtor) and ours' soc/sod/oct are inline_ok free (exe's
temp-dtor count differs from ours' C++17 elision; COMPAT RULE: ours'
compat CString internals vs exe MFC COW not compared -- the stubs give
both sides the same share/concat semantics).  op+=(const CString&)
appends into a FRESH blob and repoints `this` rather than in place, so
neither side's default-ctor blob (exe image empty-string 0x8C1758 /
ours compat Empty singleton) is ever written -- image .data stays
untouched on both sides.

Zero sets: save-ch1 (ich 1, 2 matching entries, 2 walks), save-ch0
(ich 0, 1 walk), fopen-null (fopen ret 0 -> early exit, no fputs/
fclose/sub records), empty-chaptertext (GetChapterText count 0 ->
fputs("") header, walk still runs), char-filter (chars (1,2) but
nchar 1 -> 1 walk -- halves save-ch1's walk records), plist-assert
(GetChapterText ret 0 -> UtilAssert 1149 noreturn), slot-assert (NULL
slot -> UtilAssert 1122 noreturn at entry).
"""

import struct

TLK_BASE = 0x7001
DELSTUB = 0x61000300        # fake-vtbl delete slot in the stub page


SETS = {
    'save-ch1':          dict(ich=1, chars=(1, 1), nchar=3),
    'save-ch0':          dict(ich=0, chars=(1,), nchar=1),
    'fopen-null':        dict(ich=1, chars=(1, 1), nchar=3, fopen0=True),
    'empty-chaptertext': dict(ich=1, chars=(1, 1), nchar=3, ct0=True),
    'char-filter':       dict(ich=1, chars=(1, 2), nchar=1),
    'plist-assert':      dict(ich=1, chars=(1, 1), nchar=3,
                              plist_null=True),
    'slot-assert':       dict(ich=1, chars=(1, 1), nchar=3,
                              slot_null=True),
}

CASE = {
    'name': 'CGameJournal::Save',
    'short': 'CGameJournal-Save',
    'exe': 0x4C7740,
    'ours': ('map', '?Save@CGameJournal@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        # callees named per ours' src comments / the disasm (CALLEE
        # NAMES rule; every exe literal quoted from 0x4C7740's body)
        'gdsr_orig': 0x5C09C0,
        'gdsr_ours': ('map', '?GetDirSaveRoot@CInfGame@@QAE?AVCString@@XZ'),
        # free operator+ overloads: exe 0x7FCDFD/(CString,CString),
        # 0x7FCE63/(CString,LPCTSTR), 0x7FCED7/(LPCTSTR,CString&);
        # ours' compat cpp:557/564/571 variants (mangles resolved from
        # the build map)
        'op1_orig': 0x7FCDFD,
        'op1_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'op2_orig': 0x7FCE63,
        'op2_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'op3_orig': 0x7FCED7,
        'op3_ours': ('map', '??H@YA?AVCString@@PBDABV0@@Z'),
        'fmt_orig': 0x7FAEE8,
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'fopen_orig': 0x7E8AAB,
        'fopen_ours': ('import', 'fopen'),
        'fputs_orig': 0x7E8973,
        'fputs_ours': ('import', 'fputs'),
        'fclose_orig': 0x7E89FD,
        'fclose_ours': ('import', 'fclose'),
        'opeqpbd_orig': 0x7FCD57,
        'opeqpbd_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'resref_orig': 0x78A970,
        'resref_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'gct_orig': 0x543C80,
        'gct_ours': ('map', '?GetChapterText@CRuleTables@@'
                     'QBEPAV?$CList@II@@ABVCResRef@@E@Z'),
        'fetchstr_orig': 0x427B60,
        'fetchstr_ours': ('map', '?FetchString@CBaldurEngine@@'
                          'SA?AVCString@@I@Z'),
        'gcts_orig': 0x54F1D0,
        'gcts_ours': ('map', '?GetCurrentTimeString@CTimerWorld@@'
                      'SAXIIAAVCString@@@Z'),
        'gcc_orig': 0x5C1090,
        'gcc_ours': ('map', '?GetCharactersControlled@CInfGame@@QAEEXZ'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'sub_orig': 0x4C7600,
        'sub_ours': ('map', '?sub_4C7600@CGameJournal@@'
                     'SAXPAU_iobuf@@ABVCString@@@Z'),
        'opeq_orig': 0x7FCD07,
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'opinc_orig': 0x7FCFE6,
        'opinc_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe-only strRes mechanics (CSound ctor/dtor, docstring)
        'strc_orig': 0x7A8BB0,
        'strd_orig': 0x7A8E20,
        # ours-only (exe inlines / loads fields directly)
        'soc_ours': ('map', '??0CSound@@QAE@XZ'),
        'sod_ours': ('map', '??1CSound@@UAE@XZ'),
        'oct_ours': ('map', '??0CString@@QAE@XZ'),
        'gtt_ours': ('map', '?GetTlkTable@CBaldurChitin@@'
                     'QAEAAVCTlkTable@@XZ'),
        # data symbols / exe image literals
        'gchitin': 0x8CF6D8,
        'gbaldur': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'savename': 0x8F3338,
        'savename_ours': ('map', '?SAVE_NAME@CScreenCharacter@@'
                          '2VCString@@A'),
        'exe_empty': 0x8C1758,   # exe shared-empty CString data global
    },
}


def _w32(m, addr, val):
    val &= 0xFFFFFFFF
    m.uc.mem_write(addr, struct.pack('<I', val))
    m._rec_write(addr, 4, val)


def _rd32(m, addr):
    return struct.unpack('<I', bytes(m.uc.mem_read(addr, 4)))[0]


def _cstr(m, addr):
    out = b''
    while len(out) < 200:
        b = bytes(m.uc.mem_read(addr + len(out), 1))[0]
        if b == 0:
            break
        out += bytes([b])
    return out


def _blob(m, data):
    """Side-agnostic CString-shaped bump blob: [p-8]=len, [p-4]=alloc,
    data at p.  Same allocation sequence on both sides, so the pointer
    compares as 'heap+0x..' and the bytes compare literally."""
    p = m._bump(len(data) + 16)
    w = m.uc.mem_write
    w(p - 8, struct.pack('<i', len(data)))
    m._rec_write(p - 8, 4, len(data))
    w(p - 4, struct.pack('<i', len(data) + 16))
    m._rec_write(p - 4, 4, len(data) + 16)
    if data:
        w(p, data + b'\0')
        m._rec_write_bytes(p, data + b'\0')
    return p


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    if side == 'orig':
        off_pd = 0x4        # CArray<CObject*,CObject*>::m_pData
        off_strtext = 0x0   # CGameJournalEntry::m_strText (STRREF)
        off_ntime = 0x4     # CGameJournalEntry::m_nTime
        off_bchar = 0xE     # CGameJournalEntry::m_bCharacter
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_pd = (layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
                  + layout.our_offsets(pdb, 'CArray<CObject *,CObject *>',
                                       sizeof=0x14)['m_pData'][0])
        o_entry = layout.our_offsets(pdb, 'CGameJournalEntry')
        off_strtext = o_entry['m_strText'][0]
        off_ntime = o_entry['m_nTime'][0]
        off_bchar = o_entry['m_bCharacter'][0]

    ich = inp['ich']
    chars = inp['chars']

    # --- allocation order is side-agnostic (identical addresses) ---
    cells = [blk_alloc(4)]
    this = blk_alloc(CASE['this_size'])
    slots = blk_alloc(7 * 4)
    wlst = None
    wnodes = []
    wentries = []
    if not inp.get('slot_null'):
        wlst = blk_alloc(0x10)
        for _c in chars:
            wentries.append(blk_alloc(0x10))   # CGameJournalEntry
            wnodes.append(blk_alloc(0xC))      # CPtrList node
    tlist = None
    tnode = None
    if not inp.get('plist_null'):
        tlist = blk_alloc(0x10)
        tnode = blk_alloc(0xC)
    chitin = blk_alloc(0x1D80)
    baldur = blk_alloc(0x1D80)
    fakevt = blk_alloc(8)
    filebuf = blk_alloc(8)
    emptybuf = blk_alloc(8)
    savebuf = blk_alloc(0x20)
    textbuf = blk_alloc(0x80)     # per-entry tlk text (Fetch)
    textbuf2 = blk_alloc(0x80)    # chapter heading text (FetchString)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('iChapter', cells[0], 4, 'val')])
    w = m.uc.mem_write
    P = struct.pack

    w(cells[0], P('<I', ich))

    # m_aChapters[iChapter] = &wlst (or NULL for the entry assert)
    w(this + off_pd, P('<I', slots))
    for i in range(7):
        w(slots + i * 4, P('<I', (wlst or 0) if i == ich else 0))
    if wlst is not None:
        w(wlst + 4, P('<I', wnodes[0] if wnodes else 0))   # m_pNodeHead
        w(wlst + 8, P('<I', wnodes[-1] if wnodes else 0))  # m_pNodeTail
        w(wlst + 0xC, P('<I', len(wnodes)))
    for i, n in enumerate(wnodes):
        e = wentries[i]
        nxt = wnodes[i + 1] if i + 1 < len(wnodes) else 0
        prv = wnodes[i - 1] if i > 0 else 0
        w(n, P('<I', nxt))
        w(n + 4, P('<I', prv))
        w(n + 8, P('<I', e))
        w(e + off_strtext, P('<I', TLK_BASE + i))
        w(e + off_ntime, P('<I', 0x15180 + i))
        w(e + off_bchar, P('<B', chars[i]))

    # GetChapterText's CList<STRREF,STRREF> result (pre-planted; the
    # gct stub just returns it).  data = STRREF value, not a pointer.
    if tlist is not None:
        w(tlist, P('<I', fakevt))                       # for the delete
        w(tlist + 4, P('<I', tnode if inp.get('ct0') is not True else 0))
        w(tlist + 8, P('<I', tnode if inp.get('ct0') is not True else 0))
        w(tlist + 0xC, P('<I', 0 if inp.get('ct0') else 1))
    if tnode is not None and not inp.get('ct0'):
        w(tnode, P('<I', 0))
        w(tnode + 4, P('<I', 0))
        w(tnode + 8, P('<I', TLK_BASE))                 # STRREF value

    w(fakevt + 4, P('<I', DELSTUB))   # vtbl slot 1 = scalar-deleting dtor

    # globals + exe-side shared-empty / SAVE_NAME plants
    gkey = '' if side == 'orig' else '_ours'
    w(addrs['gchitin' + gkey], P('<I', chitin))
    w(addrs['gbaldur' + gkey], P('<I', baldur))
    w(addrs['savename' + gkey], P('<I', savebuf + 8))
    sname = b'ICWD2Save'
    w(savebuf, P('<i', len(sname)))
    w(savebuf + 4, P('<i', 0x20))
    w(savebuf + 8, sname + b'\0')
    if side == 'orig':
        # exe's inline CString default-init reads this global
        w(CASE['extra']['exe_empty'], P('<I', emptybuf))

    # UtilAssert noreturn tripwire; expr cstr (arg 2) compared by
    # content, line/file masked -- ours' __LINE__ differs (1122/1149)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})

    # construction/destruction mechanics: invisible inline_ok stubs
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}, 'inline_ok': True})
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
            # ours' CString default ctor: m_pchData := shared empty
            # buffer (exe inlines the init from 0x8C1758 instead)
            _w32(m2, raw[0], emptybuf)
            return (raw[0], None)

        m.add_stub({'name': 'oct', 'kind': 'code', 'addr': addrs['oct_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': rec_oct, 'inline_ok': True})
        for nm in ('soc_ours', 'sod_ours'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})

    def _gdsr_action(m2, raw):
        # GetDirSaveRoot(): sret at raw[1] (thiscall, UDT return);
        # plants a side-agnostic blob; ret = the sret cell (the exe
        # pushes EAX on as op+#1's src).
        p = _blob(m2, b'C:\\Save')
        _w32(m2, raw[1], p)
        return (raw[1], [])

    def _fmt_action(m2, raw):
        # Format("%s%2d.txt", sBase, iChapter) / ours' FormatPrintf:
        # raw = [&sPath, fmt, sBase-data, iChapter] on BOTH sides (the
        # exe's AFX_CDECL passes `this` as stack arg 0, ours' private
        # thiscall has it in ECX -- same indices).  fmt literal is
        # per-side (inline_ok drops the record); the path blob bytes
        # and rec'd [sBase-data ptr, iChapter] carry the comparison.
        base = _cstr(m2, raw[2])
        p = _blob(m2, base + b'%*d.txt' % (2, raw[3]))
        _w32(m2, raw[0], p)
        return (raw[0], [raw[2], raw[3]])

    def _op2_action(m2, raw):
        # operator+(const CString&, LPCTSTR): append the literal into
        # the lhs blob in place (fixture blob, spare alloc) and store
        # the lhs pointer through the sret cell.
        dptr = _rd32(m2, raw[1])
        lit = _cstr(m2, raw[2])
        old = struct.unpack('<i', bytes(m2.uc.mem_read(dptr - 8, 4)))[0]
        m2.uc.mem_write(dptr + old, lit + b'\0')
        m2._rec_write_bytes(dptr + old, lit + b'\0')
        m2.uc.mem_write(dptr - 8, struct.pack('<i', old + len(lit)))
        m2._rec_write(dptr - 8, 4, old + len(lit))
        _w32(m2, raw[0], dptr)
        return (raw[0], [])

    def _op3_action(m2, raw):
        # operator+(LPCTSTR, const CString&): fresh joint blob
        # literal + rhs content, stored through the sret cell; EAX must
        # be the SRET address (exe site does `push eax` into op+=).
        lit = _cstr(m2, raw[1])
        rptr = _rd32(m2, raw[2])
        rlen = struct.unpack('<i', bytes(m2.uc.mem_read(rptr - 8, 4)))[0]
        rdata = bytes(m2.uc.mem_read(rptr, rlen))
        p = _blob(m2, lit + rdata)
        _w32(m2, raw[0], p)
        return (raw[0], [])

    def _opinc_action(m2, raw):
        # operator+=(const CString&): build a FRESH joint blob from
        # this's current content + src content and repoint `this`
        # (raw[0] = this) -- neither side's default-ctor blob is ever
        # written (docstring).
        dptr = _rd32(m2, raw[0])
        dlen = struct.unpack('<i', bytes(m2.uc.mem_read(dptr - 8, 4)))[0]
        ddata = bytes(m2.uc.mem_read(dptr, dlen))
        sptr = _rd32(m2, raw[1])
        slen = struct.unpack('<i', bytes(m2.uc.mem_read(sptr - 8, 4)))[0]
        sdata = bytes(m2.uc.mem_read(sptr, slen))
        p = _blob(m2, ddata + sdata)
        _w32(m2, raw[0], p)
        return (raw[0], [])

    def _opeqpbd_action(m2, raw):
        # operator=(LPCSTR): fresh blob with the literal content --
        # NOT a share of the per-side image literal, so the CResRef
        # ctor's rec of the data pointer compares.
        p = _blob(m2, _cstr(m2, raw[1]))
        _w32(m2, raw[0], p)
        return (raw[0], [])

    def _opeq_action(m2, raw):
        # operator=(const CString&): share semantics (dst m_pchData :=
        # src data ptr).  exe-only call site (after FetchString;
        # ours' elision) -> inline_ok drops the record, the side
        # effect still lands.
        src = _rd32(m2, raw[1])
        _w32(m2, raw[0], src)
        return (raw[0], [src])

    def _resref_action(m2, raw):
        # CResRef(const CString&): 8-byte padded copy into `this`
        # (raw[0] = ecx); rec [] -- the blob bytes carry the check.
        src = _rd32(m2, raw[1])
        data = _cstr(m2, src)[:8].ljust(8, b'\0')
        m2.uc.mem_write(raw[0], data)
        m2._rec_write_bytes(raw[0], data)
        return (raw[0], [])

    def _gct_action(m2, raw):
        # GetChapterText(CResRef&, BYTE) -> pre-planted list or NULL
        # (the plist-assert flip); rec iChapter only (the receivers
        # -- exe pOG vs ours &m_ruleTables -- are per-side).
        plist = 0 if inp.get('plist_null') else tlist
        return (plist if plist is not None else 0, [raw[2] & 0xFF])

    def _fetchstr_action(m2, raw):
        # FetchString(strref) -> CString BY VALUE: EAX must be the SRET
        # address (raw[0]) with the blob pointer planted through it --
        # exe's site does `add esp,8; push eax` into operator=(CString),
        # so returning the blob ptr here would make the exe read the TEXT
        # bytes as a CString object (the build2 fputs crash).
        _w32(m2, raw[0], textbuf2)
        return (raw[0], [raw[1]])

    def _gcts_action(m2, raw):
        # GetCurrentTimeString(UINT t, UINT f, CString& out): plant
        # the formatted time blob into out; rec the two UINTs.
        p = _blob(m2, b'12:00:00')
        _w32(m2, raw[2], p)
        return (0, [raw[0], raw[1]])

    def _fetch_action(m2, raw):
        # Fetch(strref, STR_RES&): plant the tlk text into
        # strRes.szText (+0 both sides); strref rec'd.
        _w32(m2, raw[2], textbuf)
        return (1, [raw[1]])

    def _sub_action(m2, raw):
        # sub_4C7600(stream, const CString&): STUBBED both sides (its
        # own wrapping lane is out of scope); rec stream + the sTime
        # blob pointer -- the accumulated line content is compared.
        return (0, [raw[0], _rd32(m2, raw[1])])

    m.add_stub({'name': 'CInfGame::GetDirSaveRoot', 'kind': 'code',
                'addr': addrs['gdsr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _gdsr_action})
    # exe sret-stdcall pop 0xC vs ours cdecl pop 0 -- same raw layout
    m.add_stub({'name': 'CString::operator+(CString,CString)',
                'kind': 'code', 'addr': addrs['op1_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 3, 'pop': 0xC if side == 'orig' else 0,
                'action': 'concat_obj', 'inline_ok': True})
    m.add_stub({'name': 'CString::operator+(CString,LPCTSTR)',
                'kind': 'code', 'addr': addrs['op2_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 3, 'pop': 0xC if side == 'orig' else 0,
                'action': _op2_action, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator+(LPCTSTR,CString)',
                'kind': 'code', 'addr': addrs['op3_' + side],
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 3, 'pop': 0xC if side == 'orig' else 0,
                'action': _op3_action, 'inline_ok': True})
    # exe AFX_CDECL Format AND ours' varargs `void FormatPrintf(PCTSTR, ...)`
    # BOTH pass `this` as the FIRST STACK ARG (MSVC varargs-__thiscall
    # degenerates to cdecl) -> identical raw = [this, fmt, sBase, ich],
    # caller-cleans.
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['fmt_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'action': _fmt_action, 'inline_ok': True})
    # GetCharactersControlled(): plain stub so the ret (nchar) IS recorded
    # and compared -- the walk filter (`test byte [esi+0xE], dl`) is driven
    # by it.  Receiver (exe [pBaldur]+0x1C54 vs ours real GetObjectGame
    # returning planted NULL) is masked; ret = nchar flips the match count.
    m.add_stub({'name': 'CInfGame::GetCharactersControlled',
                'kind': 'code', 'addr': addrs['gcc_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp['nchar']}})
    m.add_stub({'name': 'fopen', 'kind': 'code' if side == 'orig'
                else 'iat', 'addr': addrs['fopen_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_cstr': [False, True],
                'default': {'ret': 0 if inp.get('fopen0') else filebuf}})
    m.add_stub({'name': 'fputs', 'kind': 'code' if side == 'orig'
                else 'iat', 'addr': addrs['fputs_' + side],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'arg_cstr': [True, False], 'default': {'ret': 0}})
    m.add_stub({'name': 'fclose', 'kind': 'code' if side == 'orig'
                else 'iat', 'addr': addrs['fclose_' + side],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': addrs['opeqpbd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _opeqpbd_action,
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::CResRef(CString&)', 'kind': 'code',
                'addr': addrs['resref_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _resref_action})
    m.add_stub({'name': 'CRuleTables::GetChapterText', 'kind': 'code',
                'addr': addrs['gct_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _gct_action})
    m.add_stub({'name': 'CBaldurEngine::FetchString', 'kind': 'code',
                'addr': addrs['fetchstr_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'action': _fetchstr_action})
    m.add_stub({'name': 'CTimerWorld::GetCurrentTimeString',
                'kind': 'code', 'addr': addrs['gcts_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'action': _gcts_action})
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': _fetch_action})
    m.add_stub({'name': 'CGameJournal::sub_4C7600', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'action': _sub_action})
    m.add_stub({'name': 'CString::operator=(CString)', 'kind': 'code',
                'addr': addrs['opeq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _opeq_action,
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator+=(CString)', 'kind': 'code',
                'addr': addrs['opinc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _opinc_action})
    m.add_stub({'name': 'CList<STRREF,STRREF>::~CList (virtual)',
                'kind': 'code', 'addr': DELSTUB, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'free'})
    return m
