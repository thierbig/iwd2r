"""0x5D2D20 CInfTileSet::RenderTexture(INT nTextureId, const CRect& rDest,
INT x, INT y, const TILE_CODE& tileCode, DWORD dwFlags) -> void (thiscall,
ret 0x18 -- 6 stack args, listing /tmp/task113/5D2D20.asm).

Shape (exe): clip gates against the 64px tile quad -- 0x5D2D2A `x + 0x40 <
rDest.left`, 0x5D2D38 `x > rDest.right`, 0x5D2D48 `y + 0x40 < rDest.top`,
0x5D2D4F `y > rDest.bottom`, any hit jumps 0x5D2DCC (no CVidTile call, no
ring append).  Flag map 0x5D2D54: `mov eax,[0x85192C]` (TRANSLUCENT == 2,
identical static bytes in both images per c5d2b90 -- no planting) then
`and eax,[esp+0x24]` / `neg` / `sbb` / `and eax,2` -> (dwFlags & 2) ? 2 : 0.
Call 0x5D2D68-0x5D2D70: this+8 (m_cVidTile) in ecx, pushes (flagValue, y, x,
&rDest), edx = nTextureId (0x5D2D5D `[esp+0x10]`), callee 0x7C64F0
CVidTile::RenderTexture pops 0x14 -- stubbed BOTH sides ('code' hook on the
exe body / ours' real map symbol) so the 5-arg stream compares.
Ring append 0x5D2D75-0x5D2DC6: m_nTextures at 0x8F2700, entry stride 16
(`shl eax,4`), TEXTURE entries at 0x8E7E40 -- entry layout {left +0, top +2,
right +4, bottom +6, x +8, y +A (both WORD), tileCode +C (DWORD, read from
[&tileCode] at 0x5D2DB9 after the callee popped)} then m_nTextures++ at
0x5D2DC6.  Ours mirrors this as `static TEXTURE m_aTextures[2700];
static int m_nTextures;` (src/CInfinity.h:63-73, body src/CInfinity.cpp:738-762),
same entry layout {SHORT left,top,right,bottom,x,y; TILE_CODE tileCode}
(src/CInfinity.h:29-37).

Verification: the write lane cannot compare 'image'-region writes (RVAs
differ per image), so CASE['image'] byte-compares exe 0x8E7E40..+0x3F
(entries 0..3) against ours' m_aTextures base live-resolved from the map,
and 0x8F2700 against ours' m_nTextures.  Entry 0 covers the field layout in
sets A-C; set H pre-seeds the counter to 3 on both sides and appends entry 3
(exe 0x8E7E70 == ours base+0x30 within the same 0x40 window) proving the
<<4 stride; the counter watch pins m_nTextures 0->1 / 3->4.  Clip sets D-G
expect NO ring write and the counter left untouched.  Each side reads its
own TRANSLUCENT static (==2 in both images, c5d2b90 precedent).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CInfTileSet::RenderTexture',
    'short': 'CInfTileSet RenderTexture: clip gates, TRANSLUCENT flag map, '
             'CVidTile call, texture ring append (layout + <<4 stride)',
    'exe': 0x5D2D20,
    'ours': ('map', '?RenderTexture@CInfTileSet@@QAEXHABVCRect@@HHABUTILE_CODE@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'rt_orig': 0x7C64F0,                       # exe CVidTile::RenderTexture
        'rt_ours': ('map', '?RenderTexture@CVidTile@@QAEXHABVCRect@@HHI@Z'),
        'ring_orig': 0x8E7E40,                     # exe m_aTextures
        'ring_ours': ('map', '?m_aTextures@CInfTileSet@@2PAUTEXTURE@@A'),
        'cnt_orig': 0x8F2700,                      # exe m_nTextures
        'cnt_ours': ('map', '?m_nTextures@CInfTileSet@@2HA'),
    },
    'image': [
        {'name': 'ring0-3', 'orig': 0x8E7E40,
         'ours': ('map', '?m_aTextures@CInfTileSet@@2PAUTEXTURE@@A'), 'size': 0x40},
        {'name': 'm_nTextures', 'orig': 0x8F2700,
         'ours': ('map', '?m_nTextures@CInfTileSet@@2HA'), 'size': 4},
    ],
}

RECT = (100, 200, 300, 400)          # left, top, right, bottom
INSIDE = (150, 250)                  # x, y inside all four gates


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    rect = blk_alloc(0x10)
    tcode = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nTextureId', blk_alloc(4), 4, 'val'),
                 ('pRect', rect, 0x10, 'ref'),
                 ('x', blk_alloc(4), 4, 'val'),
                 ('y', blk_alloc(4), 4, 'val'),
                 ('pTileCode', tcode, 4, 'ref'),
                 ('dwFlags', blk_alloc(4), 4, 'val')])
    m.set_arg('nTextureId', 0, struct.pack('<i', inp['texid']))
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['dwf']))
    m.uc.mem_write(rect, struct.pack('<4i', *RECT))
    m.uc.mem_write(tcode, struct.pack('<I', inp['tcode']))
    # pre-seed m_nTextures (0 normally; 3 in set H to exercise the stride)
    m.uc.mem_write(addrs['cnt_' + side], struct.pack('<i', inp['seed']))
    m.add_stub({'name': 'CVidTile::RenderTexture', 'kind': 'code',
                'addr': addrs['rt_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [None] * 6, 'default': {'ret': 0}})
    return m


SETS = {
    # hits the CVidTile call + appends ring entry 0, counter 0->1
    'A-call-notrans': dict(texid=7, x=INSIDE[0], y=INSIDE[1], dwf=0,
                           tcode=0x11223344, seed=0),
    # TRANSLUCENT set: the stub's flag arg must be 2
    'B-call-trans': dict(texid=7, x=INSIDE[0], y=INSIDE[1], dwf=2,
                         tcode=0xA1B2C3D4, seed=0),
    # an unrelated flag bit must NOT map to 2 (mask exercise at 0x5D2D54)
    'C-call-otherbit': dict(texid=0, x=INSIDE[0], y=INSIDE[1], dwf=0x10,
                            tcode=0x0F0F0F0F, seed=0),
    # clip gates: no CVidTile call, no ring write, counter untouched
    'D-clip-left': dict(texid=1, x=30, y=INSIDE[1], dwf=2, tcode=1, seed=0),
    'E-clip-right': dict(texid=1, x=350, y=INSIDE[1], dwf=2, tcode=1, seed=0),
    'F-clip-top': dict(texid=1, x=INSIDE[0], y=130, dwf=2, tcode=1, seed=0),
    'G-clip-bottom': dict(texid=1, x=INSIDE[0], y=450, dwf=2, tcode=1, seed=0),
    # counter 3 -> entry 3 lands at base+0x30 inside the 0x40 watch window
    'H-seed3-stride': dict(texid=-1, x=INSIDE[0], y=INSIDE[1], dwf=2,
                           tcode=0x55AA55AA, seed=3),
}
