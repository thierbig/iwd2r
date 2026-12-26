"""0x597740 CInfCursor::SetToolTip (thiscall, void).

Evidence docs/evidence/597740.md (built here); survey task-224 row 4.
Exe body 0x597740..0x597c44 (ret 0x1C, 7 stack args, this=esi): derefs the
nStrRef REFERENCE and early-outs (tail 0x597c15) when [nStrRef] == -1;
inlines GetOptions (byte [game+0x449E], m_cOptions+0xB4 =
m_bHotkeysOnToolTips) to gate the hotkey lanes; per lane (hk1 word at
+0xA0 first, hk2 word at +0xA4 under `ch=='\\0' || ch==' '`) asserts the
index range (CUtil::UtilAssert 0x780C00, lines 0x5ce/0x5cf -- unreachable
here, indexes 0/-1), reads keymap[i] = byte [game+0x4514+i] inline,
maps it through CInfGame::sub_5A9780 0x5A9780, builds CString(ch) via
ctor(char,int) 0x7FA7C1 (push 1), and when keymapFlag[i] = byte
[game+0x4688+i] is set drives CTlkTable::Fetch 0x7941D0
(ecx=[chitin+0x1CAC], al == success; "CTRL-" ctor(const char*) 0x7FCC88 +
sret concat 0x7FCDFD on failure vs sret concat of &strRes.szText on
success).  Tail: strcmp(sKey, "") 0x7E7A54 -- the sKey param slot's raw
m_pchData VALUE is pushed (0x597b06 mov eax,[esp+0xa8]) -- wrap lane
0x597b1f: sret concat " ("+sKey 0x7FCED7, sret concat +" )" 0x7FCE63,
operator= 0x7FCD07 into the sKey slot; else-lane 0x597bad sKey = "" via
operator=(const char*) 0x7FCD57 from the 0x8C5CF8 empty static.  Then a
stack CString copy of sKey (copy ctor 0x7FC98F), the 4-arg
CInfToolTip::SetTextRef 0x598D30 call (ecx=esi+0x396 m_vcToolTip, callee
pops 0x10), field_A02 = pControl ([esi+0xa02] = [esp+0x9c]), inlined
SetTempCursor(101) = byte [game+0x1BA1] = 0x65, sKey destruct, ret 0x1C.

Ours (src/CInfCursor.cpp SetToolTip overload 2, // 0x597740): same shape
in source -- early return on nStrRef == -1; GetOptions()->m_bHotkeysOnToolTips
gate; per lane GetKeymap (NOTE: Uninline) + sub_5A9780 + CString(ch) +
m_pKeymapFlags[i] gate + GetTlkTable().Fetch(24638, strRes) with
"CTRL-"+sKey / strRes.szText+sKey arms; wrap `sKey = " (" + sKey + ")"` on
`sKey != ""` else sKey = ""; tail m_vcToolTip.SetTextRef(sKey, refs...)
+ field_A02 = pControl + SetTempCursor(101).  Same helper lattice,
factored differently (exe inlines GetOptions/GetKeymap/SetTempCursor and
the strRes default ctor; ours runs them out-of-line).

Stub net: ALL CString helper calls are ret-only no-ops on BOTH sides --
the real ops allocate through CRT malloc, which is stub-only in the emu,
and any real-vs-stubbed asymmetry would drift blob header bytes.  Blobs
are planted with a VC6 header (nRefs = -1 = locked) so no accidentally
real op ref-counts or frees.  Also ret-only both sides: sub_5A9780
(rets 0x41 -- drives the ch gate), Fetch (rets = set's success bit -- the
stub-ret FLIP s06/s07), SetTextRef, CSound ctor/dtor, UtilAssert
(insurance).  exe-only: strcmp as a REAL 'strcmp' action over live
memory (the wrap gate); ours' `sKey != ""` has no out-of-line operator!=
in this TU (map), the compare inlines.  Runs REAL on both sides: the
options/keymap/flag reads (exe inline, ours GetKeymap out-of-line), ours'
GetObjectGame/GetOptions/GetTlkTable/SetTempCursor, exe's inlined
SetTempCursor store [game+0x1BA1] = 0x65 -- m_tempCursor is 0x1BA1 on
both sides (header pins), so the one heap byte store lands identically.

Fixture: this = blk_alloc(0xA08) (no vptr needed -- no vcalls on this);
game = blk_alloc(0x4700) spanning 0x449E/0x4514/0x4688/0x1BA1; chitin via
the c572960 chain ([game+8] = game, [chitin global] = game+8-m_pObjectGame
offset; exe 0x1C54, ours resolved live from the build PDB).  ours offsets
resolve live via layout.our_offsets (CInfGame / CGameOptions /
CBaldurChitin); exe offsets are EXE_OFF literals.  args: nStrRef /
nSecondaryStrRef / nTertiaryStrRef are 'ref' cells (0x1234/0x5678/0x9ABC,
nStrRef -1 in s01), pControl and the hotkey words are 'val' cells, sKey
is a 'val' cell holding the planted blob pointer (exe ABI verified at
0x597b06; MSVC2022 passes the 4-byte class value the same way).

Sets (7): s01 early-out (-1); s02 no-hotkeys gate off; s03 gate on, empty
sKey -- strcmp equal skips the wrap; s04 wrap ("A" -- the strcmp flip);
s05 hk1 char lane (keymap[0]='A', flag off); s06 CTRL- lane (flag on,
Fetch ret 0); s07 fetch-success lane (Fetch ret 1 -- the stub-ret flip).
Verdicts came out plain EQUAL across all 7: ours' out-of-line
GetObjectGame/GetOptions/GetTlkTable/SetTempCursor calls are unstubbed
reals, so they never enter the stub call streams the comparison sees,
and the only kept writes are identical on both sides (field_A02 dword
0xBEEF at this+0xA02, the SetTempCursor byte 101 at game+0x1BA1); the
exe's SEH stack bookkeeping stays in the stack region and out of the
compare.
"""

