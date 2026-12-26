"""0x7C4240 CVidCell::RenderTexture -- blit the FX surface as a GL quad.

exe (listing /tmp/t209/7c4240.txt, static cdecl, bare ret, 7 dwords):
x@[ebp+8] y@[ebp+0xc] &rFxRect@[ebp+0x10] dataPitch.cx/cy@[ebp+0x14/18]
&rClip@[ebp+0x1c] dwFlags@[ebp+0x20].  Guard (0x7C42A9-0x7C42DA):
x>rClip.right | y>rClip.bottom | x+width<rClip.left |
y+height<rClip.top -> bare ret (rt-cull).  Upload arm
(0x7C42E0): [g_pChitin(0x8CF6D8)+0x924] pitch3d -- VC6 hoists the 3
common tail pushes (texData 0x907B20, GL_UNSIGNED_BYTE 0x1401,
GL_RGBA 0x1908) before the branch: nonzero -> glTexImage2D
(slot 0x9079C8) w/h from .rdata [0x85DE50]/[0x85DE54] (512/512,
shipped initializers, no plant needed); zero -> glTexSubImage2D
(slot 0x9079E0) w/h = dataPitch.cx/cy.  Both: CheckResults3d(0)
DIRECT 0x7BEA80, receiver [engine+4] (engine=[chitin+0x3C4]).

Then the texcoord math: y3/y4 (flags&0x20 swap + -= clamp form),
x3/x4 (flags&0x10), x1/y1 clamp to rClip edges, x2/y2 to right/bottom
-- all fild/fdiv by .rdata 512s; the quad draws through
glTexCoord2f/glVertex3f so every float lands in the compared args.
glEnable(GL_BLEND) [0x907634], blend ladder [0x907530]:
flags&0x200 -> (SRC_COLOR, ONE_MINUS_SRC_COLOR); flags&0x8 ->
(ONE_MINUS_DST_COLOR, ONE); else (SRC_ALPHA, ONE_MINUS_SRC_ALPHA).
flags&0x80000000 -> modulate: r/g/b bytes of .rdata 0x8BAC88
(shipped -1 -> 255), brightness [vm+0xA8] ~((~B*~b)>>8), gamma
[vm+0xA9] nLight=(1<<LIGHT_SCALE[.rdata 0x85E856]=3)+g, >>3, clamp
0xff, then glColor4f [0x9075A8] -- **exe divides by 256.0f
(0x7C4751 fdiv [0x85EB80], .rdata == 0x43800000)**, ours said 255.0f
-- FIXED (b0ffdd215), proof set rt-color.  Quad: glBegin
[0x907524], 4x glTexCoord2f[0x907940]/glVertex3f[0x907A14]
(+SUB_PIXEL_SHIFT .rdata floats), glEnd [0x90763C]; flags&0x200
repeats blend/glBegin/quad/glEnd and glDisable(GL_BLEND) inside the
tail; final glDisable [0x907610] both paths.  GL slots stdcall both
sides (exe sites have no `add esp`; ours' slots P6G* = __stdcall*).

Fixture: g_pChitin slot plant (exe 0x8CF6D8 / ours map global),
chitin {engine@0x3C4, pitch3d@0x924}, engine[4]=VM, vm brightness/
gamma bytes asserted (exe 0xA8/0xA9 == ours layout CVideo3d),
rFxRect/rClip planted ref blocks, scalars in vals.  Ours offsets via
layout; FX 512s / 255->256 const / modulate color / LIGHT_SCALE are
shipped .rdata on both sides (no plants).  Sets: rt-main, rt-sub,
rt-flip20, rt-flip10, rt-blend200, rt-blend8, rt-cull, rt-clip,
rt-color (THE FIX PROOF), rt-bright, rt-gamma.
"""

import struct
from pathlib import Path

