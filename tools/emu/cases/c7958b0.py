"""0x7958B0 CVideo::SetBitsPerPixels(WORD nNewBpp, BYTE a3) -> void.

exe (iwd2.exe 0x7958B0, 78 bytes):
  - switch on nNewBpp (word [esp+4]): 16/24/32 -> store BOTH members
    (word [this],cx + word [this+2],cx at 0x7958D6; exe holds this in
    eax and the arg in cx), else default -> both members = 0x10
    (0x7958C2..0x7958CB).
  - flag: byte [esp+8] into cl (0x7958DD), test/je 0x7958FB -> 0 means
    no call.
  - g_pChitin guard: mov ecx,[0x8CF6D8] (0x7958E5), test/je 0x7958FB.
  - vcall: mov ax,word [eax] (m_nBpp AFTER the store, 0x7958EF), mov
    edx,[ecx], push eax, call [edx+0xB0] (0x7958F6) -- CChitin::
    SaveBitsPerPixel; ret 8 at 0x7958FB.
  - mangled params QAEXGE@Z: G = unsigned short, E = unsigned char --
    the flag is read at BYTE granularity.

ours (src/CVideo.cpp SetBitsPerPixels, map ?SetBitsPerPixels@CVideo@@
QAEXGE@Z -> 0x826520): identical.  Same mangled signature; arg loaded
16-bit then movzx (0x826523/0x826527), same 0x10/0x18/0x20 compare
chain, word stores at [ecx]/[ecx+2] with ecx = this held live
(0x82653C..0x82654E), default 0x10 both; flag compared at byte
granularity (cmp byte [ebp+0xc],0 at 0x826544's je chain), g_pChitin
global, movzx edx + push (CLEAN high bits, 0x82654B/0x826560), same
vtable slot call [eax+0xB0] at 0x826561, ret 8.

Stub design (c795700 chitin pattern): synthetic CChitin vfptr -> cvt,
slot +0xB0 self-seeded on both sides (exe and ours share the +0xB0
SaveBitsPerPixel slot).  The stub is THISCALL on both sides: exe's ecx
at the vcall is still g_pChitin (loaded 0x7958E5, only edx clobbered),
ours' ecx is g_pChitin too, so each side records [gch, pushed_arg] --
this compared full width, the pushed arg at 16 bits only.  That 0xFFFF
mask is honest, not stepped-around: the exe pushes eax with dirty high
bits (mov ax,word [eax] at 0x7958EF leaves the video-this high half in
eax), ours pushes a movzx'd edx; the upper half of a sub-dword
argument is unspecified by the x86 ABI.

CVideo layout (exe == ours PDB, sizeof 360 pack(2)):
  +0 m_nBpp (word), +2 m_nNextBpp (word).

Sets: ok16/ok24/ok32 (flag 1, vcall fires with the STORED m_nBpp,
mbpp seeded differently from bpp to prove the arg is the post-store
value); def17 (bpp 17 -> both members 0x10, vcall fires with 0x10);
flag0 (flag 0 -> no call); flaghi (flag 0x100 -> byte read is 0 ->
no call, pins ours' unsigned-char flag); nochitin (g_pChitin NULL ->
no call).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVideo::SetBitsPerPixels',
    'short': 'setbitsperpixels',
    'exe': 0x7958B0,
    'ours': 'CVideo::SetBitsPerPixels',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_nBpp', 'm_nNextBpp'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {'gchitin': 0x8CF6D8,
              'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')},
}

SETS = {
    # supported: store both members = bpp, then SaveBitsPerPixel(m_nBpp)
    'ok16': dict(bpp=16, mbpp=32, flag=1, chitin=True),
    'ok24': dict(bpp=24, mbpp=16, flag=1, chitin=True),
    'ok32': dict(bpp=32, mbpp=24, flag=1, chitin=True),
    # default arm: both members = 0x10, SaveBitsPerPixel(0x10)
    'def17': dict(bpp=17, mbpp=8, flag=1, chitin=True),
    # flag byte 0 -> no call (members still stored)
    'flag0': dict(bpp=16, mbpp=16, flag=0, chitin=True),
    # flag 0x100: byte read is 0 -> no call (pins ours' unsigned char)
    'flaghi': dict(bpp=16, mbpp=16, flag=0x100, chitin=True),
    # flag 1 but g_pChitin NULL -> no call
    'nocht': dict(bpp=24, mbpp=8, flag=1, chitin=False),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    cell = blk_alloc(8)    # nNewBpp
    cell2 = blk_alloc(8)   # a3

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_bpp = layout.nested_offset(pdb, 'CVideo', ('m_nBpp',))
        o_next = layout.nested_offset(pdb, 'CVideo', ('m_nNextBpp',))
        gchitin = addrs['gchitin_ours']
    else:
        o_bpp, o_next = 0, 2
        gchitin = addrs['gchitin']

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nNewBpp', cell, 4, 'val'), ('a3', cell2, 4, 'val')])

    # 'val' args: start() reads the cell contents, so seed them
    m.uc.mem_write(cell, pack('<I', inp['bpp']))
    m.uc.mem_write(cell2, pack('<I', inp['flag']))

    # synthetic CChitin: vfptr -> cvt, SaveBitsPerPixel slot +0xB0
    # self-seeded (same slot both sides).  NULL g_pChitin for nochitin.
    gch = blk_alloc(0x1000)
    m.uc.mem_write(gchitin,
                   pack('<I', gch if inp['chitin'] else 0))
    if inp['chitin']:
        cvt = blk_alloc(0x100)
        m.uc.mem_write(gch, pack('<I', cvt))
        m.uc.mem_write(cvt + 0xB0, pack('<I', cvt + 0xB0))
        m.add_stub({'name': 'CChitin::SaveBitsPerPixel',
                    'addr': cvt + 0xB0, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'rets': [],
                    'arg_masks': [None, 0xFFFF]})

    # m_nBpp/m_nNextBpp start at mbpp (seeded different from bpp so the
    # vcall arg proves it reads the POST-STORE m_nBpp)
    m.uc.mem_write(this + o_bpp, pack('<H', inp['mbpp']))
    m.uc.mem_write(this + o_next, pack('<H', inp['mbpp']))

    return m
