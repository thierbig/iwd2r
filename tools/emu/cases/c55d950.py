"""0x55D950 CGameAnimationType84EEB8::Render(pInfinity, pVidMode,
nSurface, rectFX, ptNewPos, ptReference, dwRenderFlags, rgbTintColor,
rGCBounds, bDithered, bFadeOut, posZ, transparency) -- the effect
animation renderer (evidence docs/evidence/55D950.md).

Exe 0x55D950 (thiscall, ret 0x34): assert pInfinity != NULL &&
pVidMode != NULL (UtilAssert 0x780C00 falls through), assert
m_currentVidCell != NULL; m_bRender (exe +0x5E0) false -> return. ptPos =
(ptNewPos.x, ptNewPos.y + posZ), rFXRect = rectFX. If
m_currentVidCellShadow (+0x402) == NULL and the three visualEffect flags
(+0x5ED/+0x5EC/+0x5EB) are clear, flags |= [0x851938] (CLEARFILL) else |=
[0x851934] (COPYFROMBACK). FXPrep(&rFXRect, flags, nSurface, &ptPos,
&ptReference); if FXLock(&rFXRect, flags) succeeds: visualEffect.field_0
(+0x5EA) == 1 -> m_currentVidCell->SetTintColor(rgbTintColor) (exe
0x7ACD60); if shadow != NULL -> FXRender(shadow, ref.x, ref.y - posZ,
flags|4, 0); FXRender(m_currentVidCell, ref.x, ref.y,
visualEffect.m_dwFlags, field_3 ? m_nTransValue : 0);
FXRenderClippingPolys(ptPos.x, ptPos.y, 0, &ptReference, &rGCBounds,
bDithered, m_dwFlags); bFadeOut ? FXUnlock(flags, &rFXRect,
ptPos+ptReference) : FXUnlock(flags, NULL, CPoint(0,0));
FXBltFrom(nSurface, &rFXRect, ptPos.x, ptPos.y, ref.x, ref.y,
m_dwFlags | 1).

Ours (src/CGameAnimationType84EEB8.cpp:233) is the same body. The layout
comments are the exe offsets; ours' live layout is shifted (m_currentVidCell
+0x3F8, m_bRender +0x5DA, m_visualEffect +0x5E4 vs exe +0x3FE/+0x5E0/
+0x5EA) so members are seeded through ctx['off']. Every render callee is
stubbed on both sides under one name: FXPrep/FXLock/FXRender/
FXRenderClippingPolys/FXUnlock/FXBltFrom (this = pInfinity masked, fixture
value args compared; stack-local rect/point pointers normalize STACK*) and
SetTintColor (member-subobject this masked; color compared). The
globals [0x851934]/[0x851938] are read from the exe image for real (ours
uses the same named constants inlined: 0x80020200 / 0x20101).
Assert arms are not driven (the exe falls through after the aborting
call; ours terminates -- project-wide assert policy).
"""

import struct