import struct

# exe side of CInfGame/CBaldurChitin (literals fine); ours resolves live.
EXE_OFF = dict(options_bool=0x449E, keymap=0x4514, keyflag=0x4688,
               temp_cursor=0x1BA1, game_in_chitin=0x1C54)

CASE = {
    'name': 'CInfCursor::SetToolTip',
    'short': 'CInfCursor::SetToolTip',
    'exe': 0x597740,
    'ours': ('map', '?SetToolTip@CInfCursor@@QAEXABIPAVCUIControlBase@@FFVCString@@00@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA08,
    'members': (),
    'field_mapped': False,
    'extra': {
        'hkfetch_orig': 0x5A9780,
        'hkfetch_ours': ('map', '?sub_5A9780@CInfGame@@QAEDE@Z'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'ttset_orig': 0x598D30,
        'ttset_ours': ('map', '?SetTextRef@CInfToolTip@@QAEXVCString@@ABI11@Z'),
        'sndctor_orig': 0x7A8BB0,
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'snddtor_orig': 0x7A8E20,
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'scmp_orig': 0x7E7A54,
        'cs_copy_orig': 0x7FC98F,    # copy ctor, thiscall 1 arg
        'cs_copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cs_dflt_orig': 0x7FCC88,    # ctor(const char*)
        'cs_dflt_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cs_char_orig': 0x7FA7C1,    # ctor(char, int)
        'cs_char_ours': ('map', '??0CString@@QAE@DH@Z'),
        'cs_asg_orig': 0x7FCD07,     # operator=(const CString&)
        'cs_asg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cs_asgcstr_orig': 0x7FCD57,  # operator=(const char*)
        'cs_asgcstr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cs_cat_orig': 0x7FCDFD,     # sret operator+(const CString&, const CString&)
        'cs_cat_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'cs_catcstr_orig': 0x7FCED7,  # sret operator+(const char*, const CString&)
        'cs_catcstr_ours': ('map', '??H@YA?AVCString@@PBDABV0@@Z'),
        'cs_catip_orig': 0x7FCE63,   # sret operator+(const CString&, const char*)
        'cs_catip_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'cs_dtor_orig': 0x7FCC1A,
        'cs_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'cs_ctordflt_ours': ('map', '??0CString@@QAE@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def _first(v):
    e = v[0] if isinstance(v, (list, tuple)) and v else v
    if isinstance(e, tuple):
        e = e[0]
    return e


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    exe = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x4700)
    cells = {n: blk_alloc(4)
             for n in ('nstr', 'ctl', 'hk1', 'hk2', 'key', 'sec', 'ter')}

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('nStrRef', cells['nstr'], 4, 'ref'),
        ('pControl', cells['ctl'], 4, 'val'),
        ('hk1', cells['hk1'], 4, 'val'),
        ('hk2', cells['hk2'], 4, 'val'),
        ('sKey', cells['key'], 4, 'val'),
        ('nSecondaryStrRef', cells['sec'], 4, 'ref'),
        ('nTertiaryStrRef', cells['ter'], 4, 'ref'),
    ])

    if exe:
        off = EXE_OFF
    else:
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ig = layout.our_offsets(pdb, 'CInfGame')
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        cg = layout.our_offsets(pdb, 'CGameOptions')
        off = dict(options_bool=_first(ig['m_cOptions'])
                   + _first(cg['m_bHotkeysOnToolTips']),
                   keymap=_first(ig['m_pKeymap']),
                   keyflag=_first(ig['m_pKeymapFlags']),
                   temp_cursor=_first(ig['m_tempCursor']),
                   game_in_chitin=_first(cb['m_pObjectGame']))

    # c572960 chain: [chitin+game_in_chitin] resolves to game through
    # mapped memory -- [game+8] = game, chitin global = game+8-offset.
    m.uc.mem_write(game + 8, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side],
                   struct.pack('<I', game + 8 - off['game_in_chitin']))

    # live-memory plants, identical both sides (post-constructor bare
    # writes are outside the _build snapshots -- invisible to final_state,
    # precedent c572960 "writes kept 0/0").
    m.uc.mem_write(game + off['options_bool'],
                   bytes([1 if inp.get('options') else 0]))
    idx = inp.get('hk1', -1)
    if idx >= 0:
        m.uc.mem_write(game + off['keymap'] + idx,
                       bytes([ord(inp.get('keychar', 'A'))]))
        m.uc.mem_write(game + off['keyflag'] + idx,
                       bytes([1 if inp.get('flag') else 0]))

    # planted CString blobs, VC6 header {nRefs=-1 locked, nDataLength,
    # nAllocLength} then the bytes; pointer into the sKey 'val' cell.
    data = inp.get('key', '').encode() + b'\0'
    n = len(data)
    base = blk_alloc(12 + n)
    m.uc.mem_write(base, struct.pack('<iii', -1, n - 1, max(n - 1, 4)))
    m.uc.mem_write(base + 12, data)
    m.uc.mem_write(cells['key'], struct.pack('<I', base + 12))

    # reference cells
    m.uc.mem_write(cells['nstr'], struct.pack('<i', inp.get('nstr', 0x1234)))
    m.uc.mem_write(cells['sec'], struct.pack('<I', 0x5678))
    m.uc.mem_write(cells['ter'], struct.pack('<I', 0x9ABC))
    m.uc.mem_write(cells['ctl'], struct.pack('<I', 0xBEEF))
    m.uc.mem_write(cells['hk1'], struct.pack('<i', idx))
    m.uc.mem_write(cells['hk2'], struct.pack('<i', inp.get('hk2', -1)))

    def code(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code',
                'addr': addrs[key + '_' + side], 'conv': conv,
                'nargs': nargs, 'pop': pop, 'inline_ok': True,
                'default': {'ret': 0}}
        spec.update(kw)
        m.add_stub(spec)

    # semantic stubs (scripted rets where they drive branches)
    code('CInfGame::sub_5A9780', 'hkfetch', 'thiscall', 1, 4,
         rets=[0x41] * 2)
    code('CTlkTable::Fetch', 'fetch', 'thiscall', 2, 8,
         rets=[1 if inp.get('fetch') else 0] * 2)
    code('CInfToolTip::SetTextRef', 'ttset', 'thiscall', 4, 0x10)
    code('CSound::CSound', 'sndctor', 'thiscall', 0, 0)
    code('CSound::~CSound', 'snddtor', 'thiscall', 0, 0)
    code('CUtil::UtilAssert', 'assert', 'cdecl', 4, 0)
    # exe-only: the wrap gate as a REAL compare over live memory; ours'
    # `sKey != ""` inlines (no out-of-line operator!= in this TU).
    if exe:
        code('strcmp', 'scmp', 'cdecl', 2, 0, action='strcmp')
    # CString helper net: ret-only no-ops both sides (real ops malloc;
    # locked blobs make any accidental real op harmless).
    code('CString::CString(const CString&)', 'cs_copy', 'thiscall', 1, 4)
    code('CString::CString(const char*)', 'cs_dflt', 'thiscall', 1, 4)
    code('CString::CString(char, int)', 'cs_char', 'thiscall', 2, 8)
    code('CString::operator=(const CString&)', 'cs_asg', 'thiscall', 1, 4)
    code('CString::operator=(const char*)', 'cs_asgcstr', 'thiscall', 1, 4)
    # sret globals: exe callee-pops 0xC, ours __cdecl caller-pops.
    code('CString::operator+(CString, CString)', 'cs_cat', 'cdecl', 3,
         0xC if exe else 0)
    code('CString::operator+(const char*, CString)', 'cs_catcstr', 'cdecl',
         3, 0xC if exe else 0)
    code('CString::operator+(CString, const char*)', 'cs_catip', 'cdecl',
         3, 0xC if exe else 0)
    code('CString::~CString', 'cs_dtor', 'thiscall', 0, 0)
    # ours-only: the STR_RES local default-constructs its szText through
    # the compat out-of-line default ctor (exe inlines it).
    if not exe:
        code('CString::CString()', 'cs_ctordflt', 'thiscall', 0, 0)
    return m


SETS = {
    's01-early': dict(nstr=-1),
    's02-nohotkeys': dict(options=0, key=''),
    's03-empty-skip': dict(options=1, key=''),
    's04-wrap': dict(options=1, key='A'),
    's05-hk1char': dict(options=1, key='', hk1=0, keychar='A', flag=0),
    's06-ctrl': dict(options=1, key='', hk1=0, keychar='A', flag=1,
                     fetch=0),
    's07-fetchok': dict(options=1, key='', hk1=0, keychar='A', flag=1,
                        fetch=1),
}