EXE_RUN = 0x7C4240
EXE_CR3 = 0x7BEA80            # CVidMode::CheckResults3d
EXE_GL = {                    # runtime GL fn-ptr slots (wglGetProcAddress)
    'gti2d': 0x9079C8,        # glTexImage2D (upload arm, pitch3d != 0)
    'gtsi2d': 0x9079E0,       # glTexSubImage2D (pitch3d == 0)
    'ge': 0x907634,           # glEnable
    'gbf': 0x907530,          # glBlendFunc
    'gc4f': 0x9075A8,         # glColor4f
    'gb': 0x907524,           # glBegin
    'ge2': 0x90763C,          # glEnd
    'gtc2f': 0x907940,        # glTexCoord2f
    'gv3f': 0x907A14,         # glVertex3f
    'gd': 0x907610,           # glDisable
}

# (key, stub name, nargs, mask_data_arg) -- mask = image-lane pointer
GL_SPEC = (
    ('gti2d', 'glTexImage2D', 9, True),
    ('gtsi2d', 'glTexSubImage2D', 9, True),
    ('ge', 'glEnable', 1, False),
    ('gbf', 'glBlendFunc', 2, False),
    ('gc4f', 'glColor4f', 4, False),
    ('gb', 'glBegin', 1, False),
    ('ge2', 'glEnd', 0, False),
    ('gtc2f', 'glTexCoord2f', 2, False),
    ('gv3f', 'glVertex3f', 3, False),
    ('gd', 'glDisable', 1, False),
)

OURS_GL = {
    'gti2d': '?glTexImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA',
    'gtsi2d': '?glTexSubImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA',
    'ge': '?glEnable@CVideo3d@@2P6GXI@ZA',
    'gbf': '?glBlendFunc@CVideo3d@@2P6GXII@ZA',
    'gc4f': '?glColor4f@CVideo3d@@2P6GXMMMM@ZA',
    'gb': '?glBegin@CVideo3d@@2P6GXI@ZA',
    'ge2': '?glEnd@CVideo3d@@2P6GXXZA',
    'gtc2f': '?glTexCoord2f@CVideo3d@@2P6GXMM@ZA',
    'gv3f': '?glVertex3f@CVideo3d@@2P6GXMMM@ZA',
    'gd': '?glDisable@CVideo3d@@2P6GXI@ZA',
}

