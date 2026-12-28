"""c4e66e0 -- CIcon::RenderIcon (exe 0x4E66E0).

Differential emu case: drives both lanes over the icon renderer --
CIcon::RenderIcon is a STATIC member (cdecl, 12 stack args, `ret 0x30`
at 0x4E6D13; real extent 0x4E66E0..0x4E6D16).  It builds two frame
CVidCells (vcIcon @F+0x110, vcNumber @F+0x34, F = final-frame esp),
gates the whole body on `cResIcon != ""` (op!= 0x78AB40, "" literal
0x8C5CF8, je 0x4E6CC2 teardown), SetResRefs vcIcon through BOTH
CResHelper subobjects (cell 0x4428A0 @0x4E6755 + bah 0x442990
@0x4E6765), and when the CELL helper's pRes (F+0x1B8 = helper
this+4, CResHelper layout bLoading/pRes/cResRef per src/CRes.h:68)
is non-null stores `pRes->[0x7E] = op==("",)[eax]` @0x4E6784-0x4E678C,
re-checks pRes (je 0x4E6CC2) and runs the body: SequenceSet(1)
@0x4E6799, FrameSet(0), the dwRenderFlags arm (dwFlags&0x1 ->
TINT_DISABLED bit; dwFlags&0x2 -> TINT_INVALID bit; else rgbTint!=0
-> SetTintColor 0x7ACD60 + TINT bit), centering off
ICON_SIZE_SM/LG statics, Render 0x7AEAD0 + assert 0x780C00 ("bResult",
@0x4E68AE), the wCount digit loop (Render + assert @0x4E69BF per
digit), the bForceCount single digit (assert @0x4E6AAF), and the
wSecondCount/bForceSecondCount arm (Format("%d") 0x7FAEE8 @0x4E6C38,
exe-INLINED GetLength `mov ecx,[esp+0x1C]; mov eax,[ecx-8]`
@0x4E6C3D, per-char FrameSet(digit-'0') + Render + assert @0x4E6CA5
+ x += 5*size).  Teardown 0x4E6CC2: CString_Destruct 0x7FCC1A +
two CVidCell dtors 0x7AD0F0.

Fixture:
  - Both CVidCells live in the FRAME on both sides -> every stub
    receiver normalizes to STACK* (machine._norm), so construction
    order + per-receiver arg lanes carry the identity, not addresses.
  - THE BODY GATE: the helpers' pRes is planted by callable actions.
    exe 0x4428A0/0x442990 are replaced (the real inlined CResHelper
    plumbing would run the whole GetResObject/Request chain); the
    action writes [ecx+4] = B (a bump blob) -- receiver-relative,
    since ECX is never a stack slot and rets_writes cannot reach it.
    ours' SetResRef
    '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z' gets the symmetric
    action at the PDB-resolved pRes offset.  The exe's site-1 store
    `mov [pRes+0x7E],eax` is a REAL instruction against the planted
    pRes (CResCell::m_bCacheHeader, src/CResCell.h:34 +0x7E).  ours
    keeps the identical store inside its real CVidCell::SetResRef
    (`pRes->m_bCacheHeader = m_header.GetResRef() == ""`, guarded by
    `pRes != NULL`, src/CVidCell.cpp:4481) -- the exe merely inlined
    that tail into RenderIcon after each 0x442990 call (VC6), so ours'
    stub hand-emulates the store on EVERY SetResRef call: [B+0x7E] = 1.
  - FETCH LEG SUPPRESSION: every op==("") 0x78ABB0 returns 1
    (inline_ok, exe-only) so each site takes the assign leg
    (op=(const char*) 0x78AD40, inline_ok) and clears its pRes cell;
    op==(const CResRef&) 0x40F940 returns 1 so `jne 0x4E6BD3` skips
    the null/CancelRequest arm; GetResObject 0x786DF0 returns 0 so
    the Request leg never runs.  Guard cells: the line-31 store block
    reads F+0x1B8 (its cell-helper recv F+0x1B4 +4, planted by the
    0x4428a0 stub), the line-74/99 blocks read F+0xDC (their cell
    recv F+0xD8 +4), and the lone line-116 call has NO cell helper
    before it -> its guard reads an unplanted F+0xDC and skips.
    Net: one [B+0x7E]=1 per executed SetResRef call on ours' side;
    exe side stores at line-31 plus the first-loop pair arm, so
    second-loop-only sets demote to EQUAL(state) kept 1/2 with
    identical final state (stub-lane artifact, named in evidence).
  - op!= cannot be a COMPARED stub: the "" literal differs per side
    (0x8C5CF8 vs ours') -- c43f000 doctrine.  inline_ok BOTH sides,
    per-set default ret drives the gate; the cResRef ARG block is
    still planted symmetric ("NUMBER"/empty) so ours' real op!= (if
    ours inlines it) decides identically.
  - CString plumbing (c4c7600/c427b60 doctrine): sNumber's default
    ctor is ours-only inline_ok (exe inlines the 0x8C1758 empty
    static store); Format 0x7FAEE8 (AFX_CDECL, this = stack slot 0)
    and ours' private thiscall FormatPrintf
    '?FormatPrintf@CString@@AAAXPBDZZ' are COMPARED under one name,
    fmt pinned by arg_cstr and the char arg at WORD width; one
    callable action per side plants the new m_pchData through
    raw[0] (pushed this / ECX respectively) and returns the default
    decoded record, and
    the CStringData blob (nDataLength @+4, chars @+12) is planted at
    the same bump address on both sides -- GetLength then reads
    nDataLength FOR REAL on both sides (exe inline, ours compat
    header) and the digit loop iterates over real bytes.
  - asserts: CUtil::UtilAssert noreturn, c59bf30 shape (line/file/
    module masked, expression string pinned).  ours' UTIL_ASSERT
    __LINE__ is our line number, so the int line is masked.
  - Set7 flips Render's ret to 0 -> assert "bResult" noreturn on both
    sides; run_case compares the terminations (the control-flow-
    driving stub-ret proof).

Note: 0x7ACD60 is CVidImage::SetTintColor (src/CVidImage.cpp:124) --
src/CAIObjectType.cpp:1972 carries a stale duplicate address comment
claiming CAIObjectType::SetRadius; the exe call context here (the
dwRenderFlags tint arm, immediately before Render) proves SetTintColor
(CAIObjectType is another lane; noted, not edited).

Sets: empty-bail (op!= FALSE -> teardown only), happy (all counts 0),
flags1/flags2 (dwRenderFlags arm bits through Render's arg lane),
tint (SetTintColor arm), wcount (12 -> two digits), forcecount (one
digit), second42 (Format "42" -> two chars), forcesecond (Format "0"
-> one char), render-fail (Render ret 0 -> assert); the *-double sets;
and since the second read (2026-12-28): nores (pRes NULL body gate),
wcount100 / wcount65535 / wcount100-double (later loop rounds: the
skip arm 0x4E6978 and 3-5 rounds), wcount-second,
wcount100-second-double, second65535 (x chained from the stack loop,
5 second digits), and the in-loop assert arms wcount-fail-digit,
force-fail-digit, second-fail-digit, wcount100-fail-digit.  Expected
verdicts: all EQUAL (state writes are the two pRes words + the
[B+0x7E] flag, symmetric).

Second read 2026-12-28 (function read start to end against
src/CIcon.cpp:21-141): every store, call and branch has its statement
in ours; no difference found.  NOT TESTED here, said honestly:
  - CVidCell::SetResRef is a stub on both sides (ours whole, the exe's
    two helper calls 0x4428A0/0x442990).  At the seconds site the exe
    INLINES CResHelper<CResCell,1000>::SetResRef (0x4E6AE0-0x4E6BD2:
    op== -> CancelRequest arm -> GetResObject -> Request/cResRef= );
    in every set 0x40F940 answers "equal", so only the jump at
    0x4E6AF3 runs.  Ours' CResHelper::SetResRef body (src/CRes.h:93)
    never runs in this case.
  - CVidCell::Render / SequenceSet / FrameSet / SetTintColor /
    CString::Format are call records only.
"""
import struct
from pathlib import Path

