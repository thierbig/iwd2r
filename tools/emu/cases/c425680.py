"""0x425680 CBaldurChitin::SaveBitsPerPixel(USHORT nBpp) -> void.

INI persistence of Program Options / BitsPerPixel (survey row; ours
src/CBaldurChitin.cpp:1889).  Listing 0x425680..0x425704 (exe) vs ours:

    switch (nBpp & 0xffff)                       exe: `mov eax,[esp+4]` +
                                                `and eax,0xffff` +
                                                cmp 16/24/32 arms; ours
                                                reads `word [ebp+8]` +
                                                movzx -- same low-word
                                                semantics; upper 16 bits
                                                of the pushed dword are a
                                                dropped lane (both sides
                                                discard them)
    GetIniFileName()                             VIRTUAL vcall [ecx] ->
                                                call [vt+0xA0] on BOTH
                                                sides (exe 0x425698/
                                                0x4256a4/0x4256c5/
                                                0x4256e6; ours 0x48fa9c/
                                                0x48fabc) -- the planted
                                                fake vtable's slot 0xA0
                                                fires one shared vstub;
                                                if ours' vtable slot ever
                                                drifts off 0xA0 the call
                                                lands on an unstubbed
                                                address and the set
                                                ERRORS -- the slot parity
                                                is checked by firing
    WritePrivateProfileStringA(                  exe: IAT call [0x847308]
    "Program Options", "BitsPerPixel",           stdcall ret 4; ours:
    value, GetIniFileName())                     compat cdecl
                                                ?WritePrivateProfileStringA@@
                                                YAHPBD000@Z (caller `add
                                                esp,0x10`) through the ILT
                                                thunk -- 4 lanes compared
                                                BY CONTENT via arg_cstr
                                                (each side pushes its own
                                                image's .rdata literals)

THE FINDING (default-arm drift): exe cmp 16/24/32 with NO match falls
into 0x425698, does the vcall, then `jmp 0x4256ec` into the SHARED 16
tail (0x4256ed push "16") -- ANY other bpp value still persists "16"
(0x4256e4 is the 16-arm entry, 0x4256ec the shared no-vcall tail).
Ours had only the 3 cases and jumped straight to `pop ebp; ret 4`
(0x48fada pre-fix) -- nothing written for other bpp.  FIXED: ours now
has a default arm writing "16" (exe 0x425698/0x4256ec cited in src).

Comparison surface = stub stream: one GetIniFileName vstub ret + one
WritePrivateProfileStringA call with 4 cstr lanes per arm taken.  No
stores in the body; the pushed literals live in each image's .rdata
(exe 0x8a6d64/0x8a6d90/0x8a7048-0x8a7050, ours 0xc4a8dc-0xc4a8f4).

Plants: fake vtable blk at this+0 with slot 0xA0 -> shared vstub
(STUB_PAGE), an ini-path blk ("baldur.ini") returned by the vstub on
both sides (same blk token both sides), nBpp scalar through
blk_alloc + set_arg.

Expected verdicts: all sets EQUAL post-fix -- same vcall + same 4-lane
WPPS call per arm taken.
"""

import struct
from pathlib import Path

# exe side: frozen.  ours side: vtable slot 0xA0 parity is enforced by
# firing (a drifted slot calls an unstubbed address -> ERROR).
EXE_VTBL_SLOT = 0xA0      # CBaldurChitin::GetIniFileName vtable slot
EXE_WPPS_IAT = 0x847308   # WritePrivateProfileStringA IAT slot

CASE = {
    'name': 'CBaldurChitin::SaveBitsPerPixel',
    'short': 'CBaldurChitin-SaveBitsPerPixel',
    'exe': 0x425680,
    'ours': ('map', '?SaveBitsPerPixel@CBaldurChitin@@UAEXG@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'wpps': EXE_WPPS_IAT,
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x104)
    ini = blk_alloc(0x20)
    bpp = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nBpp', bpp, 4, 'val')])
    m.set_arg('nBpp', 0, struct.pack('<I', inp['bpp']))

    # -- plants ------------------------------------------------------------
    # this->vtable -> slot 0xA0 = the shared GetIniFileName vstub; the
    # vstub hands back the ini-path blk so the 4th WPPS lane derefs to
    # the same cstr token on both sides.
    m.uc.mem_write(ini, b'baldur.ini\0')
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + EXE_VTBL_SLOT, struct.pack('<I', STUB_PAGE + 0x100))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurChitin::GetIniFileName (vcall)',
                'kind': 'code', 'addr': STUB_PAGE + 0x100,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'rets': [ini]})
    # exe: kernel32 IAT stdcall ret 4; ours: compat cdecl (caller pops).
    # All 4 lanes compared by pointed-to bytes -- raw pointer tokens can
    # never match across images.
    m.add_stub({'name': 'WritePrivateProfileStringA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wpps'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, True, True],
                'default': {'ret': 1}})
    return m


W = dict(bpp=16)

SETS = {
    # 16/24/32 arms: three distinct value literals
    'bpp-16': dict(W),
    'bpp-24': dict(W, bpp=24),
    'bpp-32': dict(W, bpp=32),
    # THE FINDING: any other bpp still writes "16" (exe default arm)
    'bpp-other': dict(W, bpp=9),
    # upper garbage bits dropped both sides (exe and/0xffff, ours word
    # read) -> 0x0016 lands in the default arm
    'bpp-mask-hi': dict(W, bpp=0xABCD0016),
}
