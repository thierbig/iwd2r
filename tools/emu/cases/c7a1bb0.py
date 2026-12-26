"""CVidFont::TextOutEx3d(const CString&, int, int, const CRect&, DWORD, BOOL)
(0x7A1BB0) -- 3d-accelerated text out with per-char FX render.

Shapes
------
exe   (vanilla iwd2.exe 0x7A1BB0): __thiscall ret 0x18 -- 6 stack args:
      (const CString& s @+4, int x @+8, int y @+0xC, const CRect& clip
      @+0x10, DWORD flags @+0x14, BOOL demanded @+0x18).  Prologue saves
      esi/ebx/edi.  Demand guard @0x7A1BC7: receiver [this+0xA8] (pRes),
      CResCell::Demand 0x77F4E0, eax==0 -> xor eax/eax, ret 0x18 (FALSE).
      Palette arm @0x7A1BD7 on m_bPaletteChanged [this+0xCC]==0:
      CVidPalette::SetPalette 0x7BF390 receiver this+8, args
      ([pRes+0x6A] m_pPalette, 0x100, word [0x85E848] low word = 0 =
      CVidPalette::TYPE_RESOURCE).  Else arm (any of [this+0x10]==0,
      [this+0x4EC]!=[this+0x4F8], [this+0x4F0]!=[this+0x4FC]):
      CVidFont::RealizePalette 0x793570 receiver this, TWO args (fg, bg).
      CVidPalette::Realize 0x7BF150 receiver this+8, FIVE args:
      (&CVidImage::rgbTempPal 0x9064F8, word [chitin+0x7EA] bpp,
      flags|1 (or al,1 @0x7A1C04), &this[0x2C] m_paletteAffects, 255).
      Char loop (ebp = index, len = [m_pchData-8], ebx = y, edi = x):
      ONE SequenceSet 0x7AE290 per char @0x7A1C88 (movzx dx, [str+ebp] /
      dec edx / push -- (BYTE)ch - 1 zero-extended); DBCS gate @0x7A1C96
      ([chitin+0x1A0] test, then IsDBCSLeadByte via IAT 0x8472AC):
      advance ebp and FrameSet 0x7ADFF0 ((BYTE)str[ebp]-1) else
      FrameSet(0); GetCurrentFrameSize 0x7AD800 @0x7A1CDE pushes 1
      (TRUE) + &size local; GetCurrentCenterPoint 0x7AD520 @0x7A1CEC
      pushes 1 + &pt local; SetRect via IAT 0x8474CC (x, y-pt.y,
      x+cx, y+cy-pt.y); IntersectRect via IAT 0x8474D0 (ret drives the
      render gate); IsRectEmpty via IAT 0x8474C0; FXClear block
      @0x7A1D5F: [chitin+0x924] != 0 -> size = dword [0x85DE54] * cy
      (FX_WIDTH 512), else cx*cy; receiver = [chitin+0x3C4] chain (0
      here), call 0x79D030 with (&CVideo3d::texImageData 0x907B20,
      size); Render3d 0x7C4E20 receiver this, 5 args (x+pt.x, y,
      &clip, 1, flags|1); x advance @0x7A1DD5 = cx + movsx word
      [0x85DD3C].  Epilogue: !demanded -> CResCell::Release 0x77F820;
      mov eax,1, ret 0x18.  Function ends 0x7A1E15; NOPs 0x7A1E16-1D.
ours  (src/CVidFont.cpp:1162 TextOutEx3d, map
      ?TextOutEx3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z): same
      callee set; /GS epilogue -> __security_check_cookie stub
      (ours-only, keep_eax).  Fixes applied this row (vs pre-fix ours):
      single SequenceSet((BYTE)ch - 1) per char (exe 0x7A1C88; ours had
      a double call: sign-extended char then ch+256 variant), and
      GetCurrentFrameSize/GetCurrentCenterPoint demanded flag TRUE
      (exe 0x7A1CDE/0x7A1CEC push 1; ours passed FALSE).  exe adds
      movsx word [0x85DD3C] to the x advance; word[0x85DD3C] = 0 at
      static init (probed), so the term is unobservable until written
      and no reconstructed global exists -- documented, not modeled.

Fixture notes
-------------
* ours' CVidFont/CChitin/CResCell member offsets are IDENTICAL to the
  exe literals (probed via layout.nested_offset and asserted in
  _build_offsets): m_cPalette 0x8, (m_cPalette,m_pPalette) 0x10,
  m_paletteAffects 0x2C, pRes 0xA8, m_bPaletteChanged 0xCC, rgb fields
  0x4EC/0x4F0/0x4F8/0x4FC, gate 0x1A0, (cVideo,m_nBpp) 0x7EA,
  (cVideo,field_13A) 0x924, CResCell::m_pPalette 0x6A.  No
  offset-divergence masks anywhere (unlike the CVidInf case).
* All real callees are stubbed BOTH sides and compared: Demand,
  Release, CVidFont::RealizePalette (2 args), CVidPalette::SetPalette
  (3 args; receiver this+8 both sides), CVidPalette::Realize (5 args;
  arg1 rgbTempPal masked -- per-image global addresses differ:
  exe 0x9064F8 vs ours' map address), SequenceSet/FrameSet (SHORT
  params masked 0xFFFF at width -- VC6 pushes sub-dword params with
  dead high-word garbage), GetCurrentFrameSize/GetCurrentCenterPoint
  (arg0 &stack-local masked; rets_writes plants size/point contents
  through the slot-0 pointer), FXClear (declared cdecl pop 8 BOTH
  sides: the exe call site is really a thiscall with receiver
  [chitin+0x3C4]->+4 chain, but that chain reads 0 unplanted and
  ours' static SAX member is genuine cdecl, so dropping the receiver
  keeps both records comparable; arg1 texImageData masked --
  per-image global), Render3d (5 args, fully compared).
* exe-only USER32 calls (SetRect 0x8474CC, IntersectRect 0x8474D0,
  IsRectEmpty 0x8474C0) hook the IAT slots ('kind':'iat') and are
  inline_ok: compat/win_types.h inlines all three in ours, so the exe
  records are exempt, but the IntersectRect/IsRectEmpty rets still
  DRIVE exe control flow and are scripted per set to match ours' real
  inline rect math (clip-exclude set flips both).
* IsDBCSLeadByte IS compared both sides: exe hooks IAT slot 0x8472AC
  (stdcall pop 4), ours stubs its own platform impl
  ?IsDBCSLeadByte@@YAHE@Z (cdecl); same per-call rets sequence.
* CString planted in MFC layout on both sides (data at m_pchData-8
  length read).  rClip planted as a 16-byte CRect passed by ref.
* rgbTempPal / texImageData globals are never dereferenced (Realize
  and FXClear are stubs) -- only their addresses enter records, and
  both are masked.
* Flip proof: Demand rets [dret] (demand-fail vs demand-gate),
  IntersectRect/IsRectEmpty rets (clip-exclude), IsDBCSLeadByte
  rets [0,1] (dbl-byte) -- each drives control flow; --verbose shows
  the divergent-then-convergent paths.
"""