import layout

TRIPWIRE = 0x51510010

CASE = {
    'name': 'CIcon::RenderIcon',
    'short': 'CIcon::RenderIcon',
    'exe': 0x4E66E0,
    # static member: SAXH... cdecl, no this, caller never pops (ret 0x30).
    'ours': ('map',
             '?RenderIcon@CIcon@@SAXHABVCPoint@@ABVCSize@@ABVCRect@@'
             'ABVCResRef@@HIGHGHI@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        # COMPARED pairs (call records compared both sides)
        'ctor_orig': 0x7ACD70,
        'ctor_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'dtor_orig': 0x7AD0F0,
        'dtor_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'render_orig': 0x7AEAD0,
        'render_ours': ('map',
                        '?Render@CVidCell@@UAEHHHHABVCRect@@PAVCVidPoly@@HIH@Z'),
        'tint_orig': 0x7ACD60,
        'tint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
        'format_orig': 0x7FAEE8,
        'format_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'strd_orig': 0x7FCC1A,
        'strd_ours': ('map', '??1CString@@QAE@XZ'),
        # absorbed pairs / one-sided helpers (see Fixture)
        'resne_orig': 0x78AB40,
        'resne_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'setrr_orig': 0x4428A0,
        'setrr_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        'strc0_ours': ('map', '??0CString@@QAE@XZ'),
        # exe ICON_SIZE_SM statics live in BSS (zero-filled in the image), so
        # the emu exe side reads cx=cy=0 while ours' image carries the real
        # {32,32}; the exe's global ctor writes both dwords (mov eax,0x20 /
        # mov [0x8d7e38],eax / mov [0x8d7e3c],eax), so 32 is the true value
        # on both sides — preseed it (image-globals lane, see Fixture).
        'icon_sm_orig': 0x8D7E38,
        'icon_sm_ours': ('map', '?ICON_SIZE_SM@CIcon@@2VCSize@@B'),
        # Same image-globals lane: LAST/FIRST_DIGIT_OFFSET are BSS statics
        # too. The exe's global ctor writes them with mov eax,0x19 /
        # mov [0x8d7e68],eax / mov [0x8d7e6c],eax (file 0xe66a0) and
        # mov eax,0x2 / mov [0x8d7e60],eax / mov [0x8d7e64],eax
        # (file 0xe66b0) — {25,25} and {2,2}, matching ours' static
        # values, so preseed both sides.
        'lastoff_orig': 0x8D7E68,
        'lastoff_ours': ('map', '?LAST_DIGIT_OFFSET@CIcon@@2VCPoint@@B'),
        'firstoff_orig': 0x8D7E60,
        'firstoff_ours': ('map', '?FIRST_DIGIT_OFFSET@CIcon@@2VCPoint@@B'),
        # ours' CString default ctor is out-of-line (??0CString@@QAE@XZ) and
        # stubbed here, so m_pchData is never planted; the exe inlines its
        # ctor. Give ours' stub EmptyData() so later inlined GetLength reads
        # a valid header (see Fixture).
        'strempty_ours': ('map', '?g_empty@?A0xc673dd27@@3UEmptyStringStorage@1@A'),
    },
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        offs = {'dbl': 0xD6}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        # ours' CVidCell inherits pRes from CResHelper<CResCell,1000>;
        # resolve through the PDB, never a literal.
        try:
            pres = layout.nested_offset(pdb, 'CVidCell', ('pRes',))
        except Exception:
            pres = layout.our_offsets(pdb, 'CVidCell')['pRes'][0]
        offs = {'pres': pres,
                'dbl': layout.our_offsets(pdb, 'CVidCell')['m_bDoubleSize'][0]}
    _OFFS[side] = offs
    return offs


def _helper_action(B):
    # exe CResHelper::SetResRef shape: [recv+4] = pRes (CResHelper
    # bLoading @+0 / pRes @+4).  Absorbed lane (rec None): the state
    # write is the point, the call record is not compared.
    def act(mach, raw):
        mach.uc.mem_write(raw[0] + 4, struct.pack('<I', B))
        mach._rec_write(raw[0] + 4, 4, B)
        return 0, None
    return act


def _ours_setresref_action(B, poff, dbloff):
    # ours CVidCell::SetResRef: [recv+pRes_off] = pRes, then the body's
    # own store (`pRes->m_bCacheHeader = m_header.GetResRef() == ""`,
    # src/CVidCell.cpp:4481, m_bCacheHeader = CResCell+0x7E per
    # src/CResCell.h:34).  The exe inlines that same guarded store into
    # RenderIcon after every 0x442990 call (stores @0x4e678b/0x4e6921/
    # 0x4e6c0b), so the stub mirrors it per call: [B+0x7E] = 1 (op==""
    # stubs return 1).  In second-loop-only sets the exe's lone line-116
    # copy skips (guard cell F+0xDC unplanted) -> kept 1/2 EQUAL(state).
    def act(mach, raw):
        recv = raw[0]
        mach.uc.mem_write(recv + poff, struct.pack('<I', B))
        mach._rec_write(recv + poff, 4, B)
        # m_bDoubleSize = bDoubleSize; the exe stores it inline.  Read back
        # by the Render stub, so a wrong size flag shows there.
        mach.uc.mem_write(recv + dbloff, struct.pack('<I', raw[2]))
        if B:
            mach.uc.mem_write(B + 0x7E, struct.pack('<I', 1))
            mach._rec_write(B + 0x7E, 4, 1)
        return 0, None
    return act


def _render_action(spec, dbloff, rets):
    # The rClip content and the cell's m_bDoubleSize are part of what Render
    # draws; both live in the frame, so their addresses alone say nothing.
    # `rets` is the per-call return sequence (the callable action returns
    # before machine.py's 'rets' script, so the script lives here): a set
    # with [1, 0] lets the main Render pass and the first digit Render fail,
    # which is the only way into the three in-loop assert arms.
    state = {'i': 0}

    def act(mach, raw):
        rec = list(mach._rec_args(spec, raw))
        rec.append(tuple(struct.unpack('<iiii', mach.uc.mem_read(raw[4], 16))))
        rec.append(struct.unpack('<I', mach.uc.mem_read(raw[0] + dbloff, 4))[0])
        i = state['i']
        state['i'] = i + 1
        return (rets[i] if i < len(rets) else 0), rec
    return act


def _format_action(spec, chars):
    # exe CString::Format is AFX_CDECL: this = first STACK arg, caller
    # cleans (pop 0).  ours' private FormatPrintf is __thiscall: this
    # comes in ECX and the callee pops its two stack args (pop 8).  One
    # action serves both: raw[0] is the CString either way; write the
    # new m_pchData through it and return the DEFAULT decoded record
    # (via the captured spec) so the call still compares.
    def act(mach, raw):
        this = raw[0]
        mach.uc.mem_write(this, struct.pack('<I', chars))
        mach._rec_write(this, 4, chars)
        return 0, mach._rec_args(spec, raw)
    return act


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)
    is_orig = side == 'orig'
    a = lambda n: addrs[n + '_' + side]
    p = lambda f, *vs: struct.pack(f, *vs)

    # bump blob B: the planted pRes target for every helper on both
    # sides (identical allocation sequence -> identical address).
    # nores: the helpers hand back no resource (pRes stays NULL) -- the
    # exe's body gate `cmp [esp+0x1b8],edi; je 0x4e6cc2` (0x4E678E) and
    # ours' `if (vcIcon.pRes != NULL)`; nothing but the ctors/dtors runs.
    B = 0 if inp.get('nores') else blk_alloc(0x100)
    blob42 = blk_alloc(0x20)   # CStringData for the Format result
    a1 = blk_alloc(4)
    pos = blk_alloc(8)
    size = blk_alloc(8)
    rect = blk_alloc(16)
    resref = blk_alloc(12)
    c_dbl = blk_alloc(4)
    c_flags = blk_alloc(4)
    c_wcount = blk_alloc(4)
    c_force = blk_alloc(4)
    c_wsecond = blk_alloc(4)
    c_force2 = blk_alloc(4)
    c_tint = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'cdecl', 0, 0,
        [('a1', a1, 4, 'val'),
         ('pos', pos, 8, 'ref'),
         ('size', size, 8, 'ref'),
         ('rrect', rect, 16, 'ref'),
         ('resref', resref, 12, 'ref'),
         ('dbl', c_dbl, 4, 'val'),
         ('flags', c_flags, 4, 'val'),
         ('wcount', c_wcount, 4, 'val'),
         ('force', c_force, 4, 'val'),
         ('wsecond', c_wsecond, 4, 'val'),
         ('force2', c_force2, 4, 'val'),
         ('tint', c_tint, 4, 'val')],
    )
    w = m.uc.mem_write

    w(a1, p('<i', inp['a1']))
    w(pos, p('<ii', 5, 7))
    w(size, p('<ii', inp['w'], inp['h']))
    w(rect, p('<iiii', 0, 0, 100, 80))
    if inp['empty']:
        w(resref, b'\0' * 12)
    else:
        w(resref, b'NUMBER\0' + b'\0' * 5)
    w(c_dbl, p('<I', inp['dbl']))        # bDoubleSize
    w(c_flags, p('<I', inp['flags']))    # dwFlags
    w(c_wcount, p('<I', inp['wcount']))  # wCount (word, zero-high)
    w(c_force, p('<I', inp['force']))    # bForceCount
    w(c_wsecond, p('<I', inp['wsecond']))  # wSecondCount
    w(c_force2, p('<I', inp['force2']))  # bForceSecondCount
    w(c_tint, p('<I', inp['tint']))      # rgbTint

    # CStringData blob: {nRefs=0, nDataLength=ln @+4, nAllocLength=0,
    # chars @+12}; m_pchData = blob42+12 puts nDataLength at chars-8
    # (exe's inlined GetLength and ours' compat Header() agree).
    num = inp['num']
    w(blob42 + 4, p('<I', len(num)))
    w(blob42 + 12, num.encode('latin-1') + b'\0')

    # ICON_SIZE_SM = {32,32} on both sides (exe global-ctor value; see extras)
    sm = a('icon_sm')
    w(sm, p('<I', 32))
    w(sm + 4, p('<I', 32))

    # LAST/FIRST_DIGIT_OFFSET likewise (exe ctor: 0x19/0x19 and 2/2)
    last = a('lastoff')
    w(last, p('<I', 25))
    w(last + 4, p('<I', 25))
    first_off = a('firstoff')
    w(first_off, p('<I', 2))
    w(first_off + 4, p('<I', 2))

    # -- COMPARED: CVidCell lifecycle + drawing (c79e550 shapes) -------
    m.add_stub({'name': 'CVidCell::CVidCell()', 'kind': 'code',
                'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::~CVidCell()', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': 0}})
    for nm, key in (('CVidCell::SequenceSet(short)', 'seqset'),
                    ('CVidCell::FrameSet(short)', 'frameset')):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': a(key),
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, 0xFFFF], 'default': {'ret': 0}})
    # CVidCell::Render(int,int,int,int,const CRect&,CVidPoly*,uint,int,uint)
    # -- THE FLIP stub: set render-fail flips the DEFAULT ret to 0, so the
    # main Render fails -> assert "bResult" noreturn on both sides
    # (termination compare).  Every Render call in a set returns the same
    # value (no rets script: rets would exhaust to 0 from the second call,
    # injecting a mid-loop failure the real callee never shows).
    rspec = {'name': 'CVidCell::Render(int,int,int,int,const CRect&,'
             'CVidPoly*,uint,int,uint)', 'kind': 'code',
             'addr': a('render'), 'conv': 'thiscall', 'nargs': 8,
             'pop': 32, 'arg_masks': [None] * 9,
             'default': {'ret': inp['render']}}
    rrets = inp.get('rets') or [inp['render']] * 64
    rspec['action'] = _render_action(rspec, offs['dbl'], rrets)
    m.add_stub(rspec)
    # CVidImage::SetTintColor(COLORREF) -- fires only in the tint arm.
    m.add_stub({'name': 'CVidImage::SetTintColor(COLORREF)', 'kind': 'code',
                'addr': a('tint'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None], 'default': {'ret': 0}})
    # CString::Format("%d", wSecondCount) -- SAME spec on both sides.
    # MSVC compiles a varargs member fn as __cdecl: exe's AFX_CDECL
    # Format (0x7FAEE8) and ours' private FormatPrintf (mangled AAAX
    # but prologue `mov ecx,[ebp+8]` = this from STACK slot 0, plain
    # `ret`) have the identical stack shape this,fmt,vararg.  ours
    # materializes the vararg through compat::detail::FormatArg<
    # unsigned short&> (thunk 0x41e94d -> 0x508ce0, caller-pops, the
    # caller's `add $0x10,%esp` cleans it) before pushing the WORD
    # value.  fmt pinned as cstr, char at WORD width; the action
    # plants m_pchData through raw[0] on both sides and returns the
    # default decoded record.
    fspec = {'name': 'CString::Format(LPCSTR,...)', 'kind': 'code',
             'addr': a('format'),
             'conv': 'cdecl',
             'nargs': 3,
             'pop': 0,
             'arg_masks': [None, None, 0xFFFF],
             'arg_cstr': [False, True, False],
             'action': _format_action(None, blob42 + 12),
             'default': {'ret': 0}}
    fspec['action'] = _format_action(fspec, blob42 + 12)
    m.add_stub(fspec)
    # CString dtor -- COMPARED: exactly one per side (c427b60 shape).
    m.add_stub({'name': 'CString::~CString()', 'kind': 'code',
                'addr': a('strd'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}})
    # CUtil::UtilAssert -- noreturn (c59bf30 shape); ours' __LINE__
    # differs, so the int line is masked; the expression string pins.
    m.add_stub({'name': 'CUtil::UtilAssert(int,const char*,const char*,'
                'const char*)', 'kind': 'code', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 16, 'noreturn': True,
                'arg_masks': [0, 0, None, 0],
                'arg_cstr': [False, False, True, False],
                'default': {'ret': 0}})

    # -- absorbed: op!= gate (c43f000 doctrine; per-set ret) -----------
    m.add_stub({'name': 'CResRef::operator!=(LPCSTR)', 'kind': 'code',
                'addr': a('resne'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'inline_ok': True,
                'default': {'ret': inp['ne']}})

    # -- absorbed: SetResRef with the pRes plant (Fixture) -------------
    m.add_stub({'name': 'SetResRef cell [0x4428a0]', 'kind': 'code',
                'addr': 0x4428A0, 'side': 'orig',
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None] * 4, 'inline_ok': True,
                'action': _helper_action(B), 'default': {'ret': 0}})
    m.add_stub({'name': 'SetResRef bah [0x442990]', 'kind': 'code',
                'addr': 0x442990, 'side': 'orig', 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None] * 4, 'inline_ok': True,
                'action': _helper_action(B), 'default': {'ret': 0}})
    if not is_orig:
        m.add_stub({'name': 'CVidCell::SetResRef(...)', 'kind': 'code',
                    'addr': addrs['setrr_ours'],
                    'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                    'arg_masks': [None] * 5, 'inline_ok': True,
                    'action': _ours_setresref_action(B, offs['pres'],
                                                     offs['dbl']),
                    'default': {'ret': 0}})
        # ours-only singles (exe inlines / pre-GS VC6; c427b60 shapes)
        empty = addrs['strempty_ours']

        def _strc0_action(mach2, raw):
            # The stubbed ??0CString@@QAE@XZ never plants m_pchData while
            # the exe inlines its ctor; plant EmptyData() (= &g_empty.
            # terminator, header is 12 bytes) so later inlined GetLength
            # reads a real header instead of stack garbage.
            mach2.uc.mem_write(raw[0], struct.pack('<I', empty + 12))
            mach2._rec_write(raw[0], 4, empty + 12)
            return 0, None

        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': addrs['strc0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'action': _strc0_action,
                    'default': {'ret': 0}})
        m.add_stub({'name': '@__security_check_cookie@4', 'kind': 'code',
                    'addr': addrs['scc_ours'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'arg_masks': [None], 'rets': [0],
                    'keep_eax': True, 'inline_ok': True})

    if is_orig:
        # exe-only inline helpers: the op== fast paths steer every site
        # down the assign leg (see Fixture -- one [pRes+0x7E] store per
        # call), the temp ctor/op= plumbing of the four SetResRef sites,
        # and the never-taken fetch chain (GetResObject ret 0 keeps the
        # Request leg -- the only site-4 pRes-cell writer -- dead).
        for nm, ex, cv, na, po, masks, ret in (
            ('CResRef::operator== [0x78abb0]', 0x78ABB0, 'thiscall', 1, 4,
             [None, 0], 1),
            ('CResRef::operator== [0x40f940]', 0x40F940, 'thiscall', 1, 4,
             [None, None], 1),
            ('CResRef::CResRef(LPCSTR) [0x78a990]', 0x78A990, 'thiscall',
             1, 4, [None, 0], 0),
            ('CResRef::operator=(LPCSTR) [0x78ad40]', 0x78AD40, 'thiscall',
             1, 4, [None, 0], 0),
            ('CResRef::CResRef(const CString&) [0x78a970]', 0x78A970,
             'thiscall', 1, 4, [None, None], 0),
            ('CDimm::GetResObject [0x786df0]', 0x786DF0, 'thiscall', 3, 12,
             [None] * 4, 0),
            ('CRes::Request [0x77e610]', 0x77E610, 'thiscall', 0, 0,
             [None], 0),
            ('CRes::CancelRequest [0x77e370]', 0x77E370, 'thiscall', 0, 0,
             [None], 0),
            ('CResCell::Release [0x77f820]', 0x77F820, 'thiscall', 0, 0,
             [None], 0),
        ):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': ex, 'conv': cv,
                        'nargs': na, 'pop': po, 'arg_masks': masks,
                        'inline_ok': True, 'default': {'ret': ret}})

    m.add_stub({'name': 'TRIPWIRE (unseeded vtable slot)', 'kind': 'func',
                'addr': TRIPWIRE, 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})

    return m


