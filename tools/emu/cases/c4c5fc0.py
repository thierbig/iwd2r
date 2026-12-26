"""0x4C5FC0 CGameJournalEntry::UpdateTextDisplay(CUIControlTextDisplay* pText).

exe 0x4C5FC0 (disasm 4c5fc0-a.txt): pJournal = [g_pBaldurChitin +
0x1C6C] fetched INTERNALLY (0x4C6006-0x4C600B, same as ours -- the
outer signature matches ours exactly: thiscall, ONE stack arg pText
at [esp+0x90]), assert 130 on pJournal, assert 132 on pText, then
  GetCurrentTimeString(this->m_nTime (+4), 0x3E6C=15980, &sTime)
  0x54F1D0   -- static cdecl, caller cleans 0xC
  GetTlkTable().Fetch(this->m_strText (+0), &strRes) 0x7941D0
             -- receiver chitin+0x1CAC embedded m_cTlkTable
  UpdateTextForceColor(pJournal, pText, 0xC8C8, "%s", sTime.m_pchData)
  0x427EA0   -- exe pushes a DEAD leading arg0 (pJournal, never read
                by the callee body: fmt from arg3, va_start at arg4,
                assert on arg1) -- ours has 4 args; stubbed with
                per-side arity, recs aligned to (pText, rgb, fmt, va)
  switch (this->m_wType WORD +0xC): jmp [eax*4+0x4C61EC], table
  [0x4C60B2, 0x4C60BA, 0x4C60C2, 0x4C60D2, 0x4C60CA] -> colors
  [0x855B54]=0xFAFAFA / [0x855B58]=0xFFFFFF / [0x855B5C]=0xB4B4B4 /
  [0x855B60]=0xFFFFFF (read from the exe image: exactly ours' RGB
  literals 250,250,250 / 255,255,255 / 180,180,180 / 255,255,255).
  Slot 3 AND the >4 default both land on 0x4C60D2 = mov ebp,[esp+0x14]
  -- UNINITIALIZED local read, UB arm; ours' switch has no default
  either, so both sides leave rgbTextColor uninitialized.  Documented,
  NO set covers wType 3 or >4 (c4c70e0 UB-arm precedent).
  marker = [0x84C960] = 0xFFFFFFFF = ours' literal -1 (image read).
  DisplayString #1 0x4E20F0: (temp CString(""), strRes.szText,
  fg=[pText+0xA72], bg=switch color, marker, 0, 1)
  DisplayString #2 0x4E20F0: (temp CString(""), temp CString(""),
  fg=[pText+0xA72], bg=[pText+0xA7A], marker, 0, 1)
exit: temp dtors 0x7FCC1A, strRes.cSound dtor 0x7A8E20, strRes.szText
Free, sTime Free.  sTime/strRes are stack locals initialized inline
from the shared-empty CString global 0x8C1758 (no ctor call on the
exe side); ours ctors them via ??0CString@@QAE@XZ -- all ctor/dtor
stubs inline_ok invisible; the CString& arguments of DisplayString
are compared by CONTENT through the stub recs (stack addresses differ
per side, receiver/arg pointers masked by construction).

Deviations (both inside the stubbed callees, behavior-identical):
  1. UpdateTextForceColor exe arity 5 (dead arg0) vs ours 4 -- recs
     aligned; the dead arg0 is NOT compared.
  2. exe reads our COLORREF members at 0xA72/0xA7A; ours at live PDB
     offsets (c4c66f0 confirmed exe==ours layout for the entry; the
     pText offsets are resolved per side and planted at each side's
     own offset).

Sets:
  set1-type0      : wType 0 -> bg 0xFAFAFA, Fetch hits -> DisplayString
                    #1 text content, both calls run
  set2-type1      : wType 1 -> bg 0xFFFFFF
  set3-type2      : wType 2 -> bg 0xB4B4B4
  set4-type4      : wType 4 -> bg 0xFFFFFF
  set5-fetch-miss : Fetch misses -> DisplayString #1 text content ""
  set6-nojournal  : [chitin+m_pEngineJournal] = 0 -> assert 130
                    ("pJournal != NULL") noreturn both sides
  set7-notext     : pText = 0 -> assert 132 ("pText != NULL")
"""

import struct

EXE_ENGINE_JOURNAL = 0x1C6C    # CBaldurChitin::m_pEngineJournal
EXE_TLK_TABLE = 0x1CAC         # CBaldurChitin::m_cTlkTable (embedded)
EXE_LABEL_COLOR = 0xA72        # CUIControlTextDisplay::m_rgbLabelColor
EXE_TEXT_COLOR = 0xA7A         # CUIControlTextDisplay::m_rgbTextColor

SETS = {
    'set1-type0':      dict(wtype=0, hit=True,  text='A journal entry'),
    'set2-type1':      dict(wtype=1, hit=True,  text='Another entry'),
    'set3-type2':      dict(wtype=2, hit=True,  text='Quest updated'),
    'set4-type4':      dict(wtype=4, hit=True,  text='Area discovered'),
    'set5-fetch-miss': dict(wtype=0, hit=False, text='never shown'),
    'set6-nojournal':  dict(wtype=0, hit=True,  text='unused',
                            nojournal=True),
    'set7-notext':     dict(wtype=0, hit=True,  text='unused',
                            notext=True),
}

