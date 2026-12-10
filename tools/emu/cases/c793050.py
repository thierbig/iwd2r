"""0x793050 CVidFont::GetFontHeight (evidence docs/evidence/793050.md).

Sibling of c792fb0 (GetBaseLineHeight) with two deltas: the cached-height
member is m_nFontHeight and GetFrameSize is called with nSequence = 1.
Both sides: compare g_pChitin->m_sFontName against "" -- if non-empty and
!m_bFontSet, SetTextFontEx(CVIDINF_SURFACE_BACK = 0, NULL); then if
m_nFontHeight != -1 return it; otherwise fall to the resource path:
pRes == NULL -> UTIL_ASSERT(FALSE) + return -1, else
CVidCell::GetFrameSize(1, 0, &size, bDemanded) and return (SHORT)size.cy.

Sets drive every reachable arm: font-name set x {m_bFontSet 0/1} x height
{42, 0, -2, 32767, -1} (early returns + fall-through) and the empty-name
path, with bDemanded passed through to GetFrameSize's fourth arg.

Fixture notes:
- The font name compares through each side's own CString representation, and
  BOTH compares are real image code here: the exe's static-CRT strcmp
  (0x7E7A54) and ours' out-of-line CString::Compare (mfc_string.cpp --
  MSVC emitted an inlined byte-compare loop, no strcmp import to stub).
  Both read just the data pointer and the chars, so one shape-free block is
  planted for both sides at the same address (header bytes below the data
  pointer are unread by either compare; the byte at ptr-1 stays mapped for
  the exe's VC6 backing).  The data pointer is written to the chitin block
  at BOTH the exe's frozen m_sFontName offset 0x2E8 (src/CChitin.h comment,
  decompile +0x2e8) and ours' live nested_offset(pdb, 'CChitin',
  ('m_sFontName',)) -- a union plant so either side's read sees the same
  pointer and the compared window is identical.
- pRes is NOT in CASE['members']: exe_offsets_dir cannot walk the
  CResHelper<CResCell, 1000> template base, so run.py would reject the case.
  It is planted raw at the exe's frozen 0xA8 (decompile [this+0xa8]) and
  ours' live nested_offset(pdb, 'CVidFont', ('pRes',)), union-planted like
  the font-name pointer (c52f760 plants CResHelper members the same way).
- Stub waivers, none hiding a ported-logic diff:
  - SetTextFontEx stubbed BOTH sides: the full video-stack body is its own
    row; the stub writes nothing, so the post-call m_nFontHeight read
    sees the planted value identically on both sides.  Args (0, NULL)
    compare in full.
  - CVidCell::GetFrameSize stubbed BOTH sides (its own row): writes
    (cx, cy) through the OUT CSize& caller-stack slot (stack writes are
    exempt from final_state) and returns TRUE; &CSize is per-side stack, the
    other three args compare in full -- including nSequence = 1, which is
    the row's delta from GetBaseLineHeight.
  - ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in VC6).
- NOT driven: the pRes == NULL assert arm (font name empty or early-return
  missed with no resource) -- CUtil::UtilAssert 0x780C00 is
  __declspec(noreturn) on ours and dies as a termination, while the exe
  decompile shows a return -1 after it; c4022e0 precedent.  pRes is planted
  non-NULL in every set here.
"""

import struct