from pathlib import Path

import layout

TRIPWIRE = 0x51510010
PAL_CONST = 0x5AF00A6A   # planted CResCell::m_pPalette value
PAL_CONST2 = 0x5AF00A10  # planted CVidPalette::m_pPalette value

# exe sizes planted through GetCurrentFrameSize/GetCurrentCenterPoint.
SIZE_CX = 10
SIZE_CY = 16
PT_X = 3
PT_Y = 8

_EXE_OFFS = {
    'f1a0': 0x1A0,   # CChitin::field_1A0 (DBCS gate)
    'bpp': 0x7EA,    # CChitin::cVideo::m_nBpp (word)
    'f924': 0x924,   # CChitin::cVideo::field_13A (FX width branch)
    'mcpal': 0x8,    # CVidFont::m_cPalette
    'mppal': 0x10,   # CVidFont::m_cPalette::m_pPalette
    'aff': 0x2C,     # CVidFont::m_paletteAffects
    'pres': 0xA8,    # CVidFont::pRes
    'palchg': 0xCC,  # CVidFont::m_bPaletteChanged
    'fg': 0x4EC,     # m_rgbForegroundColor
    'bg': 0x4F0,     # m_rgbBackgroundColor
    'pfg': 0x4F8,    # m_rgbPaletteForegroundColor
    'pbg': 0x4FC,    # m_rgbPaletteBackgroundColor
    'respal': 0x6A,  # CResCell::m_pPalette
}

