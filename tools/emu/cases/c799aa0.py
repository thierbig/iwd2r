"""0x799AA0 CVidMode::GetEllipseArcPixelList(rx, ry, pPixelList) vs ours.

exe decode (0x799AA0, thiscall ret 0xc; `this` UNUSED -- first insn
reads arg1 into ecx).  Pure integer pixel-walk, no calls, no memory
reads: rx2 = rx*rx, ry2 = ry*ry (imul 0x799aa5/0x799abd), ebp = 2*rx2,
edx = 2*rx2*ry, ecx = rx2/4 (sar 2) - rx2*ry (0x799ac0/0x799ace), then
the arc loop 0x799ad0: ecx += rx2+ry2; if the sum went negative
(`js 0x799ae0`) the pixel byte is 0 (skips the decision arithmetic);
otherwise `sub edx, ebp` happens BEFORE the store (0x799ad6 vs the
store at 0x799ad9) and the byte is 1, then ecx -= edx.  Tail 0x799ae4:
ebx += 2*ry2 (majorAdjust), counter++, `cmp ebx, edx / jl 0x799ad0`;
return = iteration count in eax (0x799af4..0x799afa), `ret 0xc`.
ours (src/CVidMode.cpp ~:2008) was verified instruction-equivalent
against this decode, including the subtract-before-store ordering and
the signed-jump pixel decision; the compiled ours symbol mangles LONG
args as int (UAEHHHPAE@Z) -- same 32-bit width, no semantic delta.
Fixture: no stubs either side (ret 0xc, zero callees).  pPixelList is
seeded as a pointer INTO the this block at this+0x40 with this_size
0x400, so the 0/1 pixel bytes the loop writes land in the compared
this-region of final_state (blk_alloc scratch would sit in the
'other' region, which the final-state lane never replays); max
iteration count across the sets is ~rx2 iterations, far below the
0x3C0-byte window.  Returns 'u32' (the iteration count).
Sets cover the default (10, 7), unit axes (1, 1), a zero major axis
(terminates after one iteration), a zero minor axis (ry2 = 0 so edx
goes negative and the signed `jl` exits after one iteration), a
negative major axis exercising the `js` zero-pixel arm, and a larger
(17, 13) run.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::GetEllipseArcPixelList',
    'short': 'c799aa0',
    'exe': 0x799AA0,
    'ours': '?GetEllipseArcPixelList@CVidMode@@UAEHHHPAE@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x400,    # +0x40 pixel window; ~rx2 bytes max written
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
    'vptr_norm': True,     # normalizes [this+0]; the window starts +0x40
}

PIX_OFF = 0x40            # pPixelList = this + 0x40 (inside `this`)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    c1 = blk_alloc(4)
    c2 = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nMajorAxis', c1, 4, 'val'),
                 ('nMinorAxis', c2, 4, 'val'),
                 ('pPixelList', this + PIX_OFF, 4, 'ref')])
    m.uc.mem_write(c1, pack('<i', inp['rx']))
    m.uc.mem_write(c2, pack('<i', inp['ry']))
    return m


_SETS_BASE = {}

SETS = {
    'set1-default-10-7':  dict(_SETS_BASE, rx=10, ry=7),
    'set2-unit-1-1':      dict(_SETS_BASE, rx=1, ry=1),
    'set3-zero-major':    dict(_SETS_BASE, rx=0, ry=5),
    'set4-zero-minor':    dict(_SETS_BASE, rx=7, ry=0),
    'set5-negative-rx':   dict(_SETS_BASE, rx=-3, ry=4),
    'set6-larger-17-13':  dict(_SETS_BASE, rx=17, ry=13),
}
