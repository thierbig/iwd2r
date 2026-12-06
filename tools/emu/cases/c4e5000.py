"""0x4E5000 CUIControlScrollBar::OverThumb(pt) [thiscall].

The scroll-bar thumb hit test behind OnLButtonDown (caller 0x4E4DB0 at
0x4E4E9D): GetFrameSize(m_nSequence, m_nThumbFrame, &size, FALSE)
(0x7ADD80), then the thumb rect

    left  = (short)(uint16((m_size.cx sar 1) - (size.cx sar 1))
                    + uint16(m_ptOrigin.x))   # 16-bit corner adds with
    top   = (short)(uint16(word cy at +0x1a)  # movsx seals, 0x4E5048-
                    + uint16(field_144)       # 0x4E5056; halving is a
                    + uint16(m_ptOrigin.y))   # SAR on full dwords
    right = left + size.cx                    # (0x4E5036/0x4E503A)
    bottom = top + size.cy                    # full 32-bit width/height

and PtInRect (IAT 0x8474f8, stdcall) on pt (full dwords); a hit stores
field_148 = (short)(pt.y - top) -- the exe subtracts the WORD of pt.y
less the top word (0x4E508B-0x4E5093), the same value mod 2^16.

PtInRect is replaced by 38 bytes of machine code in a case block
(user32-exact: left <= x < right && top <= y < bottom, signed dwords,
ret 12) patched into BOTH IAT slots; an unstubbed call executes real
code and is not recorded, so the rect construction itself is measured:
the verdict flows through the return value, the field_148 write and the
GetFrameSize call record.  Ours inlines the same predicate (its
PtInRect import is unreferenced; the patched slot is inert), and the
inlined comparisons are semantically identical to the machine code.

LAYOUT, resolved live: the class layouts USED to drift (exe m_cVidCell
0x58 / m_ptOrigin 0xE / field_148 0x148, ours 0x5C/0x10/0x150) -- the
CList/CArray wave shrank ours back to exe parity member-for-member
(live PDB 0x58/0xE/0x148; ours disasm: lea ecx,[esi+0x58], mov ax,
word ptr [btn+0x1a], mov word ptr [esi+0x148],cx).  field_mapped stays
True and every fixture still goes through ctx['off'][side] (equal on
both sides today), and the button cy is seeded as a WORD at +0x1A on
BOTH sides -- ours' read is word-exact now.  The stale ours seed
(dword bcy at +0x1C, read by ours as word 0 at +0x1A) made ours double
every field_148 write and flip miss-top into a hit.

Returns 'u8' -- BOOLEAN in EAX (compare masks to the low byte; ours
leaves GetFrameSize plumbing in eax's upper bytes on the hit path).
"""

CASE = {
    'name': 'CUIControlScrollBar::OverThumb',
    'short': 'UIControlScrollBar::OverThumb',
    'exe': 0x4E5000,
    'ours': 'CUIControlScrollBar::OverThumb',
    'convention': 'thiscall',
    'this_class': 'CUIControlScrollBar',
    'this_size': 0x160,
    'members': ('m_ptOrigin', 'm_size', 'm_nSequence', 'm_nThumbFrame',
                'm_pScrollUpButton', 'field_144', 'field_148'),
    'field_mapped': True,
    'extra': {'getframesize_orig': 0x7ADD80,
              'getframesize_ours':
                  ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
              'ptinrect_orig': 0x8474f8,
              'ptinrect_ours': ('import', 'PtInRect')},
    'returns': 'u8',
}

# user32-exact PtInRect: eax=&rect, ecx=x, edx=y (stdcall ret 12)
_PTINRECT = bytes((
    0x8B, 0x44, 0x24, 0x04,          # 00 mov eax,[esp+4]   ; &rect
    0x8B, 0x4C, 0x24, 0x08,          # 04 mov ecx,[esp+8]   ; pt.x
    0x8B, 0x54, 0x24, 0x0C,          # 08 mov edx,[esp+0xC] ; pt.y
    0x3B, 0x08,                      # 0C cmp ecx,[eax]     ; x - left
    0x7C, 0x17,                      # 0E jl  0x27 (miss)
    0x3B, 0x48, 0x08,                # 10 cmp ecx,[eax+8]   ; x - right
    0x7D, 0x12,                      # 12 jge 0x27 (miss)
    0x3B, 0x50, 0x04,                # 14 cmp edx,[eax+4]   ; y - top
    0x7C, 0x0D,                      # 16 jl  0x27 (miss)
    0x3B, 0x50, 0x0C,                # 18 cmp edx,[eax+0xC] ; y - bottom
    0x7D, 0x08,                      # 1A jge 0x27 (miss)
    0xB8, 0x01, 0x00, 0x00, 0x00,    # 1C mov eax,1
    0xC2, 0x0C, 0x00,                # 21 ret 12
    0x33, 0xC0,                      # 24 xor eax,eax
    0xC2, 0x0C, 0x00,                # 27 ret 12
))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x160)
    pbtn = blk_alloc(0x40)
    code = blk_alloc(0x40)
    pt = blk_alloc(8)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x160,
                [('pt', pt, 8, 'ref')])
    m.set_this(off['m_ptOrigin'], struct.pack('<ii', inp['ox'], inp['oy']))
    m.set_this(off['m_size'], struct.pack('<ii', inp['scx'], inp['scy']))
    m.set_this(off['m_nSequence'], struct.pack('<H', inp['seq'] & 0xFFFF))
    m.set_this(off['m_nThumbFrame'], struct.pack('<H', inp['thumb'] & 0xFFFF))
    m.set_this(off['m_pScrollUpButton'], struct.pack('<I', pbtn))
    m.set_this(off['field_144'], struct.pack('<h', inp['f144']))
    # button cy: a WORD at +0x1A on BOTH sides now (exe parity -- ours
    # reads mov ax, word ptr [btn+0x1a])
    m.uc.mem_write(pbtn + 0x1A, struct.pack('<H', inp['bcy'] & 0xFFFF))
    m.uc.mem_write(code, _PTINRECT)
    m.uc.mem_write(addrs['ptinrect_' + side], struct.pack('<I', code))

    # arg_masks[0] masks the callee's `this`: both sides pass the
    # m_cVidCell subobject, whose offset drifts (exe +0x58, ours +0x5C)
    # and an interior pointer normalizes to a raw blk+offset string
    m.add_stub({'name': 'CVidCell::GetFrameSize', 'kind': 'code',
                'addr': addrs['getframesize_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0,
                            'writes': [(2, [inp['fcx'] & 0xFFFFFFFF,
                                            inp['fcy'] & 0xFFFFFFFF])]}})
    m.set_arg('pt', 0, struct.pack('<ii', inp['ptx'], inp['pty']))
    return m


