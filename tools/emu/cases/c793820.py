"""emu case 0x793820 CVidFont::TextOut
(ours ?TextOut@CVidFont@@QAEHABVCString@@PAGHHHABVCRect@@IH@Z).

BOOL CVidFont::TextOut(const CString& sString, WORD* pSurface,
LONG lPitch, int x, int y, const CRect& rClip, DWORD dwFlags,
BOOL bDemanded) -- thiscall, ret 0x20.  Per-char blit renderer:
per byte of the string it drives CVidCell::SequenceSet twice, then
FrameSet (with the DBCS trail-byte stepping), reads the current frame
size / center point, intersects the character rect with rClip, and
calls the virtual CVidCell::Render(WORD* ...) overload at
x + center.x / max(y, center.y), advancing x by size.cx.  On entry it
Demand()s the cell resource (unless bDemanded), notifies
CChitin::FontRectOutline, refreshes m_cPalette from the cell palette
when m_bPaletteChanged is clear, and Realize()s m_cPalette into
rgbTempPal (with m_paletteAffects + dwFlags when flags != 0); on exit
it Release()s the resource (unless bDemanded).

exe listing 0x793820..0x793A70: pSurface NULL -> FALSE 0x793824;
!bDemanded ([esp+0x6c]) && !pRes->Demand() -> FALSE 0x793837 (Demand
0x77f4e0, receiver-only thiscall, plain ret); FontRectOutline =
`call [g_pChitin vtable+0x54]` 0x79385d; m_bPaletteChanged [this+0xCC]
-> SetPalette(m_pPalette [pRes+0x6A], 0x100, TYPE_RESOURCE) 0x7bf390
(garbage-high word push 0x793878); Realize 0x7bf150 -- flags==0 lane
`xor ecx,ecx; mov cx,[g_pChitin+0x7EA]` clean bpp, affects NULL,
flags 0; flags!=0 lane affects = [this+0x2C] and garbage-high bpp
`mov dx,[g_pChitin+0x7EA]` -- common push 0x9064f8 rgbTempPal; loop
0x7938eb..: (1) SequenceSet((BYTE)(b - 1)), (2) SequenceSet((SHORT)b +
(b < 0 ? 0x100 : 0) - 1), (3) [g_pChitin+0x1A0] && IsDBCSLeadByte
(IAT 0x8472ac) -> index++ + FrameSet((BYTE)trail - 1), (4)
GetCurrentFrameSize(&size, TRUE) 0x7ad800 / GetCurrentCenterPoint(&pt,
TRUE) 0x7ad520, (5) rChar = (x, y-pt.y, x+size.cx, y+size.cy-pt.y),
IntersectRect (IAT 0x8474d0) 0x7939b1 + IsRectEmpty (IAT 0x8474c0)
0x7939dc gates, Render = `call dword ptr [edx + 4]` 0x793a32 with 8
pushes (pSurface, lPitch, x+pt.x, max(y,pt.y), rClip, TRUE, dwFlags,
&CPoint(0, max(pt.y-y,0))), x += size.cx; Release 0x77f820
(receiver-only), eax = 1, ret 0x20.

ours (src/CVidFont.cpp:382..457) is the same shape (Demand 0x82cc34
and Release 0x82ce22 are CResCell::Demand/Release -- receiver-only on
both sides; FontRectOutline [vtable+0x54] 0x82cc49).  ours computes
the rChar clip entirely inline (cmov min/max + emptiness `jle` guards
0x82cd80..0x82cdbb -- no IntersectRect/IsRectEmpty imports), so the
planted rects must genuinely intersect for ours to render in sync with
the stubbed exe gate.  FINDING (layout, not fixed here): the virtual
dispatch slot for Render(WORD*...) diverges -- exe `call [edx+4]`
0x793a32 vs ours `call [edx+0xc]` 0x82ce00 (ours CVidCell vftable
0xc7eb08 puts the WORD*-overloads in a different order than the exe).
Vtable order is class layout: BLOCKED-LAYOUT, absorbed by per-side
entries in the synthetic vtable below (orig vt+4 / ours vt+0xC, same
stub name, args recorded EQUAL).

Fixture:
- this = zero-filled 0x500 block, [this] = synthetic vtable (Render
  stub, kind 'iat'), [this+0xA8] = pRes block, [pRes+0x6A] = palette
  block (SetPalette arg1, never derefed).
- [g_pChitin] -> 0x800 chitin block, [chit+field_1A0] = inp['dbcs']
  (exe 0x1A0 / ours layout-resolved), [chit+bpp] = 16 (exe 0x7EA /
  ours nested ('cVideo','m_nBpp')), [chit] = synthetic CChitin vtable
  (FontRectOutline stub at vt2+0x54, both sides same slot).
- CString object cell: [cso] = m_pchData = sdata, [sdata-8] = len,
  sdata = inp['text'] bytes.  rClip cell planted (0,0,200,200) --
  dereferenced by ours' inline intersection.
- CVidCell members stubbed on both sides (exe literal / ours map):
  SequenceSet / FrameSet (thiscall 1/4, SHORT arg masked 0xFFFF),
  GetCurrentFrameSize / GetCurrentCenterPoint (thiscall 2/8, &size /
  &pt per-side stack cells -> mask, rets_writes push CX=8 / CY=12 /
  (PX=3, PY=5) through the real pointers -- CY must be nonzero so
  rChar is non-degenerate).
- Resource seam: CResCell::Demand / CResCell::Release (receiver-only
  thiscall 0/0 both sides).  IsDBCSLeadByte seam: exe stdcall 1/4 at
  IAT, ours cdecl 1/0; rets scripted per set.
- CVidPalette::SetPalette (thiscall 3/12; TYPE_RESOURCE pushed with
  garbage-high word on the exe -> mask 0xFFFF) and ::Realize
  (thiscall 5/20; rgbTempPal is a per-side static -> mask, bpp
  garbage-high / movzx -> mask 0xFFFF).
- exe-only rect imports: IntersectRect (stdcall 3/12, rChar&/dst&
  per-side stack -> masks, 'intersect' action) and IsRectEmpty
  (stdcall 1/4, answers from the rect: right <= left or bottom <=
  top), inline_ok -- ours has no such calls.

Task 260 re-read (0x793820..0x793A6A vs src/CVidFont.cpp:382): one
difference, FIXED in src (3e56a2176).  The first SequenceSet of a
round takes (BYTE)(b - 1) -- exe 0x7938EB `mov dl,[eax+ebp]; dec dl;
xor ax,ax; mov al,dl`, 255 for a NUL byte -- where ours cast first
(static_cast<BYTE>(b) - 1 = -1).  Set 'nul' ("A\0B", length 3) DIFFed
on call 10 (0x00FF vs 0xFFFF) before the fix.  The round's second
SequenceSet overwrites m_nCurrentSequence at once, so nothing was
visible.  Everything else ticked off equal: SequenceSet pops its own
argument, so ebx is y and edi x; rChar = (x, y-pt.y, x+size.cx,
y+size.cy-pt.y) 0x79398F..0x7939B1; the exe ignores IntersectRect's
EAX and gates on IsRectEmpty(&dst) 0x7939E4; Render y = max(y, pt.y)
0x7939F9 and CPoint.y = max(pt.y - y, 0) (`sets dl` is the SIGN flag,
0x7939F3); the trail byte FrameSet 0x79394F is `movzx; dec`, -1 for
the terminator, as ours; x += size.cx 0x793A3D; signed `jl` with the
length re-read 0x793A42.

SETS (stub-driven control flow under test):
- base      "AB", dbcs=0, bDemanded=0, dwFlags=0: Demand+Release run,
            Realize NULL-affects lane, Render x advances 100 -> 108.
- demanded  bDemanded=1: Demand/Release never called (FLIP).
- demandfail bDemanded=0, Demand rets [0]: early FALSE before
            FontRectOutline; no per-char calls at all (FLIP: the
            rets flip drives the exit).
- dbcs      dbcs=1, text = [0x82, 0x80, 0x41], IsDBCSLeadByte rets
            [1, 0]: lead byte steps to the trail (index skip).
- highchar  text = [0xE9]: pins the SequenceSet sign corrections.
- flags     dwFlags=1: Realize m_paletteAffects lane, exe garbage-high
            bpp push (mask 0xFFFF absorbs).
- empty     len 0 -> loop body never runs, straight TRUE (FLIP).
- Task 260, the skip lane 0x7939E4 (never taken above: IsRectEmpty
            was pinned 0 and ours' inline clip always intersected) and
            the arms every set above left one-sided:
  clip-out  rClip top 100: both glyphs clipped, no Render, x 100 ->
            116 all the same;
  clip-first rClip left 108: glyph 0 only touches (skipped), glyph 1
            rendered -- the loop goes on and x advanced in the lane;
  clip-zero-w frame width 0: degenerate rChar, never rendered;
  y-above   y 2 < pt.y 5: Render y 5, CPoint.y 3;
  y-equal   y == pt.y: Render y 5, CPoint.y 0 (the `jg` not taken);
  pal-changed [this+0xCC] = 1: SetPalette never called (FLIP);
  surf-null NULL pSurface: FALSE at once, nothing called (FLIP);
  nul       "A\0B": byte 0 inside the length (the src fix above);
  dbcs-pairs two lead-byte pairs over 6 rounds (bytes 0x01, 0x7F,
            0xE9 between them);
  dbcs-tail a lead byte as the last byte: index++ reads the
            terminator, trail FrameSet(-1) on both sides.
"""