CASE = {
    'name': 'textoutex3d',
    'short': 'TextOutEx3d',
    'exe': 0x7A1BB0,
    'ours': ('map', '?TextOutEx3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x600,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'realpalfont_ours': ('map', '?RealizePalette@CVidFont@@QAEXII@Z'),
        'setpal_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize_ours': ('map', '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'gfsize_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'gcenter_ours': ('map', '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'fxclear_ours': ('map', '?FXClear@CVidInf@@SAXPAXH@Z'),
        'render3d_ours': ('map', '?Render3d@CVidCell@@QAEHHHABVCRect@@EI@Z'),
        'isdbcs_orig': 0x8472AC,  # USER32!IsDBCSLeadByte IAT slot
        'isdbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
        'setrect_orig': 0x8474CC,     # USER32!SetRect IAT slot
        'ixrect_orig': 0x8474D0,      # USER32!IntersectRect IAT slot
        'clipempty_orig': 0x8474C0,   # USER32!IsRectEmpty IAT slot
        'scc_ours': ('map', '@__security_check_cookie@4'),
    },
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        offs = dict(_EXE_OFFS)
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {
            'f1a0': layout.nested_offset(pdb, 'CChitin', ('field_1A0',)),
            'bpp': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp')),
            'f924': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13A')),
            'mcpal': layout.nested_offset(pdb, 'CVidFont', ('m_cPalette',)),
            'mppal': layout.nested_offset(pdb, 'CVidFont', ('m_cPalette', 'm_pPalette')),
            'aff': layout.nested_offset(pdb, 'CVidFont', ('m_paletteAffects',)),
            'pres': layout.nested_offset(pdb, 'CVidFont', ('pRes',)),
            'palchg': layout.nested_offset(pdb, 'CVidFont', ('m_bPaletteChanged',)),
            'fg': layout.nested_offset(pdb, 'CVidFont', ('m_rgbForegroundColor',)),
            'bg': layout.nested_offset(pdb, 'CVidFont', ('m_rgbBackgroundColor',)),
            'pfg': layout.nested_offset(pdb, 'CVidFont', ('m_rgbPaletteForegroundColor',)),
            'pbg': layout.nested_offset(pdb, 'CVidFont', ('m_rgbPaletteBackgroundColor',)),
            'respal': layout.nested_offset(pdb, 'CResCell', ('m_pPalette',)),
        }
        for k, v in _EXE_OFFS.items():
            assert offs[k] == v, f'{k}: ours {offs[k]:#x} != exe {v:#x}'
    _OFFS[side] = offs
    return offs


BASE = dict(
    text=b'AB', demanded=1, dret=1, palchg=0,
    fg=0x000000FF, bg=0x00F0F0F0, palnull=0,  # lint: ok (COLORREF value, not an address)
    clip=(0, 0, 200, 200), ixret=1, clipempty=0,
    gate=0, dbcs=[0, 0], f924=0, bpp=32, x=12, y=34, flags=0x20,
)

SET_LIST = [
    dict(key='happy', **BASE),
    # !bDemanded -> Demand + Release bookkeeping around the full body.
    dict(BASE, key='demand-gate', demanded=0),
    # FLIP: Demand returns 0 -> early FALSE, no further calls.
    dict(BASE, key='demand-fail', demanded=0, dret=0),
    # m_bPaletteChanged arm 1, palette matches -> no RealizePalette.
    dict(BASE, key='pal1-skip', palchg=1, fg=0x11223344, bg=0x55667788),
    # FLIP-adjacent: fg != palette fg -> RealizePalette(fg, bg) fires.
    dict(BASE, key='pal1-realize', palchg=1, fg=0x000000FF, pfg=0x000000EE),
    # m_cPalette::m_pPalette NULL -> OR-arm forces RealizePalette.
    dict(BASE, key='pal1-nullpal', palchg=1, palnull=1),
    # Disjoint clip -> IntersectRect/IsRectEmpty flip to empty -> no FXClear.
    dict(BASE, key='clip-exclude', clip=(100, 100, 100, 100), ixret=0, clipempty=1),
    # field_13A arm: FXClear size = cy * FX_WIDTH(512) instead of cx*cy.
    dict(BASE, key='g924', f924=1, bpp=16),
    # DBCS lead byte 0x81: IsDBCS rets [0,1] flip mid-string; 3 seq, 2 frames.
    dict(BASE, key='dbl-byte', gate=1, dbcs=[0, 1], text=b'A\x81B'),
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def _plant_cstring(m, buf, obj, data):
    # MFC CString: CStringData {nRefs, nDataLength, nAllocLength, data};
    # m_pchData = buf+12 puts nDataLength at m_pchData-8 (exe's length
    # read and compat/mfc_string.h Header()->nDataLength agree).
    from struct import pack
    m.uc.mem_write(buf + 4, pack('<I', len(data)))
    m.uc.mem_write(buf + 12, data + b'\x00')
    m.uc.mem_write(obj, pack('<I', buf + 12))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)
    is_orig = side == 'orig'

    CH = blk_alloc(0x1000)   # fake CChitin (g_pChitin target)
    this = blk_alloc(0x600)  # fake CVidFont
    pres = blk_alloc(0x100)  # fake CResCell
    fvt = blk_alloc(0x100)   # fake this-vtable (tripwire)
    strb = blk_alloc(0x20)   # CString data buffer
    cs_a2 = blk_alloc(8)     # a2 CString object (arg, passed by ref)
    clip = blk_alloc(0x10)   # rClip CRect (arg, passed by ref)
    # 'val' args: machine.py pushes the DWORD READ from addr, so each value
    # needs its own 4-byte block (both sides allocate the same sequence).
    vx = blk_alloc(4)
    vy = blk_alloc(4)
    vflags = blk_alloc(4)
    vdem = blk_alloc(4)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [
            ('pstr', cs_a2, 4, 'ref'),
            ('x', vx, 4, 'val'),
            ('y', vy, 4, 'val'),
            ('rclip', clip, 0x10, 'ref'),
            ('flags', vflags, 4, 'val'),
            ('demanded', vdem, 4, 'val'),
        ],
    )
    m.uc.mem_write(vx, pack('<I', inp['x'] & 0xFFFFFFFF))
    m.uc.mem_write(vy, pack('<I', inp['y'] & 0xFFFFFFFF))
    m.uc.mem_write(vflags, pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.uc.mem_write(vdem, pack('<I', inp['demanded'] & 0xFFFFFFFF))

    # fake this-vtable: nothing dispatches through it; tripwire fill so an
    # accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt))

    m.uc.mem_write(CH + offs['f1a0'], pack('<I', inp['gate']))
    m.uc.mem_write(CH + offs['bpp'], pack('<H', inp['bpp']))
    m.uc.mem_write(CH + offs['f924'], pack('<I', inp['f924']))
    gp = addrs['gpchitin_orig'] if is_orig else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    m.uc.mem_write(this + offs['pres'], pack('<I', pres))
    m.uc.mem_write(pres + offs['respal'], pack('<I', PAL_CONST))
    m.uc.mem_write(this + offs['palchg'], pack('<I', inp['palchg']))
    m.uc.mem_write(this + offs['fg'], pack('<I', inp['fg']))
    m.uc.mem_write(this + offs['bg'], pack('<I', inp['bg']))
    m.uc.mem_write(this + offs['pfg'], pack('<I', inp.get('pfg', inp['fg'])))
    m.uc.mem_write(this + offs['pbg'], pack('<I', inp.get('pbg', inp['bg'])))
    m.uc.mem_write(this + offs['mppal'],
                   pack('<I', 0 if inp['palnull'] else PAL_CONST2))
    l, t, r, b = inp['clip']
    m.uc.mem_write(clip, pack('<4I', l, t, r, b))

    _plant_cstring(m, strb, cs_a2, inp['text'])

    # CResCell::Demand / Release -- the demand gate (FLIP via dret).
    m.add_stub({
        'name': 'CResCell::Demand()',
        'kind': 'code',
        'addr': 0x77F4E0 if is_orig else addrs['demand_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'rets': [inp['dret']],
        'default': {'ret': 1},
    })
    m.add_stub({
        'name': 'CResCell::Release()',
        'kind': 'code',
        'addr': 0x77F820 if is_orig else addrs['release_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # CVidFont::RealizePalette(fg, bg) -- two args, fully compared.
    m.add_stub({
        'name': 'CVidFont::RealizePalette(uint, uint)',
        'kind': 'code',
        'addr': 0x793570 if is_orig else addrs['realpalfont_ours'],
        'conv': 'thiscall',
        'nargs': 2,
        'pop': 8,
        'arg_masks': [None, None, None],
        'default': {'ret': 0},
    })

    # CVidPalette::SetPalette(pal, 256, TYPE_RESOURCE) -- receiver this+8
    # on both sides (offsets match), args fully compared.
    m.add_stub({
        'name': 'CVidPalette::SetPalette(RGBQUAD*, int, WORD)',
        'kind': 'code',
        'addr': 0x7BF390 if is_orig else addrs['setpal_ours'],
        'conv': 'thiscall',
        'nargs': 3,
        'pop': 12,
        'arg_masks': [None, None, None, None],
        'default': {'ret': 0},
    })

    # CVidPalette::Realize(rgbTempPal, bpp, flags|1, &affects, 255) --
    # arg1 masked: per-image global addresses (exe 0x9064F8 vs ours' map).
    m.add_stub({
        'name': 'CVidPalette::Realize(PALETTEENTRY*, int, WORD, CVIDIMG_PALETTEAFFECT*, uint)',
        'kind': 'code',
        'addr': 0x7BF150 if is_orig else addrs['realize_ours'],
        'conv': 'thiscall',
        'nargs': 5,
        'pop': 20,
        'arg_masks': [None, 0, None, None, None, None],
        'default': {'ret': 0},
    })

    # SequenceSet / FrameSet -- SHORT param masked at width.
    for nm, ex, key in (
        ('CVidCell::SequenceSet(short)', 0x7AE290, 'seqset_ours'),
        ('CVidCell::FrameSet(short)', 0x7ADFF0, 'frameset_ours'),
    ):
        m.add_stub({
            'name': nm,
            'kind': 'code',
            'addr': ex if is_orig else addrs[key],
            'conv': 'thiscall',
            'nargs': 1,
            'pop': 4,
            'arg_masks': [None, 0xFFFF],
            'default': {'ret': 0},
        })

    # GetCurrentFrameSize(&size, TRUE) / GetCurrentCenterPoint(&pt, TRUE):
    # arg0 &stack-local masked; rets_writes materializes the contents
    # through the slot-0 pointer (cx/cy and pt.x/pt.y) -- one entry PER
    # call (the engine exhausts to none, and a later char with no write
    # would read size (0,0), emptying its rect and dropping its FXClear).
    m.add_stub({
        'name': 'CVidCell::GetCurrentFrameSize(CSize&, BOOLEAN)',
        'kind': 'code',
        'addr': 0x7AD800 if is_orig else addrs['gfsize_ours'],
        'conv': 'thiscall',
        'nargs': 2,
        'pop': 8,
        'arg_masks': [None, 0, None],
        'rets_writes': [[(0, [(SIZE_CX, 4), (SIZE_CY, 4)])]] * 4,
        'default': {'ret': 1},
    })
    m.add_stub({
        'name': 'CVidCell::GetCurrentCenterPoint(CPoint&, BOOLEAN)',
        'kind': 'code',
        'addr': 0x7AD520 if is_orig else addrs['gcenter_ours'],
        'conv': 'thiscall',
        'nargs': 2,
        'pop': 8,
        'arg_masks': [None, 0, None],
        'rets_writes': [[(0, [(PT_X, 4), (PT_Y, 4)])]] * 4,
        'default': {'ret': 1},
    })

    # CVidInf::FXClear(texImageData, size) -- stack contract differs per
    # side: exe callee pops its 2 args (0x7A1DB5 call, no esp fix after),
    # ours' static FXClear is cdecl and the caller cleans (add esp,8 at
    # the call site), so ours' stub pops NOTHING (double cleanup would
    # drift ESP up into the frame and the next call's pushes would
    # clobber the locals, CString& included).  arg1 per-image global
    # masked; arg2 size COMPARED (proves field_13A: cx*cy vs cy*512).
    m.add_stub({
        'name': 'CVidInf::FXClear(void*, int)',
        'kind': 'code',
        'addr': 0x79D030 if is_orig else addrs['fxclear_ours'],
        'conv': 'cdecl',
        'nargs': 2,
        'pop': 8 if is_orig else 0,
        'arg_masks': [0, None, None],
        'default': {'ret': 0},
    })

    # CVidCell::Render3d(x+pt.x, y, &clip, 1, flags|1) -- fully compared.
    m.add_stub({
        'name': 'CVidCell::Render3d(int, int, const CRect&, BOOL, DWORD)',
        'kind': 'code',
        'addr': 0x7C4E20 if is_orig else addrs['render3d_ours'],
        'conv': 'thiscall',
        'nargs': 5,
        'pop': 20,
        'arg_masks': [None] * 6,
        'default': {'ret': 0},
    })

    # IsDBCSLeadByte -- COMPARED both sides (exe IAT slot vs ours' own
    # platform impl); per-call rets sequence drives the DBCS advance.
    m.add_stub({
        'name': 'IsDBCSLeadByte(BYTE)',
        'kind': 'iat' if is_orig else 'code',
        'addr': addrs['isdbcs_orig'] if is_orig else addrs['isdbcs_ours'],
        'conv': 'stdcall' if is_orig else 'cdecl',
        'nargs': 1,
        'pop': 4 if is_orig else 0,
        'arg_masks': [None, 0xFF],
        'rets': inp['dbcs'],
        'default': {'ret': 0},
    })

    # exe-only USER32 rect helpers: IAT hooks, inline_ok (ours inlines
    # all three in compat/win_types.h), rets scripted per set to mirror
    # ours' real inline math (clip-exclude flips IntersectRect/IsRectEmpty).
    m.add_stub({
        'name': 'USER32!SetRect',
        'kind': 'iat',
        'addr': addrs['setrect_orig'],
        'conv': 'stdcall',
        'nargs': 5,
        'pop': 20,
        'inline_ok': True,
        'default': {'ret': 1},
    })
    m.add_stub({
        'name': 'USER32!IntersectRect',
        'kind': 'iat',
        'addr': addrs['ixrect_orig'],
        'conv': 'stdcall',
        'nargs': 3,
        'pop': 12,
        'inline_ok': True,
        'default': {'ret': inp['ixret']},
    })
    m.add_stub({
        'name': 'USER32!IsRectEmpty',
        'kind': 'iat',
        'addr': addrs['clipempty_orig'],
        'conv': 'stdcall',
        'nargs': 1,
        'pop': 4,
        'inline_ok': True,
        'default': {'ret': inp['clipempty']},
    })

    # ours-only /GS epilogue.
    if not is_orig:
        m.add_stub({
            'name': '__security_check_cookie',
            'kind': 'code',
            'addr': addrs['scc_ours'],
            'conv': 'cdecl',
            'nargs': 0,
            'pop': 0,
            'rets': [0],
            'keep_eax': True,
            'inline_ok': True,
        })

    # tripwire: any accidental dispatch through a fake vtable lands here.
    m.add_stub({
        'name': 'TRIPWIRE',
        'kind': 'code',
        'addr': TRIPWIRE,
        'conv': 'cdecl',
        'nargs': 0,
        'pop': 0,
        'inline_ok': True,
        'default': {'ret': 0},
    })

    return m
