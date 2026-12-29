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

Second read (Task 259): the whole listing against the source, statement
for statement: same.  Guard jg/jg/jl/jl 0x7C42A9-0x7C42DA; upload arm
(DWORD test of [chitin+0x924] 0x7C42FA); y3/y4 and x3/x4 for both flags
(byte tests 0x7C435F / 0x7C4451); the -= clamp forms, which convert an
int difference (0x7C4393, 0x7C43C2, 0x7C4483, 0x7C44B2); glEnable and the
ladder (0x7C4572 and eax,0x200; 0x7C459D test bl,8) with a CheckResults3d
after each; modulate (byte NOTs, shr 8, shr 3, jbe clamp, /256.0f); the
four vertices in order; glEnd; the 0x200 second pass (SRC_COLOR, ONE);
both glDisable tails.
ONE DIFFERENCE, FIXED: ours converted the int sum and the int
differences, the exe converts apart and adds or subtracts as floats:
x2 = float(w) + x1 (0x7C4279 fld float(w); 0x7C427C fadd [ebp-0xC]),
y2 (0x7C429A/0x7C429D), y3 = (float(top) - float(y)) / H (0x7C4411
fsub [ebp-8]), x3 (0x7C4505 fsub [ebp-0xC]), and on the far edge, with
the y2/x2 from before the clamp, y4 = (float(h) - (y2 - float(bottom)))
/ H (0x7C4439 fsub, 0x7C4442 fsubr [ebp-0x28]), x4 (0x7C452B, 0x7C4534).
The same below 2^24, one ulp past it: rt-big-x2/y2 (exe 0x4B800032, ours
0x4B800033), rt-big-y3/x3 (0x47000000 / 0x47000001), rt-big-y4/x4
(0x3E480000 / 0x3E460000) were DIFF before the fix.
New sets: guard arms two to four alone (rt-cull-y/left/top: blocks 3, 4,
5); x == right (rt-edge); rFxRect left/top nonzero (rt-rect-off); each
no-flag clamp arm alone and all four (rt-clip-ytop/ybot/xright/all);
0x20, 0x10 and both with clamps (rt-flip20/10/30-clip); 0x208 and
0x80000200; pitch3d zero with other cx/cy and a high word only (rt-sub-cx,
rt-pitch-hi); a colour below 255 so gamma keeps channels (jbe) and clamps
others (rt-color-rgb/g1/g2/bg/bff); no engine ([chitin+0x3C4] = 0), every
CheckResults3d on a NULL mode (rt-nullvm, rt-nullvm-8, rt-nullvm-200).
38 of the 40 jump targets of the listing are block starts now (30 before).
Not tested (second read): flags&0x80000000 with no engine (0x7C4647,
0x7C46B6: the exe reads the mode's bytes through a NULL mode, a fault);
sizes past 2^24 in the 0x10/0x20 arms (int conversions there, as ours);
the GL and CheckResults3d bodies (stubs); a float build that rounds every
operation where the exe's x87 chain rounds once.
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
        color_ours=('map', '?dword_8BAC88@CVidCell@@2IA'),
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
    m.uc.mem_write(chitin + 0x3C4,
                   p('<I', engine if inp['engine'] else 0))
    m.uc.mem_write(chitin + 0x924, p('<I', inp['pitch3d']))
    m.uc.mem_write(engine + 4, p('<I', vm))
    m.uc.mem_write(vm + off_bright, p('<B', inp['bright']))
    m.uc.mem_write(vm + off_gamma, p('<B', inp['gamma']))
    # ---- the two CRect refs + scalar args ----
    m.uc.mem_write(rectblk, p('<iiii', inp['rl'], inp['rt'],
                              inp['rw'], inp['rh']))
    m.uc.mem_write(clipblk, p('<iiii', inp['cl'], inp['ct'],
                              inp['cr'], inp['cb']))
    m.uc.mem_write(vals, p('<iiIII', inp['x'], inp['y'],
                           inp['cx'], inp['cy'], inp['flags']))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, p('<I', chitin))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chitin))

    ours = side == 'ours'
    # modulate colour (.rdata on the exe, shipped -1; planted per set so the
    # gamma clamp arm has channels below 255 to keep)
    m.uc.mem_write(0x8BAC88 if not ours else addrs['color_ours'],
                   p('<I', inp['color']))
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
                    'default': {'ret': vm if inp['engine'] else 0}})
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
    base = dict(x=100, y=50, rl=0, rt=0, rw=64, rh=64, cl=0, ct=0,
                cr=300, cb=300, cx=64, cy=64, flags=0, pitch3d=1, bright=0,
                gamma=0, color=0xFFFFFFFF, engine=1)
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
    # ---- second read (Task 259) ----
    # guard arms two to four, each alone (rt-cull only ever took the first)
    ('rt-cull-y', _s(y=5000)),
    ('rt-cull-left', _s(x=-5000)),
    ('rt-cull-top', _s(y=-5000)),
    # x == right and y == bottom (jg is strict) and both far edges over:
    # not culled, x2/y2 clamped, x4/y4 = 0
    ('rt-edge', _s(x=300, y=300, rw=200, rh=200)),
    # rFxRect left/top nonzero: width 56, height 48, y3 = 16/512
    ('rt-rect-off', _s(rl=8, rt=16)),
    # no-flag arms: y < top, y+h > bottom, x+w > right, then all four
    ('rt-clip-ytop', _s(y=-10, ct=40)),
    ('rt-clip-ybot', _s(y=250, cb=300)),
    ('rt-clip-xright', _s(x=250, cr=300)),
    ('rt-clip-all', _s(x=-20, y=-10, rw=300, rh=300,
                       cl=16, ct=8, cr=120, cb=110)),
    # 0x20 / 0x10 / both, each with its -= clamp arm
    ('rt-flip20-clip', _s(flags=0x20, y=-10, rh=300, ct=8, cb=110)),
    ('rt-flip10-clip', _s(flags=0x10, x=-20, rw=300, cl=16, cr=120)),
    ('rt-flip30-clip', _s(flags=0x30, x=-20, y=-10, rw=300, rh=300,
                          cl=16, ct=8, cr=120, cb=110)),
    # 0x200 wins over 0x8; modulate together with the second pass
    ('rt-blend208', _s(flags=0x208)),
    ('rt-color200', _s(flags=0x80000200)),
    # pitch3d zero with other cx/cy; a high word alone (DWORD test)
    ('rt-sub-cx', _s(pitch3d=0, cx=0x1234, cy=0x56)),  # lint: ok
    ('rt-pitch-hi', _s(pitch3d=0x10000)),
    # colour below 255: gamma keeps a channel (jbe) and clamps another
    ('rt-color-rgb', _s(flags=0x80000000, color=0x0032C896)),
    ('rt-color-g1', _s(flags=0x80000000, color=0x0032C896, gamma=1)),
    ('rt-color-g2', _s(flags=0x80000000, color=0x002864F0, gamma=2)),
    ('rt-color-bg', _s(flags=0x80000000, color=0x003264C8,
                       bright=0x80, gamma=3)),
    ('rt-color-bff', _s(flags=0x80000000, color=0x0032C896, bright=0xFF)),
    # no engine ([chitin+0x3C4] = 0): every CheckResults3d gets a NULL mode
    ('rt-nullvm', _s(engine=0)),
    ('rt-nullvm-8', _s(engine=0, flags=0x8)),
    ('rt-nullvm-200', _s(engine=0, flags=0x200)),
    # ---- sizes past 2^24: the exe adds and subtracts as floats ----
    ('rt-big-x2', _s(x=101, rw=16777217, cr=0x7FFFFFFF, cb=0x7FFFFFFF)),  # lint: ok
    ('rt-big-y2', _s(y=101, rh=16777217, cr=0x7FFFFFFF, cb=0x7FFFFFFF)),  # lint: ok
    ('rt-big-y3', _s(y=-1, ct=16777217, cb=0x7FFFFFFF, cr=0x7FFFFFFF,  # lint: ok
                     rh=0x7FFFFFFF)),
    ('rt-big-y4', _s(y=1, rh=16777216, cb=100)),  # lint: ok
    ('rt-big-x3', _s(x=-1, cl=16777217, cr=0x7FFFFFFF, cb=0x7FFFFFFF,  # lint: ok
                     rw=0x7FFFFFFF)),
    ('rt-big-x4', _s(x=1, rw=16777216, cr=100)),  # lint: ok
)

SETS = dict(SET_LIST)