import struct

EXE_G_CHITIN = 0x8CF6D8            # g_pChitin
EXE_SEQSET = 0x7AE290              # CVidCell::SequenceSet
EXE_FRAMESET = 0x7ADFF0            # CVidCell::FrameSet
EXE_GETFRAMESIZE = 0x7AD800        # CVidCell::GetCurrentFrameSize
EXE_GETCENTER = 0x7AD520           # CVidCell::GetCurrentCenterPoint
EXE_ISDBCS_IAT = 0x8472AC          # vanilla exe IsDBCSLeadByte IAT slot
EXE_DEMAND = 0x77F4E0              # CResCell::Demand (receiver-only)
EXE_RELEASE = 0x77F820             # CResCell::Release (receiver-only)
EXE_SETPALETTE = 0x7BF390          # CVidPalette::SetPalette
EXE_REALIZE = 0x7BF150             # CVidPalette::Realize
EXE_SETRECT_IAT = 0x8474CC         # SetRect IAT slot (exe only)
EXE_INTERSECT_IAT = 0x8474D0       # IntersectRect IAT slot (exe only)
EXE_ISRECTEMPTY_IAT = 0x8474C0     # IsRectEmpty IAT slot (exe only)

CX, CY = 8, 12                     # scripted frame size (CY != 0!)
PX, PY = 3, 5                      # scripted center point
RC = (0, 0, 200, 200)              # planted rClip (genuinely contains rChar)

