"""0x796020 CVidMode::ApplyFadeAmount(INT nColor) -- differential emu case.

thiscall, 1 stack arg (ret 4), returns INT.  Exe body (annotate
0x796020-0x79604E): [0x8cf6d8] -> chitin; [chitin+0x91c] != 0 (the
3d-accelerated flag, cVideo-relative like the bpp at +0x7ea) -> return
nColor untouched (0x796047).  Else eax = BYTE [this+0x49] (m_nFade,
zero-extended), imul by nColor, cl = BYTE [0x8ba322]
(CVidMode::NUM_FADE_FRAMES -- the image carries 0x14, verified in the
vanilla exe, = ours' CVidMode.cpp:325 `= 20`), cdq, idiv ecx.  Ours
src/CVidMode.cpp:646 is the same arithmetic.

Stubs: none.  The 3d flag is union-planted into the chitin block at the
exe's frozen +0x91c and ours' live nested_offset(CChitin->cVideo->
m_bIs3dAccelerated); m_nFade comes from CASE['members'] (exe 0x49,
ours live).  NUM_FADE_FRAMES is planted to 8 on BOTH sides (exe image
byte at 0x8ba322, ours' static via map) so a constant-divisor codegen
shows up as a DIFF; the exe idiv proves a runtime divisor anyway.

Sets cover: the 3d pass-through (with m_nFade = 0 planted as a
tripwire -- an accidental division would return 0), and the fade arm
with m_nFade {20, 0, 255, 1} x nColor {positive, negative} including
the truncation-toward-zero (-1*1/8 = 0) and the 32-bit product wrap.
"""

import struct

EXE_G_CHITIN = 0x8CF6D8
EXE_OFF_3D = 0x91C
EXE_NUMFRAMES = 0x8BA322

CASE = {
    'name': 'CVidMode::ApplyFadeAmount',
    'short': 'VidMode::ApplyFadeAmount',
    'exe': 0x796020,
    'ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEHH@Z'),  # the INT overload (src line 646; three siblings share the plain name)
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xF4,      # exe sizeof (c799cb0); ctx['our_end'] enlarges
    'members': ('m_nFade',),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'numframes_orig': EXE_NUMFRAMES,
        'numframes_ours': ('map', '?NUM_FADE_FRAMES@CVidMode@@2EA'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    chitin = blk_alloc(0x1000)
    cblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nColor', cblk, 4, 'val')])
    m.set_arg('nColor', 0, struct.pack('<i', inp['color']))
    m.set_this(off['m_nFade'], struct.pack('<B', inp['fade']))
    # 3d flag: union plant, exe frozen +0x91c / ours live nested offset
    ours_3d = layout.nested_offset(ctx['pdb'], 'CChitin',
                                   ('cVideo', 'm_bIs3dAccelerated'))
    m.uc.mem_write(chitin + EXE_OFF_3D, struct.pack('<I', inp['is3d']))
    m.uc.mem_write(chitin + ours_3d, struct.pack('<I', inp['is3d']))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    # divisor: plant 8 into BOTH images so a baked-in constant shows
    m.uc.mem_write(addrs['numframes_' + side], struct.pack('<B', 8))
    return m


SETS = {
    # 3d set: pass-through; m_nFade = 0 trips any accidental division
    's1-3d-on':       dict(is3d=1, fade=0, color=0x000AB123),
    's2-3d-word':     dict(is3d=0x80000000, fade=255, color=1234),
    # fade arm: 400*20/8 = 1000
    's3-fade-base':   dict(is3d=0, fade=20, color=400),
    # m_nFade 0 -> 0
    's4-fade-zero':   dict(is3d=0, fade=0, color=-555),
    # max fade, negative color: (-7*255)/8 = -1785/8 = -223 (toward 0)
    's5-fade-max':    dict(is3d=0, fade=255, color=-7),
    # truncation toward zero: -1*1/8 = 0
    's6-fade-one':    dict(is3d=0, fade=1, color=-1),
    # 32-bit product wrap: 0x12345678*255 mod 2^32, then /8
    's7-fade-wrap':   dict(is3d=0, fade=255, color=0x12345678),
}