SET_LIST = [
    # op!= FALSE (empty cResRef): straight to teardown 0x4E6CC2.
    {'key': 'empty-bail', 'a1': 0, 'w': 16, 'h': 24, 'empty': 1, 'ne': 0,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # happy: body runs, no digits, no second count, Render succeeds.
    {'key': 'happy', 'a1': 1, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # dwFlags & 1 -> TINT_DISABLED bit through Render's arg lane.
    {'key': 'flags1', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 1, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # dwFlags & 2 -> TINT_INVALID bit.
    {'key': 'flags2', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 2, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0x12345678, 'num': '0', 'render': 1},
    # rgbTint arm: SetTintColor fires (flags stay clear).
    {'key': 'tint', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 4, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0x00FF00FF, 'num': '0', 'render': 1},
    # wCount 12 -> two digits (units first), two Render/assert skips.
    {'key': 'wcount', 'a1': 0, 'w': 32, 'h': 48, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 12, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # bForceCount with wCount 0 -> exactly one digit-0 round.
    {'key': 'forcecount', 'a1': 1, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 1, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # wSecondCount 42 -> Format, GetLength 2, FrameSet('4'-'0'),('2'-'0').
    {'key': 'second42', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 42,
     'force2': 0, 'tint': 0, 'num': '42', 'render': 1},
    # bForceSecondCount with wSecondCount 0 -> Format "0", one char.
    {'key': 'forcesecond', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 1, 'tint': 0, 'num': '0', 'render': 1},
    # The double-size mode: every offset scales, except the forced single
    # digit's (0x4E6A67) and the second count's y (0x4E6C6F).
    {'key': 'forcecount-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 0, 'wcount': 0, 'force': 1, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    {'key': 'wcount-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 0, 'wcount': 12, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    {'key': 'second-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 42,
     'force2': 0, 'tint': 0, 'num': '42', 'render': 1},
    {'key': 'force-both-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 0, 'wcount': 0, 'force': 1, 'wsecond': 42,
     'force2': 0, 'tint': 0, 'num': '42', 'render': 1},
    # RET-FLIP PROOF: Render ret 0 -> UtilAssert "bResult" noreturn
    # on both sides; run_case compares the terminations.
    {'key': 'render-fail', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 0},
    # -- second read 2026-12-28: the body gate and the later loop rounds --
    # nores: SetResRef found no resource -> pRes NULL -> straight to the
    # teardown at 0x4E678E (no SequenceSet, no Render).
    {'key': 'nores', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 12, 'force': 1, 'wsecond': 42,
     'force2': 1, 'tint': 0, 'num': '42', 'render': 1, 'nores': 1},
    # wCount 100: round 1 draws nothing (nFrame 0 while wRemaining 10 --
    # the skip arm 0x4E6978) but still steps x back; rounds 2, 3 draw 0, 1.
    {'key': 'wcount100', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 100, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # the largest WORD: five rounds (5 3 5 5 6).
    {'key': 'wcount65535', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 65535, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    {'key': 'wcount100-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0, 'ne': 1,
     'dbl': 1, 'flags': 0, 'wcount': 100, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1},
    # both counts: the seconds start where the stack loop left x.
    {'key': 'wcount-second', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 12, 'force': 0, 'wsecond': 42,
     'force2': 0, 'tint': 0, 'num': '42', 'render': 1},
    {'key': 'wcount100-second-double', 'a1': 0, 'w': 80, 'h': 90, 'empty': 0,
     'ne': 1, 'dbl': 1, 'flags': 0, 'wcount': 100, 'force': 0, 'wsecond': 65535,
     'force2': 0, 'tint': 0, 'num': '65535', 'render': 1},
    {'key': 'second65535', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 65535,
     'force2': 0, 'tint': 0, 'num': '65535', 'render': 1},
    # in-loop asserts: main Render passes, the first digit Render fails.
    # wcount12: assert "bResult" line 193 (0x4E69BF); forcecount: line 205
    # (0x4E6AAF); second42: line 217 (0x4E6CA5).
    {'key': 'wcount-fail-digit', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 12, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1, 'rets': [1, 0]},
    {'key': 'force-fail-digit', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 1, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1, 'rets': [1, 0]},
    {'key': 'second-fail-digit', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0, 'ne': 1,
     'dbl': 0, 'flags': 0, 'wcount': 0, 'force': 0, 'wsecond': 42,
     'force2': 0, 'tint': 0, 'num': '42', 'render': 1, 'rets': [1, 0]},
    # wcount100 with [1,0]: the skipped round draws nothing, so the first
    # drawn digit (round 2) is Render call 2 -> assert line 193.
    {'key': 'wcount100-fail-digit', 'a1': 0, 'w': 16, 'h': 24, 'empty': 0,
     'ne': 1, 'dbl': 1, 'flags': 0, 'wcount': 100, 'force': 0, 'wsecond': 0,
     'force2': 0, 'tint': 0, 'num': '0', 'render': 1, 'rets': [1, 0]},
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'}
        for s in SET_LIST}
