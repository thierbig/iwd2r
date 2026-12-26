"""0x7A0210 CVidInf::ParsePixelFormat(const DDPIXELFORMAT&) [thiscall, virtual].

Copies the R/G/B masks out of the pixel format and derives per-channel
shift/count fields from g_pChitin->cVideo.m_nBpp.  exe 0x7A0210 vs ours
src/CVidInf.cpp (marker 0x7A0210, body 0x838780 in the built iwd2r.exe).

exe shapes covered (addresses cited in the code comments):
  0x7a0214-0x7a0223  m_dwRBitMask/m_dwGBitMask/m_dwBBitMask [this+0x18/
                     +0x1C/+0x20] <- ddpf.dwRBitMask/dwGBitMask/dwBBitMask
                     [ref+0x10/+0x14/+0x18].
  0x7a0226-0x7a0238  switch on bpp word [g_pChitin+0x7EA] (cVideo.m_nBpp,
                     USHORT load mov ax,[edx+0x7ea]).
  16bpp (0x7a02f6..) per channel: shift scan capped at bit<0x10 (cmp
                     ax,0x10 at 0x7a0303), count from the shifted mask
                     (==0xf -> 4 @0x7a030e, ==0x1f -> 5 @0x7a031f, else 6),
                     shift stored AFTER the count ([this+0xAA]); then
                     field_C2/C6/CA = 8 - count ([this+0xC2] 0x7a03ea).
  24/32 (0x7a0264..) per channel: shift scan capped at bit<0x20 (cmp
                     ax,0x20 at 0x7a0271/0x7a028f/0x7a02ad -- the 16bpp
                     branch is the only one capped at 16), counts 8
                     (0x7a02cd), field_C2/C6/CA = 0.
  default            UtilAssert(0x26ea=9962, file, exp, 0) 0x780c00 cdecl,
                     then ret 4 (0x7a0248-0x7a0261); ChVideo.cpp line 9962.

Fixture notes:
  - the arg is a REFERENCE to caller memory: planted as a blk at the exe
    literal ddraw offsets 0x10/0x14/0x18.  ours consumes the same ddraw
    struct from the compat header -- if ours read different offsets the
    copied member values would differ and the case would DIFF, so the
    offset agreement is proven behaviorally (no ours-side literal).
  - both sides read the masks back from the just-stored members (exe
    [ecx+0x18] at 0x7a0264) vs ours' local copies -- same values either
    way, nothing writes them in between.
  - UtilAssert is noreturn in the machine (exe call site continues, ours
    int3-pads -- both terminate at the stub), string args masked.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x7A0210 CVidInf::ParsePixelFormat',
    'short': 'CVidInf_ParsePixelFormat',
    'exe': 0x7A0210,
    'ours': 'CVidInf::ParsePixelFormat',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,   # no vtable stores here; True's pointer-zap zeroes ours' 0xFF0000 mask (ours' PE spans past it) as an image-ptr
    'returns': 'void',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

# bpp16-555/565/444 exercise the count derivation (5/6/4); bpp16-zero and
# bpp16-highbits pin the 16bpp cap at bit<16 (masks whose low bit never
# arrives in 16 iterations).  bpp32-17lowbit/bpp32-zero pin the 24/32 cap
# at bit<32 (a mask with its low bit at 17, e.g. 0x00020000, shifts to 17;
# an all-zero mask caps the scan at 32) -- these two sets are what caught
# ours looping bit<16 there.  bpp8 takes the UtilAssert default branch.
SET_LIST = [
    ('bpp16-555', dict(bpp=16, r=0x7C00, g=0x03E0, b=0x001F)),
    ('bpp16-565', dict(bpp=16, r=0xF800, g=0x07E0, b=0x001F)),
    ('bpp16-444', dict(bpp=16, r=0x0F00, g=0x00F0, b=0x000F)),
    ('bpp16-zero', dict(bpp=16, r=0, g=0, b=0)),
    ('bpp16-highbits', dict(bpp=16, r=0x00FF0000, g=0x000000FF, b=0xF0000000)),  # lint: ok (seed value, not an address)
    ('bpp24-888', dict(bpp=24, r=0xFF0000, g=0xFF00, b=0xFF)),  # lint: ok (seed value, not an address)
    ('bpp32-888', dict(bpp=32, r=0xFF0000, g=0xFF00, b=0xFF)),  # lint: ok (seed value, not an address)
    ('bpp32-17lowbit', dict(bpp=32, r=0x00020000, g=0xFF00, b=0xFF)),
    ('bpp32-zero', dict(bpp=32, r=0, g=0, b=0)),
    ('bpp8-assert', dict(bpp=8, r=0x7C00, g=0x03E0, b=0x001F)),
]
SETS = dict(SET_LIST)


def build(side, inp, pe, addrs, ctx):
    from layout import our_offsets, nested_offset
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x2000)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    ddpf = blk_alloc(0x20)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidMode')
        if 'm_dwRBitMask' not in om:
            om = our_offsets(pdb, 'CVidInf')
        assert om['m_dwRBitMask'][0] == 0x18
        assert om['m_dwGBitMask'][0] == 0x1C
        assert om['m_dwBBitMask'][0] == 0x20
        assert om['m_dwRBitShift'][0] == 0xAA
        assert om['m_dwGBitShift'][0] == 0xAE
        assert om['m_dwBBitShift'][0] == 0xB2
        assert om['m_dwRBitCount'][0] == 0xB6
        assert om['m_dwGBitCount'][0] == 0xBA
        assert om['m_dwBBitCount'][0] == 0xBE
        assert om['field_C2'][0] == 0xC2
        assert om['field_C6'][0] == 0xC6
        assert om['field_CA'][0] == 0xCA
        off_bpp = nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp'))
        assert off_bpp == 0x7EA
    else:
        # exe literals: masks [ecx+0x18/0x1C/0x20] (0x7a0214-0x7a0223),
        # shifts [ecx+0xAA/0xAE/0xB2] (0x7a027f/0x7a029d/0x7a02c2), counts
        # [ecx+0xB6/0xBA/0xBE] (0x7a02cd-0x7a03bd), fields [ecx+0xC2/
        # 0xC6/0xCA] (0x7a02b8/0x7a02df/0x7a02e9), bpp word
        # [g_pChitin+0x7EA] (0x7a022e).
        off_bpp = 0x7EA

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(ddpf + 0x10, struct.pack('<I', inp['r']))
        uc.mem_write(ddpf + 0x14, struct.pack('<I', inp['g']))
        uc.mem_write(ddpf + 0x18, struct.pack('<I', inp['b']))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_bpp, struct.pack('<H', inp['bpp']))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size,
                [('ddpf', ddpf, 0x20, 'ref')])
    seed(m.uc)
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # exe 0x7a0248-0x7a0259 default branch: UtilAssert(0x26ea, file, exp,
    # 0) cdecl (caller adds esp,0x10), string args differ per image.
    m.add_stub({'name': 'CUtil::UtilAssert', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    # ours links /GS: the epilogue may call __security_check_cookie; exe
    # VC6 has no cookie.  ours-only, dropped from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})

    return m