CASE = {
    'name': 'CGameJournalEntry::UpdateTextDisplay',
    'short': 'CGameJournalEntry-UpdateTextDisplay',
    'exe': 0x4C5FC0,
    'ours': ('map',
             '?UpdateTextDisplay@CGameJournalEntry@@'
             'QAEXPAVCUIControlTextDisplay@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournalEntry',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gcts_orig': 0x54F1D0,
        'gcts_ours': ('map',
                      '?GetCurrentTimeString@CTimerWorld@@'
                      'SAXIIAAVCString@@@Z'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'utf_orig': 0x427EA0,
        'utf_ours': ('map',
                     '?UpdateTextForceColor@CBaldurEngine@@'
                     'SAXPAVCUIControlTextDisplay@@IPBDZZ'),
        'disp_orig': 0x4E20F0,
        'disp_ours': ('map',
                      '?DisplayString@CUIControlTextDisplay@@'
                      'QAEPAU__POSITION@@ABVCString@@0IIHEE@Z'),
        # exe-only strRes/sTime/temp mechanics (docstring)
        'strc': 0x7A8BB0,    # CSound ctor (strRes.cSound)
        'strd': 0x7A8E20,    # CSound dtor
        'strf': 0x7FCC1A,    # CString dtor/Free
        'strpbd': 0x7FCC88,  # CString(LPCSTR) ctor for the "" temps
        # ours-only GetTlkTable + CString ctor/dtors
        'gtt': ('map', '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'oct': ('map', '??0CString@@QAE@XZ'),
        'opbd': ('map', '??0CString@@QAE@PBD@Z'),
        'odt': ('map', '??1CString@@QAE@XZ'),
        'soc': ('map', '??0CSound@@QAE@XZ'),
        'sod': ('map', '??1CSound@@UAE@XZ'),
    },
}


def _rd32(m, addr):
    return struct.unpack('<I', bytes(m.uc.mem_read(addr, 4)))[0]


def _w32(m, addr, val):
    m.uc.mem_write(addr, struct.pack('<I', val))


def _str(m, addr):
    """NUL-terminated content at addr (plain char*, no deref)."""
    out = b''
    for _ in range(256):
        c = bytes(m.uc.mem_read(addr + len(out), 1))
        if c == b'\x00':
            return out.decode('latin-1')
        out += c
    raise RuntimeError('unterminated string at 0x%x' % addr)


def _cstr(m, cstring_addr):
    """NUL-terminated content of the CString whose m_pchData is +0.

    ours' default-constructed CString keeps m_pchData = NULL where the
    exe chains to the shared-empty global -- both mean "", so NULL
    normalizes to "" and only CONTENT is compared.
    """
    ptr = _rd32(m, cstring_addr)
    if ptr == 0:
        return ''
    ptr = _rd32(m, cstring_addr)
    out = b''
    for _ in range(256):
        c = bytes(m.uc.mem_read(ptr + len(out), 1))
        if c == b'\x00':
            return out.decode('latin-1')
        out += c
    raise RuntimeError('unterminated CString at 0x%x' % ptr)


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [('pText', argcell, 4, 'val')])

    if side == 'orig':
        off_strtext, off_ntime, off_wtype = 0x0, 0x4, 0xC
        a_journal, a_tlk = EXE_ENGINE_JOURNAL, EXE_TLK_TABLE
        off_label, off_text = EXE_LABEL_COLOR, EXE_TEXT_COLOR
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_entry = layout.our_offsets(pdb, 'CGameJournalEntry')
        off_strtext = o_entry['m_strText'][0]
        off_ntime = o_entry['m_nTime'][0]
        off_wtype = o_entry['m_wType'][0]
        o_chitin = layout.our_offsets(pdb, 'CBaldurChitin')
        a_journal = o_chitin['m_pEngineJournal'][0]
        a_tlk = o_chitin['m_cTlkTable'][0]
        o_text = layout.our_offsets(pdb, 'CUIControlTextDisplay')
        off_label = o_text['m_rgbLabelColor'][0]
        off_text = o_text['m_rgbTextColor'][0]

    # chitin global -> chitin -> engine journal (assert target; NULL
    # in set6).  The tlk table offset is only consumed by the gtt
    # stub default ret (receiver masked at Fetch).
    chitin = blk_alloc(0x1CB0)
    j_obj = blk_alloc(0x450)
    _w32(m, addrs['chitin_' + side], chitin)
    _w32(m, chitin + a_journal,
         0 if inp.get('nojournal') else j_obj)

    # pText with the two COLORREF members the row reads
    ptext = blk_alloc(0xA80)
    _w32(m, ptext + off_label, 0x1A2B3C)
    _w32(m, ptext + off_text, 0x0D0E0F)

    # this: m_strText (strref for Fetch), m_nTime, m_wType (switch)
    _w32(m, this + off_strtext, 0x1234)
    _w32(m, this + off_ntime, 123456)
    _w32(m, this + off_wtype, inp['wtype'])

    # shared buffers, identical addresses on both sides (BLK_PTR
    # reset above); NO runtime bumps anywhere
    emptybuf = blk_alloc(8)
    m.uc.mem_write(emptybuf, b'\x00')
    timebuf = blk_alloc(8)
    m.uc.mem_write(timebuf, b'00:12\x00')
    textbuf = blk_alloc(64)
    m.uc.mem_write(textbuf, inp['text'].encode('ascii') + b'\x00')

    m.set_arg('pText', 0,
              struct.pack('<I', 0 if inp.get('notext') else ptext))

    # UtilAssert noreturn tripwire; expr cstr (arg 2) compared by
    # content, line/file/func masked to 0 (c4c70e0 verbatim)
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0],
                'arg_cstr': [False, False, True, False],
                'noreturn': True, 'default': {'ret': 0}})

    def rec_gcts(m2, raw):
        # GetCurrentTimeString(m_nTime, 15980, &sTime): record the two
        # value args; plant the fake time into sTime.m_pchData (+0).
        # Unlogged write -- &sTime is a per-side stack address.
        _w32(m2, raw[2], timebuf)
        return (0, [raw[0], raw[1]])

    m.add_stub({'name': 'gcts', 'kind': 'code',
                'addr': addrs['gcts_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': rec_gcts})

    def rec_fetch(m2, raw):
        # CTlkTable::Fetch(this, strref, STR_RES&): strref compared;
        # on hit plant the tlk text into strRes.szText.m_pchData (+0).
        # On miss szText keeps the shared-empty buffer (exe: image
        # global 0x8C1758 chain; ours: the oct stub below).
        if inp.get('hit'):
            _w32(m2, raw[2], textbuf)
        return (0, [raw[1]])

    m.add_stub({'name': 'fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': rec_fetch})

    # UpdateTextForceColor -- exe pushes a dead leading arg0 (pJournal,
    # never read by the callee body) then (pText, rgb, fmt, char* va);
    # ours has 4 args.  Recs aligned to (pText, rgb, fmt, string).
    if side == 'orig':
        def rec_utf(m2, raw):
            # args: [dead pJournal, pText, rgb, fmt char*, va char*]
            return (0, [raw[1], raw[2], _str(m2, raw[3]),
                        _str(m2, raw[4])])

        m.add_stub({'name': 'utf', 'kind': 'code', 'addr': addrs['utf_orig'],
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0,
                    'action': rec_utf})
    else:
        def rec_utf(m2, raw):
            # args: [pText, rgb, fmt char*, va char*]
            return (0, [raw[0], raw[1], _str(m2, raw[2]),
                        _str(m2, raw[3])])

        m.add_stub({'name': 'utf', 'kind': 'code', 'addr': addrs['utf_ours'],
                    'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                    'action': rec_utf})

    def rec_disp(m2, raw):
        # pText->DisplayString(&label, &text, fg, bg, marker, 0, 1):
        # CString& args compared by CONTENT (stack addresses differ
        # per side); colors/marker/flags compared by value.
        return (0, [raw[0], _cstr(m2, raw[1]), _cstr(m2, raw[2]),
                    raw[3], raw[4], raw[5], raw[6], raw[7]])

    m.add_stub({'name': 'disp', 'kind': 'code',
                'addr': addrs['disp_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1C, 'action': rec_disp})

    # construction/destruction mechanics: invisible inline_ok stubs
    if side == 'orig':
        for nm in ('strc', 'strd', 'strf'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})

        def rec_strpbd(m2, raw):
            # CString(LPCSTR) ctor for the "" temps: m_pchData := the
            # shared empty buffer (unlogged per-side stack write).
            # Returns this — ours' call sites push the ctor's EAX back
            # as the temporary's address (exe uses lea instead).
            _w32(m2, raw[0], emptybuf)
            return (raw[0], None)

        m.add_stub({'name': 'strpbd', 'kind': 'code', 'addr': addrs['strpbd'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'action': rec_strpbd, 'inline_ok': True})
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        tlk = layout.our_offsets(pdb, 'CBaldurChitin')['m_cTlkTable'][0]
        m.add_stub({'name': 'gtt', 'kind': 'code', 'addr': addrs['gtt'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    'default': {'ret': chitin + tlk}, 'inline_ok': True})

        def rec_oct(m2, raw):
            # ours' CString default/LPCSTR ctors for sTime, strRes and
            # the "" temps: m_pchData := the shared empty buffer.
            # Returns this — ours' call sites push the ctor's EAX back
            # as the temporary's address (exe uses lea instead,
            # e.g. 0x596277 push eax after call 0x40c928).
            _w32(m2, raw[0], emptybuf)
            return (raw[0], None)

        m.add_stub({'name': 'oct', 'kind': 'code', 'addr': addrs['oct'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': rec_oct, 'inline_ok': True})
        m.add_stub({'name': 'opbd', 'kind': 'code', 'addr': addrs['opbd'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'action': rec_oct, 'inline_ok': True})
        for nm in ('odt', 'soc', 'sod'):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'action': 'free', 'inline_ok': True})
    return m