CASE = {
    'name': 'CGameAnimationType84EEB8::Render',
    'short': 'AnimType84EEB8::Render',
    'exe': 0x55D950,
    'ours': '?Render@CGameAnimationType84EEB8@@UAEXPAVCInfinity@@PAVCVidMode@@HABVCRect@@ABVCPoint@@3II2HHHE@Z',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x640,
    'members': ('m_currentVidCell', 'm_currentVidCellShadow', 'm_bRender',
                'm_visualEffect'),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map', '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrend_orig': 0x5CE280,
        'fxrend_ours': ('map', '?FXRender@CInfinity@@QAEHPAVCVidCell@@HHIH@Z'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunl_orig': 0x5CE930,
        'fxunl_ours': ('map', '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxbft_orig': 0x5CE0A0,
        'fxbft_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'tint_orig': 0x7ACD60,
        'tint_ours': ('map', '?SetTintColor@CVidImage@@QAEXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    inf = blk_alloc(0x10)
    vidmode = blk_alloc(0x40)
    vcell = blk_alloc(0x40)
    shadow = blk_alloc(0x40)
    rectfx = blk_alloc(16)
    ptnew = blk_alloc(8)
    ptref = blk_alloc(8)
    rectgc = blk_alloc(16)
    asurf = blk_alloc(4)
    aflags = blk_alloc(4)
    argb = blk_alloc(4)
    adith = blk_alloc(4)
    afade = blk_alloc(4)
    aposz = blk_alloc(4)
    atrans = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pInfinity', inf, 0x10, 'ref'),
                 ('pVidMode', vidmode, 0x40, 'ref'),
                 ('nSurface', asurf, 4, 'val'),
                 ('rectFX', rectfx, 16, 'ref'),
                 ('ptNewPos', ptnew, 8, 'ref'),
                 ('ptReference', ptref, 8, 'ref'),
                 ('dwRenderFlags', aflags, 4, 'val'),
                 ('rgbTintColor', argb, 4, 'val'),
                 ('rGCBounds', rectgc, 16, 'ref'),
                 ('bDithered', adith, 4, 'val'),
                 ('bFadeOut', afade, 4, 'val'),
                 ('posZ', aposz, 4, 'val'),
                 ('transparency', atrans, 4, 'val')])
    m.set_arg('nSurface', 0, p('<I', inp['surface']))
    m.set_arg('dwRenderFlags', 0, p('<I', inp['flags']))
    m.set_arg('rgbTintColor', 0, p('<I', inp['tint']))
    m.set_arg('bDithered', 0, p('<I', inp['dith']))
    m.set_arg('bFadeOut', 0, p('<I', inp['fade']))
    m.set_arg('posZ', 0, p('<i', inp['posz']))
    m.set_arg('transparency', 0, p('<I', inp['trans']))
    m.uc.mem_write(rectfx, p('<iiii', inp['rp'][0], inp['rp'][1], inp['rp'][2], inp['rp'][3]))
    m.uc.mem_write(ptnew, p('<ii', inp['nx'], inp['ny']))
    m.uc.mem_write(ptref, p('<ii', inp['rx'], inp['ry']))
    m.uc.mem_write(rectgc, p('<iiii', inp['gc'][0], inp['gc'][1], inp['gc'][2], inp['gc'][3]))

    off = ctx['off'][side]
    def O(name):
        return off[name]
    m.set_this(O('m_currentVidCell'), p('<I', vcell))
    m.set_this(O('m_currentVidCellShadow'), p('<I', shadow if inp['shadow'] else 0))
    m.set_this(O('m_bRender'), p('<B', inp['render']))
    ve = O('m_visualEffect')
    m.set_this(ve + 0, p('<BBBB', inp['f0'], inp['f1'], inp['f2'], inp['f3']))
    m.set_this(ve + 4, p('<i', inp['transval']))
    m.set_this(ve + 8, p('<I', inp['veflags']))

    m.add_stub({'name': 'CInfinity::FXPrep', 'kind': 'code',
                'addr': addrs['fxprep_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [0, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXLock', 'kind': 'code',
                'addr': addrs['fxlock_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': inp['fxlock']}})
    m.add_stub({'name': 'CInfinity::FXRender', 'kind': 'code',
                'addr': addrs['fxrend_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14,
                'arg_masks': [0, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXRenderClippingPolys', 'kind': 'code',
                'addr': addrs['fxrcp_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXUnlock', 'kind': 'code',
                'addr': addrs['fxunl_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 0xc,
                'arg_masks': [0] + [None] * 3,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::FXBltFrom', 'kind': 'code',
                'addr': addrs['fxbft_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 0x1c,
                'arg_masks': [0] + [None] * 7,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidImage::SetTintColor', 'kind': 'code',
                'addr': addrs['tint_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(surface=2, flags=0x20000, tint=0x123456, dith=1, fade=1,
                posz=10, trans=3, rp=(1, 2, 300, 200), nx=100, ny=50,
                rx=20, ry=30, gc=(0, 0, 640, 480), shadow=0, render=1,
                f0=0, f1=0, f2=0, f3=0, transval=7, veflags=0x100,
                fxlock=1)
    base.update(kw)
    return base


SETS = {
    'A-no-render': _s(render=0),
    'B-clearfill': _s(),
    'C-copyfromback-shadow': _s(shadow=1, f0=1, tint=0xAABBCC),
    'D-mirror-flags': _s(f1=1),
    'E-translucent': _s(f3=1, transval=77, tint=0x010203),
    'F-fxlock-fail': _s(fxlock=0),
    'G-fade-zero': _s(fade=0),
    'H-shadow-copy': _s(shadow=1, f2=1, f3=1, fade=0, tint=0),
    'I-edges': _s(surface=0xFFFFFFFF, flags=0xFFFFFFFF, tint=0xFFFFFFFF, dith=0,
                  fade=1, posz=-32768, trans=255, nx=-32768, ny=32767,
                  rx=-32768, ry=32767),
}