CASE = {
    'name': 'CVidFont::TextOut',
    'short': 'CVidFont::TextOut',
    'exe': 0x793820,
    'ours': ('map', '?TextOut@CVidFont@@QAEHABVCString@@PAGHHHABVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,            # exe sizeof (packed(2)); our_end enlarges
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'seqset': EXE_SEQSET,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset': EXE_FRAMESET,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'getframesize': EXE_GETFRAMESIZE,
        'getframesize_ours': ('map',
                              '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'getcenter': EXE_GETCENTER,
        'getcenter_ours': ('map',
                           '?GetCurrentCenterPoint@CVidCell@@QAEHAAVCPoint@@E@Z'),
        'isdbcs': EXE_ISDBCS_IAT,
        'isdbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
        'demand': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release': EXE_RELEASE,
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'setpalette': EXE_SETPALETTE,
        'setpalette_ours': ('map',
                            '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize': EXE_REALIZE,
        'realize_ours': ('map',
                         '?Realize@CVidPalette@@QAEXPAIHIPAU'
                         'CVIDIMG_PALETTEAFFECT@@I@Z'),
    },
}

SETS = {
    'base':       dict(text=b'AB', dbcs=0, isdb=[0, 0],
                       demanded=0, flags=0),
    'demanded':   dict(text=b'A', dbcs=0, isdb=[0],
                       demanded=1, flags=0),
    'demandfail': dict(text=b'A', dbcs=0, isdb=[0],
                       demanded=0, flags=0, dem=[0]),
    'dbcs':       dict(text=b'\x82\x80\x41', dbcs=1, isdb=[1, 0],
                       demanded=0, flags=0),
    'highchar':   dict(text=b'\xe9', dbcs=0, isdb=[0],
                       demanded=0, flags=0),
    'flags':      dict(text=b'A', dbcs=0, isdb=[0],
                       demanded=0, flags=1),
    'empty':      dict(text=b'', dbcs=0, isdb=[],
                       demanded=0, flags=0),
    # Task 260: the clip gate's else arm (IsRectEmpty nonzero 0x7939E4),
    # which no set above ever took (IsRectEmpty ret was pinned 0 and
    # every planted rChar sat inside rClip).
    # clip-out: rClip below the line (top 100, glyphs 45..57): every
    #            glyph clipped -> no Render at all, x still 100 -> 116,
    #            TRUE and Release.
    # clip-first: rClip left edge 108: glyph 0 (100..108) only touches
    #            -> skipped, glyph 1 (108..116) rendered -- decides that
    #            the loop goes on and x advanced in the skip lane.
    # clip-zero-w: frame width 0 -> degenerate rChar -> never rendered.
    'clip-out':   dict(text=b'AB', dbcs=0, isdb=[0, 0],
                       demanded=0, flags=0, rc=(0, 100, 200, 200)),
    'clip-first': dict(text=b'AB', dbcs=0, isdb=[0, 0],
                       demanded=0, flags=0, rc=(108, 0, 200, 200)),
    'clip-zero-w': dict(text=b'AB', dbcs=0, isdb=[0, 0],
                        demanded=0, flags=0, cxy=(0, 12)),
    # y above/below the glyph centre: Render y = max(y, pt.y) and
    # CPoint.y = max(pt.y - y, 0)  (every set above had y 50 > pt.y 5)
    'y-above':    dict(text=b'AB', dbcs=0, isdb=[0, 0],
                       demanded=0, flags=0, y=2),
    'y-equal':    dict(text=b'A', dbcs=0, isdb=[0],
                       demanded=0, flags=0, y=5),
    # palette already loaded: [this+0xCC] nonzero -> SetPalette never
    # called (FLIP)
    'pal-changed': dict(text=b'A', dbcs=0, isdb=[0],
                        demanded=0, flags=0, palchanged=1),
    # NULL surface: FALSE at once, nothing called
    'surf-null':  dict(text=b'A', dbcs=0, isdb=[0],
                       demanded=0, flags=0, surf=0),
    # a NUL inside the string's length: first SequenceSet gets
    # (BYTE)(0 - 1) = 255 from the exe 0x7938EB
    'nul':        dict(text=b'A\x00B', dbcs=0, isdb=[0, 0, 0],
                       demanded=0, flags=0),
    # second and later rounds with two DBCS pairs and bytes 0x01 / 0x7F
    # / 0xE9 between them
    'dbcs-pairs': dict(text=b'\x41\x82\x80\xe9\x82\x80\x7f\x01', dbcs=1,
                       isdb=[0, 1, 0, 1, 0, 0, 0, 0],
                       demanded=0, flags=0),
    # a lead byte as the last byte: index++ reads the terminator (0)
    # -> trail FrameSet((int)(BYTE)0 - 1) = -1 on both sides
    'dbcs-tail':  dict(text=b'A\x82', dbcs=1, isdb=[0, 1],
                       demanded=0, flags=0),
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    def a(n):
        if side == 'orig' or n + '_ours' not in addrs:
            return addrs[n]
        return addrs[n + '_ours']

    pack = struct.pack
    BLK_PTR[0] = BLK_LO                 # same block addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)              # CVidFont pointee
    vt = blk_alloc(0x20)                # synthetic CVidFont vtable
    chit = blk_alloc(0x800)             # CChitin pointee (fields to +0x7EA)
    vt2 = blk_alloc(0x100)              # synthetic CChitin vtable
    pres = blk_alloc(0x100)             # CResCell pointee (m_pPalette +0x6A)
    pal = blk_alloc(0x40)               # palette block (SetPalette arg1)
    cso = blk_alloc(8)                  # CString object: [cso] = m_pchData
    sdata = blk_alloc(0x20)             # string bytes; [sdata-8] = length
    rc = blk_alloc(0x10)                # CRect cell (rClip&, derefed by ours)
    surf = blk_alloc(0x40)              # WORD* pSurface (never derefed)
    sa = blk_alloc(4)                   # arg push cells ('val' = pushed dword)
    pa = blk_alloc(4)
    la = blk_alloc(4)
    xa = blk_alloc(4)
    ya = blk_alloc(4)
    ra = blk_alloc(4)
    fa = blk_alloc(4)
    ba = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, CASE['this_size'],
                [('sString', sa, 4, 'val'),
                 ('pSurface', pa, 4, 'val'),
                 ('lPitch', la, 4, 'val'),
                 ('x', xa, 4, 'val'),
                 ('y', ya, 4, 'val'),
                 ('rClip', ra, 4, 'val'),
                 ('dwFlags', fa, 4, 'val'),
                 ('bDemanded', ba, 4, 'val')])
    m.set_arg('sString', 0, pack('<I', cso))
    m.set_arg('pSurface', 0, pack('<I', inp.get('surf', surf)))
    m.set_arg('lPitch', 0, pack('<I', 400))
    m.set_arg('x', 0, pack('<I', inp.get('x', 100) & 0xFFFFFFFF))
    m.set_arg('y', 0, pack('<I', inp.get('y', 50) & 0xFFFFFFFF))
    cx, cy = inp.get('cxy', (CX, CY))
    px, py = inp.get('pt', (PX, PY))
    m.set_arg('rClip', 0, pack('<I', rc))
    m.set_arg('dwFlags', 0, pack('<I', inp['flags']))
    m.set_arg('bDemanded', 0, pack('<I', inp['demanded']))

    # --- planted graph ---
    text = inp['text']
    m.uc.mem_write(cso, pack('<I', sdata))
    m.uc.mem_write(sdata - 8, pack('<i', len(text)))
    m.uc.mem_write(sdata, text + b'\0')
    m.uc.mem_write(rc, pack('<4i', *(inp.get('rc', RC))))
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    m.uc.mem_write(
        chit + (0x1A0 if side == 'orig'
                else layout.our_offsets(ctx['pdb'], 'CChitin')['field_1A0'][0]),
        pack('<I', inp['dbcs']))
    bpp = (0x7EA if side == 'orig' else layout.nested_offset(
        ctx['pdb'], 'CChitin', ('cVideo', 'm_nBpp')))
    m.uc.mem_write(chit + bpp, pack('<H', 16))
    m.uc.mem_write(this + 0xA8, pack('<I', pres))
    m.uc.mem_write(pres + 0x6A, pack('<I', pal))
    # m_bPaletteChanged: exe 0x793860 [esi+0xCC], ours the same offset
    m.uc.mem_write(this + (0xCC if side == 'orig' else layout.our_offsets(
        ctx['pdb'], 'CVidFont')['m_bPaletteChanged'][0]),
        pack('<I', inp.get('palchanged', 0)))
    # [this] = vptr (exe 0x7939fc `mov edx,[esi]`, ours 0x82cdd8 same);
    # [chit] = vptr for FontRectOutline (exe 0x793857, ours 0x82cc47)
    m.uc.mem_write(this, pack('<I', vt))
    m.uc.mem_write(chit, pack('<I', vt2))

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def is_rect_empty(mach, raw):
        # user32::IsRectEmpty(&rect): nonzero iff right <= left or
        # bottom <= top.  rec None -> recorded with inline_ok (ours has
        # no such call; its inline clip is what is really compared)
        l, t, r, b = struct.unpack('<4i', mach.uc.mem_read(raw[0], 16))
        return int(r <= l or b <= t), None

    # CChitin::FontRectOutline via the synthetic chitin vtable (kind
    # 'iat'): [vtable+0x54] on BOTH sides (exe 0x79385d, ours 0x82cc49)
    stub('CChitin::FontRectOutline', vt2 + 0x54, 'thiscall', 0, 0,
         kind='iat', default={'ret': 0})

    # virtual CVidCell::Render(WORD*...) via the synthetic vtable
    # (kind 'iat'): 8 pushed args (pSurface, lPitch, x+pt.x, max(y,pt.y),
    # rClip&, TRUE, dwFlags, &CPoint).  DIVERGENT SLOT: exe [edx+4]
    # 0x793a32, ours [edx+0xc] 0x82ce00 (BLOCKED-LAYOUT) -- per-side
    # entries, same stub name; &CPoint is a per-side stack cell -> mask
    # (index 8; index 0 is `this` for thiscall)
    render_slot = vt + (4 if side == 'orig' else 0xC)
    stub('CVidCell::Render', render_slot, 'thiscall', 8, 32,
         kind='iat', arg_masks=[None] * 8 + [0], default={'ret': 1})

    # SHORT-arg CVidCell setters: VC6 pushes the sub-dword param with
    # dead high-word garbage -> mask at SHORT width (pushed SHORT is
    # index 1 after `this`)
    stub('CVidCell::SequenceSet', a('seqset'), 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 0})
    stub('CVidCell::FrameSet', a('frameset'), 'thiscall', 1, 4,
         arg_masks=[None, 0xFFFF], default={'ret': 0})

    # &size / &pt are per-side stack cells -> mask the pointer arg (index
    # 1) and push the same values through the real pointers on both sides
    stub('CVidCell::GetCurrentFrameSize', a('getframesize'), 'thiscall',
         2, 8, arg_masks=[None, 0, None],
         default={'ret': 1, 'writes': [[0, [(cx, 4), (cy, 4)]]]})
    stub('CVidCell::GetCurrentCenterPoint', a('getcenter'), 'thiscall',
         2, 8, arg_masks=[None, 0, None],
         default={'ret': 1, 'writes': [[0, [(px, 4), (py, 4)]]]})

    # resource seam: receiver-only thiscall 0/0 on BOTH sides (exe
    # 0x77f4e0/0x77f820 plain ret; ours 0x82cc34/0x82ce22 no pushes).
    # Demand rets scripted per set -- demandfail flips it to 0 = early
    # FALSE on both sides
    stub('CResCell::Demand', a('demand'), 'thiscall', 0, 0,
         rets=inp.get('dem', [1]), default={'ret': 1})
    stub('CResCell::Release', a('release'), 'thiscall', 0, 0,
         default={'ret': 0})

    # CVidPalette seam: TYPE_RESOURCE pushed with garbage-high word on
    # the exe (0x793878) vs movzx on ours -> mask 0xFFFF; rgbTempPal is
    # a per-side static -> mask (index 1); bpp garbage-high / movzx ->
    # mask 0xFFFF (index 2)
    stub('CVidPalette::SetPalette', a('setpalette'), 'thiscall', 3, 12,
         arg_masks=[None, None, None, 0xFFFF], default={'ret': 0})
    stub('CVidPalette::Realize', a('realize'), 'thiscall', 5, 20,
         arg_masks=[None, 0, 0xFFFF, None, None, None],
         default={'ret': 0})

    # IsDBCSLeadByte seam (only reached when field_1A0 != 0 AND the byte
    # is a candidate): exe stdcall import at IAT, ours cdecl wrapper;
    # rets scripted per set.  The exe spills the byte through a scratch
    # stack dword so the push carries garbage above the byte -> mask at
    # BYTE width (non-thiscall on both sides: index 0 is the pushed byte)
    if side == 'orig':
        stub('IsDBCSLeadByte', a('isdbcs'), 'stdcall', 1, 4,
             kind='iat', rets=inp['isdb'], arg_masks=[0xFF],
             default={'ret': 0})

        # exe-only rect imports (ours clips inline, no calls):
        # SetRect(dst&, l, t, r, b) -- store args 1..4 through args[0]
        # (machine.py 'write_args'), ret 1.  IntersectRect(dst&, rChar&,
        # rClip&) -- recompute the intersection per call ('intersect'
        # action; per-glyph coords rule out static rets_writes).  Both
        # ret nonzero (non-empty).  IsRectEmpty(dst&) answers from the
        # rect 'intersect' just wrote (right <= left or bottom <= top
        # -> nonzero), the way the real call does.  It was pinned to 0
        # before Task 260: the skip lane 0x7939E4 never ran, and ours'
        # inline clip always intersected.
        stub('SetRect', EXE_SETRECT_IAT, 'stdcall', 5, 20,
             kind='iat', action='write_args', default={'ret': 1},
             inline_ok=True)
        stub('IntersectRect', EXE_INTERSECT_IAT, 'stdcall', 3, 12,
             kind='iat', action='intersect', arg_masks=[0, 0, None],
             inline_ok=True)
        stub('IsRectEmpty', EXE_ISRECTEMPTY_IAT, 'stdcall', 1, 4,
             kind='iat', action=is_rect_empty, arg_masks=[0],
             inline_ok=True)
    else:
        stub('IsDBCSLeadByte', a('isdbcs'), 'cdecl', 1, 0,
             rets=inp['isdb'], arg_masks=[0xFF], default={'ret': 0})

    return m
