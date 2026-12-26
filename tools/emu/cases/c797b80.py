"""0x797B80 CVidMode::DrawLine -- bpp dispatcher + channel packing.

exe shape (listing verified in-session, /tmp/t110/exe797b80.txt): thiscall,
ret 0x20 (8 stack args x1 y1 x2 y2 ddsd rsurf color clip -- DrawThickLine's
extra int arg is absent here).  Gate 0x797b90 reads g_pChitin [0x8cf6d8] ->
word [cVideo+0x7ea] m_nBpp, then vcalls through [this] slot 0x9c (16bpp),
0xa0 (24bpp), 0xa4 (32bpp) -- ours' vtable slots match (src/CVidMode.h
009C/00A0/00A4 pins).  lPitch divide: 32bpp sar 2 (0x797c04), 16bpp sar 1
(0x797d04), 24bpp raw (0x797c76); ddsd fields at exe +0x10 lPitch /
+0x24 lpSurface (ours' platform/ddraw_shim.h DDSURFACEDECL matches 1:1).
Default arm (bpp not 16/24/32): pop regs, xor eax,eax, ret 0x20 -> FALSE,
empty call stream.

Channel packing (COLORREF 0x00bbggrr, red = LOW byte): 16bpp
0x797cb0..0x797d00 uses cl=[this+0xc6] G>>C6 <<[this+0xae] /
cl=[this+0xca] B>>CA <<[this+0xb2] / cl=[this+0xc2] R>>C2 <<[this+0xaa];
24/32bpp 0x797bdf..0x797bf7 + 0x797c2a/36/3e use G<<[this+0xae] |
B<<[this+0xb2] | R<<[this+0xaa].  ours (src/CVidMode.cpp under
// 0x797B80): identical pairing -- (R>>field_C2)<<m_dwRBitShift |
(G>>field_C6)<<m_dwGBitShift | (B>>field_CA)<<m_dwBBitShift; 24/32bpp
B<<B | G<<G | R<<R.  The sets below give every member a distinct value
(s4 makes rshr != bshr and every shift byte distinct) so any
member/channel mispairing on ours lands as a DIFF in the recorded
packed-color arg.

Stubs: the three DrawLineNN targets are OBSERVED iat stubs on a synthetic
vtable planted at [this]; recorded streams (receiver + 9 args x1 y1 x2 y2
lpSurface lPitch rsurf packedcolor clip) are the check.  bClipped is
pushed FIRST (pre-switch, exe 0x797bbd) and the dispatcher pushes lpSurface
(lPitch', packed color, rsurf pre-loaded before the switch) then x1 y1 x2 y2
-- 9 stack args -> callee ret 0x24 (pop 36); the dispatcher itself stays
ret 0x20 (8 args).  g_pChitin planted per side with the SAME block
addresses (BLK_PTR reset per set); ours-side offsets via live layout
(CChitin cVideo + CVideo m_nBpp, CVidMode shift members), exe side uses
its own pinned literals.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidMode::DrawLine',
    'short': 'bpp dispatcher: vcall 0x9c/0xa0/0xa4 + R/G/B shift packing',
    'exe': 0x797B80,
    'ours': ('map',
             '?DrawLine@CVidMode@@UAEHHHHHABUDDSURFACEDESC@@'
             'ABVCRect@@IE@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x100,
    'members': ('m_dwRBitShift', 'm_dwGBitShift', 'm_dwBBitShift',
                'field_C2', 'field_C6', 'field_CA'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,        # g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

SETS = {
    # 32bpp: distinct shl members 3/7/11 -- catches any R/B name swap
    's1-32bpp': {
        'bpp': 32, 'rshl': 3, 'gshl': 7, 'bshl': 11,
        'rshr': 0, 'gshr': 0, 'bshr': 0,
        'r': 0x11, 'g': 0x22, 'b': 0x33,
        'x1': 10, 'y1': 20, 'x2': 300, 'y2': 200,
        'pitch': 1280, 'clip': 1,
    },
    # 24bpp: raw lPitch path, clip=0, different shifts + color
    's2-24bpp': {
        'bpp': 24, 'rshl': 5, 'gshl': 9, 'bshl': 13,
        'rshr': 1, 'gshr': 2, 'bshr': 3,
        'r': 0x44, 'g': 0x55, 'b': 0x66,
        'x1': 0, 'y1': 0, 'x2': 99, 'y2': 101,
        'pitch': 300, 'clip': 0,
    },
    # 16bpp 565-realistic: R11/G5/B0 shl, R3/G2/B3 shr
    's3-16bpp-565': {
        'bpp': 16, 'rshl': 11, 'gshl': 5, 'bshl': 0,
        'rshr': 3, 'gshr': 2, 'bshr': 3,
        'r': 0xF8, 'g': 0x84, 'b': 0x42,
        'x1': 1, 'y1': 2, 'x2': 3, 'y2': 4,
        'pitch': 640, 'clip': 1,
    },
    # 16bpp with every byte distinct (rshr=1, gshr=4, bshr=6) -- pins
    # the C2=red / CA=blue shr-byte pairing; a swap changes packed color
    's4-16bpp-shr-split': {
        'bpp': 16, 'rshl': 2, 'gshl': 6, 'bshl': 9,
        'rshr': 1, 'gshr': 4, 'bshr': 6,
        'r': 0xF0, 'g': 0xAA, 'b': 0x0F,
        'x1': -5, 'y1': 7, 'x2': 640, 'y2': -9,
        'pitch': 111, 'clip': 1,
    },
    # 32bpp realistic 888 shifts, clipped=0
    's5-32bpp-888': {
        'bpp': 32, 'rshl': 16, 'gshl': 8, 'bshl': 0,
        'rshr': 2, 'gshr': 3, 'bshr': 4,
        'r': 0x80, 'g': 0x40, 'b': 0x20,
        'x1': 7, 'y1': 8, 'x2': 9, 'y2': 10,
        'pitch': 1024, 'clip': 0,
    },
    # bpp 8 -> default arm: FALSE, zero calls
    's6-bad-bpp': {
        'bpp': 8, 'rshl': 1, 'gshl': 2, 'bshl': 3,
        'rshr': 1, 'gshr': 1, 'bshr': 1,
        'r': 0x10, 'g': 0x20, 'b': 0x30,
        'x1': 1, 'y1': 1, 'x2': 2, 'y2': 2,
        'pitch': 100, 'clip': 1,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    vt = blk_alloc(0x100)          # synthetic vtable, slots 0x9c/0xa0/0xa4
    ch = blk_alloc(0x940)          # CChitin record: cVideo m_nBpp tail
    ddsd = blk_alloc(0x30)
    rsurf = blk_alloc(0x10)
    surface = blk_alloc(0x20)      # lpSurface target, pass-through value
    cells = {n: blk_alloc(4) for n in
             ('x1', 'y1', 'x2', 'y2', 'color', 'clip')}

    m = Machine(side, pe, addrs[side], 'thiscall', vm, size, [
        ('x1', cells['x1'], 4, 'val'),
        ('y1', cells['y1'], 4, 'val'),
        ('x2', cells['x2'], 4, 'val'),
        ('y2', cells['y2'], 4, 'val'),
        ('ddsd', ddsd, 0x30, 'ref'),
        ('rsurf', rsurf, 0x10, 'ref'),
        ('color', cells['color'], 4, 'val'),
        ('clip', cells['clip'], 4, 'val'),
    ])

    m.uc.mem_write(cells['x1'], pack('<i', inp['x1']))
    m.uc.mem_write(cells['y1'], pack('<i', inp['y1']))
    m.uc.mem_write(cells['x2'], pack('<i', inp['x2']))
    m.uc.mem_write(cells['y2'], pack('<i', inp['y2']))
    m.uc.mem_write(cells['color'],
                   pack('<I', inp['r'] | (inp['g'] << 8) | (inp['b'] << 16)))
    m.uc.mem_write(cells['clip'], pack('<I', inp['clip']))
    m.uc.mem_write(ddsd + 0x10, pack('<i', inp['pitch']))   # lPitch
    m.uc.mem_write(ddsd + 0x24, pack('<I', surface))        # lpSurface

    # this-object: vptr + shift members (exe +0xaa/0xae/0xb2 dwords,
    # +0xc2/0xc6/0xca bytes; ours via live header-comment offsets)
    m.uc.mem_write(vm, pack('<I', vt))
    m.uc.mem_write(vm + off['m_dwRBitShift'], pack('<I', inp['rshl']))
    m.uc.mem_write(vm + off['m_dwGBitShift'], pack('<I', inp['gshl']))
    m.uc.mem_write(vm + off['m_dwBBitShift'], pack('<I', inp['bshl']))
    m.uc.mem_write(vm + off['field_C2'], pack('<B', inp['rshr']))
    m.uc.mem_write(vm + off['field_C6'], pack('<B', inp['gshr']))
    m.uc.mem_write(vm + off['field_CA'], pack('<B', inp['bshr']))

    # g_pChitin -> cVideo.m_nBpp (exe literal +0x7ea; ours nested live)
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', ch))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        choff = layout.our_offsets(pdb, 'CChitin')
        voff = layout.our_offsets(pdb, 'CVideo')
        bpp_at = choff['cVideo'][0] + voff['m_nBpp'][0]
    else:
        bpp_at = 0x7EA
    m.uc.mem_write(ch + bpp_at, pack('<H', inp['bpp']))

    # the three bpp arms are observed iat stubs on the synthetic vtable;
    # recorded streams (receiver + x1 y1 x2 y2 lpSurface lPitch rsurf
    # color clip) are the check.  bClipped is pushed FIRST (pre-switch,
    # exe 0x797bbd) and lpSurface/lPitch'/packed/rsurf before the coord
    # reloads -> each arm pushes 9 stack args, callee ret 0x24 (pop 36);
    # the dispatcher itself stays ret 0x20 (8 args).
    for slot, nm in ((0x9C, 'DrawLine16'), (0xA0, 'DrawLine24'),
                     (0xA4, 'DrawLine32')):
        m.add_stub({'name': nm, 'addr': vt + slot, 'conv': 'thiscall',
                    'nargs': 9, 'pop': 36, 'ret': 1, 'kind': 'iat'})
    return m