CASE = {
    'name': 'CVidCell::RenderTexture',
    'short': 'VidCell::RenderTexture',
    'exe': EXE_RUN,
    'ours': ('map', '?RenderTexture@CVidCell@@SAXHHABVCRect@@VCSize@@0I@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': dict(
        cr3_ours=('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        gvm_ours=('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        gchitin_ours=('map', '?g_pChitin@@3PAVCChitin@@A'),
        **{key + '_ours': ('map', OURS_GL[key]) for key, _, _, _ in GL_SPEC}
    ),
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    p = struct.pack
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.nested_offset(
            pdb, 'CChitin', ('cVideo', 'field_13A')) == 0x924
        co = layout.our_offsets(pdb, 'CVidMode')  # vm block == CVidMode
        assert co['m_nBrightnessCorrection'][0] == 0xA8
        assert co['m_nGammaCorrection'][0] == 0xA9
        off_bright = co['m_nBrightnessCorrection'][0]
        off_gamma = co['m_nGammaCorrection'][0]
    else:
        off_bright, off_gamma = 0xA8, 0xA9

    this = blk_alloc(8)        # cdecl run: dummy ecx slot, unused
    rectblk = blk_alloc(0x10)  # const CRect& rFxRect
    clipblk = blk_alloc(0x10)  # const CRect& rClip
    chitin = blk_alloc(0x940)
    engine = blk_alloc(0x10)
    vm = blk_alloc(0x100)      # CVideo3d: brightness 0xA8, gamma 0xA9
    vals = blk_alloc(0x14)     # x, y, cx, cy, dwFlags

    m = Machine(side, pe, addrs[side], 'cdecl', this, 8,
                [('x', vals, 4, 'val'),
                 ('y', vals + 4, 4, 'val'),
                 ('rfx', rectblk, 0x10, 'ref'),
                 ('cx', vals + 8, 4, 'val'),
                 ('cy', vals + 0xC, 4, 'val'),
                 ('rclip', clipblk, 0x10, 'ref'),
                 ('flags', vals + 0x10, 4, 'val')])

    # ---- chitin/engine/vm ----
    m.uc.mem_write(chitin + 0x3C4, p('<I', engine))
    m.uc.mem_write(chitin + 0x924, p('<I', inp['pitch3d']))
    m.uc.mem_write(engine + 4, p('<I', vm))
    m.uc.mem_write(vm + off_bright, p('<B', inp['bright']))
    m.uc.mem_write(vm + off_gamma, p('<B', inp['gamma']))
    # ---- the two CRect refs + scalar args ----
    m.uc.mem_write(rectblk, p('<iiii', 0, 0, inp['rw'], inp['rh']))
    m.uc.mem_write(clipblk, p('<iiii', inp['cl'], inp['ct'],
                              inp['cr'], inp['cb']))
    m.uc.mem_write(vals, p('<iiIII', inp['x'], inp['y'],
                           inp['cx'], inp['cy'], inp['flags']))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    ours = side == 'ours'
    # 1. CheckResults3d -- DIRECT both sides, receiver = planted VM.
    m.add_stub({'name': 'CVidMode::CheckResults3d', 'kind': 'code',
                'addr': EXE_CR3 if not ours else addrs['cr3_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    if ours:
        # exe inlines GetCurrentVideoMode ([g+0x3C4] -> [engine+4])
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': vm}})
    # 2. GL slots -- stdcall both sides (callee pops); texData arg is an
    #    image-lane pointer (exe 0x907B20 literal vs ours' &texImageData)
    #    -> masked; every int/float arg compared as pushed bits.
    for key, nm, nargs, mask_data in GL_SPEC:
        spec = {'name': nm, 'kind': 'iat',
                'addr': EXE_GL[key] if not ours else addrs[key + '_ours'],
                'conv': 'stdcall', 'nargs': nargs, 'pop': 4 * nargs,
                'default': {'ret': 0}}
        if nargs and mask_data:
            spec['arg_masks'] = [None] * (nargs - 1) + [0]
        m.add_stub(spec)
    return m


def _s(**kw):
    base = dict(x=100, y=50, rw=64, rh=64, cl=0, ct=0, cr=300, cb=300,
                cx=64, cy=64, flags=0, pitch3d=1, bright=0, gamma=0)
    base.update(kw)
    return base


SET_LIST = (
    # pitch3d nonzero -> full glTexImage2D(512,512); SRC_ALPHA blend;
    # one quad; final glDisable
    ('rt-main', _s()),
    # pitch3d zero -> glTexSubImage2D(0,0,cx,cy) with the arg values
    ('rt-sub', _s(pitch3d=0)),
    # flags&0x20: y3/y4 swapped + the -= clamp form (vs y3 = /H form)
    ('rt-flip20', _s(flags=0x20)),
    # flags&0x10: x3/x4 swapped
    ('rt-flip10', _s(flags=0x10)),
    # flags&0x200: first blend arm AND the second quad + inner glDisable
    ('rt-blend200', _s(flags=0x200)),
    # flags&0x8: second blend arm, no second quad
    ('rt-blend8', _s(flags=0x8)),
    # GUARD: x/y beyond rClip.right/bottom -> bare ret, ZERO GL calls
    ('rt-cull', _s(x=5000, y=5000)),
    # x/y off the clip top-left -> x1/y1 clamp + x3/y3 offset math
    ('rt-clip', _s(x=-20, y=-10)),
    # flags&0x80000000: modulate 255,255,255 -> glColor4f /256 (THE
    # FIX PROOF: pre-fix ours divided by 255.0f and DIFFs the 4 args)
    ('rt-color', _s(flags=0x80000000)),
    # brightness 0x80: ~((~B*~b)>>8) per byte, then /256
    ('rt-bright', _s(flags=0x80000000, bright=0x80)),
    # gamma 2: nLight = (1<<3)+2, >>3, clamp 0xff, then /256
    ('rt-gamma', _s(flags=0x80000000, gamma=2)),
)

SETS = dict(SET_LIST)
