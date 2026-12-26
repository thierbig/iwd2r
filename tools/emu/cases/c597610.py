"""0x597610 CInfCursor::SetGreyScale(BOOLEAN bGreyScale) -> void.

Greyscale toggle (ours src/CInfCursor.cpp:225).  exe decode (annotate.py
0x597610-0x5976DB, this=ecx, callee-pops `ret 4`): reads byte [esp+4];
GetCurrentCursor is INLINED -- switch on dword [this+0x9F6]
(m_nCurrentCursor): 0x64(100) -> this+0x1E2, 101 -> this+0x396,
102 -> this+0x2BC, else -> this+0x108 (0x59761E-41 / 0x59767C-9F);
SetTintColor 0x7ACD60 on cell+4 with 0xB4B4B4 (grey arm, 0x597647-4F)
or 0xFFFFFF (white arm, 0x5976A5-AD); then the vidmode wrapper deref:
eax = [g_pBaldurChitin 0x8CF6DC + 0x3C4], NULL -> xor eax,eax (the
known crash-on-NULL shape), else eax = [that+4]; grey arm
`or [eax+0xC], 0xA0000` (0x597666/72), white arm
`and [eax+0xC], 0xFFF5FFFF` (0x5976C5/D1) -- m_dwCursorRenderFlags.

Ours (objdump 0x629F80, map `?SetGreyScale@CInfCursor@@QAEXE@Z`) is
arm-for-arm identical: `call 0x41561d` (ILT -> real GetCurrentCursor,
the same 4-way switch -- offsets parity-proven by c597c50) ->
`lea ecx,[eax+4]` -> push 0xB4B4B4 / 0xFFFFFF -> `call 0x40d4a4` (ILT
-> real CVidImage::SetTintColor) -> `mov ecx,[g_pBaldurChitin
0xECC284]` -> `call 0x406cfd` (ILT -> real CChitin::GetCurrentVideoMode
0x49D940, the same read-only `[+0x3C4] ? [+4] : NULL` wrapper the exe
inlines) -> `or/and dword [eax+0xC]` -> ret 4.

ZERO stubs: every callee runs REAL on both sides and only touches
tracked state.  c597c50 already proved both images' real
GetCurrentCursor/SetTintColor/GetCurrentVideoMode produce byte-
identical writes on the same plants (its no-change set shows the
identical kept tint write both sides); here the tint target is always
a CVidCell INSIDE the this-block (this+0x108/+0x1E2/+0x2BC/+0x396), so
the color store lands in tracked this-region state, and the flags
read-modify-write lands at the planted vidmode+0xC (compared kept
write, same classification as c597c50's render-flags write).  The exe's
wrapper-NULL arm ([g_pBaldurChitin+0x3C4] == NULL -> write through
eax=0) is deliberately NOT a set: it is a NULL deref on both sides
(ours: GetCurrentVideoMode returns NULL, then the |= faults) -- crash
parity is UB, unmeasurable by design.  Sets cross the two arms with
the four GetCurrentCursor branches and a second render-flags value so
both the | and the & path are exercised against non-trivial initial
flags.  No field map: CInfCursor is pack(2) with source-annotated
offsets (src/CInfCursor.h).
"""

import struct

CASE = {
    'name': 'CInfCursor::SetGreyScale',
    'short': 'InfCursor::SetGreyScale: tint color + render-flag |=/& arms',
    'exe': 0x597610,
    'ours': ('map', '?SetGreyScale@CInfCursor@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc

    p = lambda fmt, *v: struct.pack(fmt, *v)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x1910)
    wrapper = blk_alloc(8)
    vidmode = blk_alloc(0x20)
    ba = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('bgrey', ba, 4, 'val')])
    m.set_arg('bgrey', 0, p('<I', inp['bgrey']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this, b'\x99' * size)
    m.set_this(0x9F6, p('<I', inp['oldcur']))       # m_nCurrentCursor
    m.uc.mem_write(chitin, b'\x99' * 0x1910)
    m.uc.mem_write(chitin + 0x3C4, p('<I', wrapper))
    m.uc.mem_write(wrapper, p('<I', 0x99) + p('<I', vidmode))
    m.uc.mem_write(vidmode, p('<I', 0x99) * 8)
    m.uc.mem_write(vidmode + 0xC, p('<I', inp['rflags']))
    # g_pBaldurChitin -> chitin, per image
    m.uc.mem_write(addrs['gbaldur_' + side], p('<I', chitin))
    return m


def _s(**kw):
    base = dict(bgrey=1, oldcur=100, rflags=0x123A6789)
    base.update(kw)
    return base


SETS = {
    'grey-100': _s(),
    'grey-101': _s(oldcur=101),
    'grey-102': _s(oldcur=102),
    'grey-default': _s(oldcur=37),
    'white-100': _s(bgrey=0),
    'white-101': _s(bgrey=0, oldcur=101),
    'white-102': _s(bgrey=0, oldcur=102),
    'white-default-altflags': _s(bgrey=0, oldcur=37, rflags=0xA80000),  # lint: ok (value, not address)
}