import struct


def _s(**kw):
    base = dict(ox=100, oy=50, scx=40, scy=20, seq=0, thumb=0,
                fcx=16, fcy=12, bcy=4, f144=2, ptx=120, pty=60)
    base.update(kw)
    return base


SETS = {
    # the OnLButtonDown shape: interior hit, field_148 = pt.y - top = 4
    'center-hit': _s(),
    # every PtInRect boundary: left/top inclusive, right/bottom exclusive
    'hit-left-edge': _s(ptx=112),
    'hit-right-incl': _s(ptx=127),
    'miss-left': _s(ptx=111),
    'miss-right': _s(ptx=128),
    'hit-top-edge': _s(pty=56),
    'miss-top': _s(pty=55),
    'miss-bottom': _s(pty=68),
    # floor-vs-trunc halving: m_size.cx = -3, SAR on the full dword ->
    # left -4 on BOTH sides (ours matches the exe now); pt.y = 60 is
    # inside [56, 68) so only x decides: pt.x = -4 hits the floored rect
    'sar-floor-scx': _s(ox=0, scx=-3, fcx=4, ptx=-4, pty=60),
    # same rect, pt.x = -3: left-inclusive with a negative left
    'sar-floor-scx-edge': _s(ox=0, scx=-3, fcx=4, ptx=-3, pty=60),
    # the left corner add wraps at 16 bits on both sides: (0x20000
    # sar 1) - 2 keeps low16 0xFFFE = -2; pt.x = 0 is inside [-2, 2)
    'wrap-left16': _s(ox=0, scx=0x20000, fcx=4, oy=0, bcy=0, f144=0,
                      ptx=0, pty=1),
    # same rect, pt exactly on the wrapped left edge
    'wrap-left16-edge': _s(ox=0, scx=0x20000, fcx=4, oy=0, bcy=0, f144=0,
                           ptx=-2, pty=1),
    # the top corner sum wraps at 16 bits on both sides: 0x7FFF + 2 ->
    # (short)0x8001 = -32767; pt.y = -32760 is inside the wrapped rect
    # [-32767, -32755); field_148 = 7
    'wrap-top16': _s(oy=0, bcy=0x7FFF, f144=2, ptx=112, pty=-32760),
    # deeper in the wrapped-top rect, field_148 = 11
    'wrap-top16-f148': _s(oy=0, bcy=0x7FFF, f144=2, ptx=112, pty=-32756),
    # the wrapped rect's bottom is exclusive: pt.y = -32755 misses
    'wrap-top16-bottom': _s(oy=0, bcy=0x7FFF, f144=2, ptx=112, pty=-32755),
    # the button cy is read as a WORD on both sides: 0x10002 means 2
    # everywhere; pins ours' word read (the stale dword seed rotted here)
    'word-cy-high-bits': _s(oy=0, bcy=0x10002, f144=0, ptx=112, pty=3),
    # m_ptOrigin.x enters the left corner through its low word on both
    # sides: 0x10002 means 2 there
    'word-ox-high-bits': _s(ox=0x10002, ptx=115, pty=60),
    # same for m_ptOrigin.y in the top corner
    'word-oy-high-bits': _s(oy=0x10002, ptx=120, pty=58),
    # negative field_144, no wrap: plain hit with top below the origin
    'neg-f144': _s(f144=-8, pty=47),
    # negative origin on both axes, hit with field_148 = 4
    'neg-origin': _s(ox=-100, oy=-50, ptx=-80, pty=-40),
    # both corner adds wrap simultaneously (origin at SHRT_MAX): the
    # three-term top chain 0x7FFF*3 keeps low16 0x7FFD = 32769, pt.y =
    # 32770 is inside [32769, 32781) with field_148 = 1
    'wrap-both16': _s(ox=0x7FFF, oy=0x7FFF, scx=2, fcx=2, bcy=0x7FFF,
                      f144=0x7FFF, ptx=0x7FFF, pty=32770),
    # zero-width frame: empty rect, everything misses
    'zero-rect': _s(fcx=0),
    # extreme point coordinates, always a miss
    'extreme-pt': _s(ptx=-0x80000000, pty=0x7FFFFFFF),
    # sequence/frame ids are zero-extended words on both sides
    'frame-ids-max': _s(seq=0xFFFF, ptx=112),
    'thumb-max': _s(seq=3, thumb=0xFFFF, ptx=112),
    # scy only feeds bottom (full width on both sides)
    'scy-big': _s(scy=0x20000, fcy=0x10000, ptx=112, pty=58),
}
