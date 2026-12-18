"""0x5CEDE0 CInfinity::PostRender(CVidMode*, int, CSearchBitmap*) --
the per-frame weather/lightning/fade tail Render() defers to.

exe listing /tmp/t110/5cede0.asm; ours src/CInfinity.cpp `// 0x5CEDE0`.
Shape, from the exe listing: stores arg1 to [this+0x1c] (pVidMode)
UNCONDITIONALLY, then `test ebx,ebx; jne` -> `xor eax,eax; ret 0xc`
early return 0 when NULL (ours assigns before the NULL test too).
World from [[0x8cf6dc]+0x1c88]; storms are INLINE CWeather members:
snow at world+0xf68, rain at world+0xf9e (listing 0x5cedf6/0x5cedfc),
gate = [this+0x128] nCurrentRainLevel != 0 AND rain dword0 != 0
(IsInitialized), symmetric snow at +0x130 / +0xf68.
Rain block: CVidMode::ApplyFadeAmount 0x795fb0 (this = [[g_pChitin
0x8cf6d8]+0x3c4]+4, the warp engine's pVidMode) then ApplyBrightness
Contrast 0x795e00, rect (nCurrentX, nCurrentY, +Width, +Height) built
on the stack, CRainStorm::Render 0x557d90 (rect by pointer).
Snow block: ApplyBrightnessContrast(m_rgbGlobalLighting) only, then
CSnowStorm::Render 0x558310.
Lightning (gate [this+0x148]): INLINE screen coords
(x = [0x48]-[0x40]+[0x150], y = [0x4c]-[0x44]+[0x154]) with bounds
cmp left jL / cmp right jG / cmp top jL / cmp bottom jG -- RIGHT and
BOTTOM are INCLUSIVE (jg skips only past), unlike ours' PtInRect
(user32 semantics, exclusive) -- sets s7/s8 pin that seam.  Then
RenderLightning 0x5cfb40(&rViewPort, x, top, x, y, ffffff, ffc800,
c83200).
Fade tail: al = [[g_pChitin]+0x3c4]+4 then byte +0x49 (m_nFade) vs
static NUM_FADE byte [0x8ba322] (read = 0x14, ours' 20); jne ->
RenderBlackFade3d 0x7bd9d0 (static, no this).  NULL warp faults on
both sides (exe 0x5cefb3 reads [eax+0x49] with eax=0) -- always
planted.  Returns 1.

Stubs: the two colour-apply calls are COMPARED (not inline_ok) so the
stub-chain order and the VM `this` are checked; their default rets are
the sentinel colours that flow into Render's colour arg (identical on
both sides).  Render/RenderLightning/RenderBlackFade3d are COMPARED
with arg_cstr on every pointer-shaped slot (storm this, pVidMode,
&rect, &rViewPort, INF this) -- raw addresses differ per side, the
deref'd bytes match because the fixtures plant identical content.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::PostRender',
    'short': 'post-render weather/lightning/fade gates',
    'exe': 0x5CEDE0,
    'ours': 'CInfinity::PostRender',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('nNewX', 'nNewY', 'rViewPort', 'nCurrentX', 'nCurrentY',
                'nCurrentRainLevel', 'nCurrentSnowLevel',
                'bRenderCallLightning', 'cLightningPoint', 'm_rgbRainColor',
                'm_rgbGlobalLighting', 'pVidMode'),
    'field_mapped': True,
    'extra': {
        'fade_orig': 0x795FB0,      # CVidMode::ApplyFadeAmount(COLORREF)
        'bri_orig': 0x795E00,       # CVidMode::ApplyBrightnessContrast
        'rain_orig': 0x557D90,      # CRainStorm::Render
        'snow_orig': 0x558310,      # CSnowStorm::Render
        'bolt_orig': 0x5CFB40,      # CInfinity::RenderLightning
        'blackfade_orig': 0x7BD9D0, # static CVidMode::RenderBlackFade3d
        'gchitin_orig': 0x8CF6D8,   # g_pChitin (warp chain)
        'gbaldur_orig': 0x8CF6DC,   # g_pBaldurChitin (world chain)
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'bri_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'rain_ours': ('map', '?Render@CRainStorm@@QAEXPAVCVidMode@@HABVCRect@@I@Z'),
        'snow_ours': ('map', '?Render@CSnowStorm@@QAEXPAVCVidMode@@HABVCRect@@I@Z'),
        'bolt_ours': ('map', '?RenderLightning@CInfinity@@QAEHHAAVCRect@@HHHHIII@Z'),
        'blackfade_ours': ('map', '?RenderBlackFade3d@CVidMode@@SAXXZ'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # ours reaches the bounds check through user32!PtInRect; patch
        # the IAT slot with user32-exact machine code (c4e5000
        # precedent) so the boundary semantics come along verbatim.
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
    },
    'returns': 'u32',
}

SETS = {
    # everything on, fade active (5 != 20)
    's1-all-on': {
        'rain': 40, 'snow': 30, 'bolt': 1, 'cLP': (1050, 2090),
        'fade': 5, 'rainInit': 1,
    },
    # NULL pVidMode arg -> early ret 0, zero calls (gates still armed)
    's2-null-vm': {
        'rain': 40, 'snow': 30, 'bolt': 1, 'cLP': (1050, 2090),
        'fade': 5, 'rainInit': 1, 'pvidNull': 1,
    },
    # rain level 0 -> snow-only; fade == NUM_FADE (20) -> no BlackFade
    's3-rain-off-fade-eq': {
        'rain': 0, 'snow': 30, 'bolt': 0, 'cLP': (1050, 2090),
        'fade': 20, 'rainInit': 1,
    },
    # rain armed but storm dword0 == 0 (IsInitialized false)
    's4-rain-not-init': {
        'rain': 40, 'snow': 30, 'bolt': 0, 'cLP': (1050, 2090),
        'fade': 20, 'rainInit': 0,
    },
    # snow level 0 -> rain-only
    's5-snow-off': {
        'rain': 40, 'snow': 0, 'bolt': 0, 'cLP': (1050, 2090),
        'fade': 20, 'rainInit': 1,
    },
    # lightning point left of the rect (x < left)
    's6-bolt-out-left': {
        'rain': 0, 'snow': 0, 'bolt': 1, 'cLP': (899, 2090),
        'fade': 20, 'rainInit': 1,
    },
    # pt.x == rViewPort.right: exe `jg` is inclusive -> lightning fires;
    # ours' PtInRect excludes right -> expected DIFF seam
    's7-bolt-x-right-boundary': {
        'rain': 0, 'snow': 0, 'bolt': 1, 'cLP': (1100, 2090),
        'fade': 20, 'rainInit': 1,
    },
    # pt.y == rViewPort.bottom: same seam on y
    's8-bolt-y-bottom-boundary': {
        'rain': 0, 'snow': 0, 'bolt': 1, 'cLP': (1050, 2100),
        'fade': 20, 'rainInit': 1,
    },
    # all gates off, fade active -> only RenderBlackFade3d
    's9-fade-only': {
        'rain': 0, 'snow': 0, 'bolt': 0, 'cLP': (1050, 2090),
        'fade': 5, 'rainInit': 1,
    },
    # lightning far out on both axes -> no bolt call
    's10-bolt-out-both': {
        'rain': 0, 'snow': 0, 'bolt': 1, 'cLP': (0, 0),
        'fade': 20, 'rainInit': 1,
    },
}

# fixture geometry shared by every set: rViewPort (10,20,110,120),
# nNewX/nNewY (1000,2000), nCurrentX/nCurrentY (7,9).
RVIEWPORT = (10, 20, 110, 120)
NNEW = (1000, 2000)
NCURR = (7, 9)
FADE_RET = 0x13579BDF   # ApplyFadeAmount stub ret -> Brightness arg
BRI_RET = 0x7E571D0A    # Brightness stub ret -> Render colour arg

# user32-exact PtInRect: eax=&rect, ecx=x, edx=y (stdcall ret 12);
# left/top inclusive, right/bottom exclusive -- verbatim c4e5000
_PTINRECT = bytes((
    0x8B, 0x44, 0x24, 0x04,          # 00 mov eax,[esp+4]   ; &rect
    0x8B, 0x4C, 0x24, 0x08,          # 04 mov ecx,[esp+8]   ; pt.x
    0x8B, 0x54, 0x24, 0x0C,          # 08 mov edx,[esp+0xC] ; pt.y
    0x3B, 0x08,                      # 0C cmp ecx,[eax]     ; x - left
    0x7C, 0x17,                      # 0E jl  0x27 (miss)
    0x3B, 0x48, 0x08,                # 10 cmp ecx,[eax+8]   ; x - right
    0x7D, 0x12,                      # 12 jge 0x27 (miss)
    0x3B, 0x50, 0x04,                # 14 cmp edx,[eax+4]   ; y - top
    0x7C, 0x0D,                      # 16 jl  0x27 (miss)
    0x3B, 0x50, 0x0C,                # 18 cmp edx,[eax+0xC] ; y - bottom
    0x7D, 0x08,                      # 1A jge 0x27 (miss)
    0xB8, 0x01, 0x00, 0x00, 0x00,    # 1C mov eax,1
    0xC2, 0x0C, 0x00,                # 21 ret 12
    0x33, 0xC0,                      # 24 xor eax,eax
    0xC2, 0x0C, 0x00,                # 27 ret 12
))


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pvblk = blk_alloc(8)        # non-NULL pVidMode arg value target
    PV = pvblk
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    chit1 = blk_alloc(0x2000)   # g_pBaldurChitin target (world chain)
    world = blk_alloc(0x1000)   # CScreenWorld: storms inline
    chit2 = blk_alloc(0x2000)   # g_pChitin target (warp chain)
    warp = blk_alloc(0x40)      # CWarp: pVidMode at +4
    vm = blk_alloc(0xA0)        # CVidMode: m_nFade at +0x49

    # user32-exact PtInRect IAT patch (both sides; the exe slot is
    # inert -- PostRender inlines the bounds)
    code = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('pvid', blk_alloc(4), 4, 'val'),
                 ('a2', blk_alloc(4), 4, 'val'),
                 ('pvis', blk_alloc(4), 4, 'val')])
    m.set_arg('pvid', 0, pack('<I', 0 if inp.get('pvidNull') else PV))
    m.set_arg('a2', 0, pack('<i', inp.get('a2', 77)))
    m.set_arg('pvis', 0, pack('<I', PV))
    m.uc.mem_write(code, _PTINRECT)
    m.uc.mem_write(addrs['ptinrect_' + side], pack('<I', code))

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        world_off = (layout.our_offsets(pdb, 'CBaldurChitin')
                     ['m_pEngineWorld'][0])
        warp_off = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        pvid_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        nfade_off = layout.our_offsets(pdb, 'CVidMode')['m_nFade'][0]
        rain_off = (layout.nested_offset(pdb, 'CScreenWorld',
                                         ['m_weather', 'm_rainStorm']))
        snow_off = (layout.nested_offset(pdb, 'CScreenWorld',
                                         ['m_weather', 'm_snowStorm']))
    else:
        world_off, warp_off, pvid_off, nfade_off = 0x1C88, 0x3C4, 4, 0x49
        rain_off, snow_off = 0xF9E, 0xF68

    # INF members, per side's own offsets (CInfinity layout is pinned
    # equal; ours resolved live through ctx['off'])
    l, t, r, b = RVIEWPORT
    m.uc.mem_write(inf + off['nNewX'], pack('<2i', *NNEW))
    m.uc.mem_write(inf + off['rViewPort'], pack('<4i', l, t, r, b))
    m.uc.mem_write(inf + off['nCurrentX'], pack('<2i', *NCURR))
    m.uc.mem_write(inf + off['nCurrentRainLevel'], pack('<i', inp['rain']))
    m.uc.mem_write(inf + off['nCurrentSnowLevel'], pack('<i', inp['snow']))
    m.uc.mem_write(inf + off['bRenderCallLightning'],
                   pack('<i', inp['bolt']))
    m.uc.mem_write(inf + off['cLightningPoint'], pack('<2i', *inp['cLP']))
    m.uc.mem_write(inf + off['m_rgbRainColor'], pack('<I', 0x1234BEEF))
    m.uc.mem_write(inf + off['m_rgbGlobalLighting'],
                   pack('<I', 0x0BADF00D))
    m.uc.mem_write(inf + off['pVidMode'], pack('<I', PV))

    # chains: baldur -> world -> storms; chitin -> warp -> vm
    m.uc.mem_write(chit1 + world_off, pack('<I', world))
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', chit1))
    m.uc.mem_write(chit2 + warp_off, pack('<I', warp))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chit2))
    m.uc.mem_write(warp + pvid_off, pack('<I', vm))
    m.uc.mem_write(vm + nfade_off, bytes([inp['fade'] & 0xFF]))

    # storm fixtures: CWeather/CStorm objects are INLINE members of
    # CScreenWorld -- the exe computes the Render call's this with
    # lea ecx,[world+rain_off] (probe6: ECX == world+0xF9E exactly), so
    # the field IS the object: plant the IsInitialized sentinel (dword0)
    # straight into it.  arg_cstr derefs slot0 so both sides compare the
    # sentinel bytes, not the (per-side differing) object addresses.
    m.uc.mem_write(world + rain_off,
                   pack('<I', 0x11111111 if inp['rainInit'] else 0))
    m.uc.mem_write(world + snow_off, pack('<I', 0x11111111))

    # CVidMode::ApplyFadeAmount(COLORREF) / ApplyBrightnessContrast --
    # COMPARED: this (arg_cstr slot0 deref) and the call order pin the
    # GetCurrentVideoMode chain; default rets are the sentinel colours.
    # arg_cstr entries are PER-SLOT TRUTHY FLAGS aligned to raw args
    # (raw[0] = this), matching the c40a790/c410b40 idiom.
    m.add_stub({'name': 'fade', 'kind': 'code',
                'addr': addrs['fade_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': FADE_RET},
                'arg_cstr': [True]})
    m.add_stub({'name': 'bri', 'kind': 'code',
                'addr': addrs['bri_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': BRI_RET},
                'arg_cstr': [True]})

    # storm Render(CVidMode*, int, const CRect&, COLORREF): pointers
    # (storm this, pVidMode, &rect) compared by deref'd bytes; slot2 is
    # the int a2, slot3 the &rect
    m.add_stub({'name': 'rain', 'kind': 'code',
                'addr': addrs['rain_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_cstr': [True, True, None, True]})
    m.add_stub({'name': 'snow', 'kind': 'code',
                'addr': addrs['snow_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_cstr': [True, True, None, True]})

    # RenderLightning(nSurface, CRect&, x, top, x, y, c3, c2, c1):
    # 9 stack slots incl this; deref this (slot0) and the rect-ref
    # (slot2); slot1 is the int nSurface
    m.add_stub({'name': 'bolt', 'kind': 'code',
                'addr': addrs['bolt_' + side], 'conv': 'thiscall',
                'nargs': 9, 'pop': 36, 'default': {'ret': 0},
                'arg_cstr': [True, None, True]})

    # static RenderBlackFade3d(): no this, no args
    m.add_stub({'name': 'blackfade', 'kind': 'code',
                'addr': addrs['blackfade_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    return m