CASE = {
    'name': 'CVidFont::GetFontHeight',
    'short': 'VidFont::GetFontHeight',
    'exe': 0x793050,
    'ours': 'CVidFont::GetFontHeight',
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,     # exe sizeof (packed(2)); ctx['our_end'] enlarges
    'members': ('m_bFontSet', 'm_nFontHeight'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'stfe_orig': 0x793390,          # frozen: CVidFont::SetTextFontEx
        'stfe_ours': ('map', 'CVidFont::SetTextFontEx'),
        'gfs_orig': 0x7ADD80,           # frozen: CVidCell::GetFrameSize
        'gfs_ours': ('map', 'CVidCell::GetFrameSize'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',       # movsx'd SHORT on both sides
}

FONTNAME_OFF_EXE = 0x2E8     # frozen: src/CChitin.h /* 02E8 */, decompile +0x2e8
PRES_OFF_EXE = 0xA8          # frozen: decompile [this+0xa8]


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    off = ctx['off'][side]

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)
    fakeres = blk_alloc(0x20)              # non-NULL pRes pointee (unread)
    strblk = blk_alloc(0x40)
    data = strblk + 16                     # chars; byte at data-1 stays mapped

    bd = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bDemanded', bd, 4, 'val')])
    m.set_arg('bDemanded', 0, struct.pack('<I', inp['bd']))

    # font name: one shape-free block both sides; only the pointer and the
    # chars are read, and BOTH compares are real image code (ours'
    # out-of-line CString::Compare, exe static CRT strcmp).
    content = inp['fontname'].encode()
    m.uc.mem_write(data - 8, struct.pack('<II', len(content), 0x40))
    m.uc.mem_write(data, content + b'\x00')
    our_fontname = layout.nested_offset(ctx['pdb'], 'CChitin', ('m_sFontName',))
    m.uc.mem_write(chitin + FONTNAME_OFF_EXE, struct.pack('<I', data))
    m.uc.mem_write(chitin + our_fontname, struct.pack('<I', data))   # union
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # pRes union plant (template base: raw offsets, see docstring)
    pres = PRES_OFF_EXE if side == 'orig' else \
        layout.nested_offset(ctx['pdb'], 'CVidFont', ('pRes',))
    m.uc.mem_write(this + PRES_OFF_EXE, struct.pack('<I', fakeres))
    m.uc.mem_write(this + pres, struct.pack('<I', fakeres))          # union

    m.set_this(off['m_bFontSet'], struct.pack('<I', inp['fontset']))
    m.set_this(off['m_nFontHeight'], struct.pack('<h', inp['height']))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CVidFont::SetTextFontEx', addrs['stfe_' + side], 'thiscall', 2, 8,
         default={'ret': 1})
    stub('CVidCell::GetFrameSize', addrs['gfs_' + side], 'thiscall', 4, 16,
         masks=[None, None, 0, None],
         default={'ret': 1, 'writes': [[2, [(inp['cx'], 4), (inp['cy'], 4)]]]})
    if side == 'ours':
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': 0}, inline_ok=True)
    return m


SETS = {
    # arm A: non-empty font name; a1 proves the SetTextFontEx gate on
    # m_bFontSet == 0, a2 the fall-through with bDemanded = 1 passed
    # through, a3-a5 the early returns (0 / negative / SHORT max),
    # a6 SetTextFontEx + fall-through together.
    'a1-fontset0-h42':     dict(fontname='GARAMOND', fontset=0, height=42,
                                bd=0, cx=111, cy=77),
    'a2-fontset1-h-1-bd1': dict(fontname='GARAMOND', fontset=1, height=-1,
                                bd=1, cx=7, cy=-2),
    'a3-fontset1-h0':      dict(fontname='GARAMOND', fontset=1, height=0,
                                bd=0, cx=111, cy=77),
    'a4-fontset1-h-2':     dict(fontname='GARAMOND', fontset=1, height=-2,
                                bd=0, cx=111, cy=77),
    'a5-fontset1-h-max':   dict(fontname='GARAMOND', fontset=1, height=32767,
                                bd=0, cx=111, cy=77),
    'a6-fontset0-h-1':     dict(fontname='GARAMOND', fontset=0, height=-1,
                                bd=0, cx=9, cy=12345),
    # arm B: empty font name -- the whole font branch is skipped (no
    # SetTextFontEx even with m_bFontSet == 0), straight to pRes/GetFrameSize.
    'b1-empty-font-gfs':   dict(fontname='', fontset=0, height=-1,
                                bd=0, cx=111, cy=77),
    # not driven: empty name + pRes NULL -> UTIL_ASSERT(FALSE) noreturn on
    # both sides (see docstring).
}
