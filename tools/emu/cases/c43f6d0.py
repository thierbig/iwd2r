"""0x43F6D0 CProjectorSubtitles::CProjectorSubtitles -- differential case.

exe body (docs/evidence/43F6D0.md, 0x43F6D0..0x43F8F0; thiscall ret 8,
args (CProjectorSubtitlesLine* pLines, int nWidth)):
  m_sText = "" (empty-string singleton, op= 0x7FCD57); field_4/m_pLines/
  field_C = 0/arg0/0; m_rgbColor = 0xFFFFFF
  desc: rep stosd zero (inlined, 0x43F738), dwSize 0x6C, dwFlags 7,
  dwWidth = nWidth, dwHeight = GetFontHeight(1)*4 (0x793050), ddpf.dwSize
  0x20, GetPixelFormat from pSurfaces[0] (COM slot +0x54, stdcall)
  rcRect (this+0x14): 0/0/nWidth/dwHeight
  caps: 0x840 iff m_nBpp == 0x10 AND any soft-blit flag set, ELSE 0x4040
  -- byte-verified 0x43F7BE "75 28" jumps to the 0x4040 store at
  0x43F7E8 when m_nBpp != 0x10, so the soft flags only matter in 16-bit
  modes (0x43F7DE is the 0x840 store).  Our port had the polarity inverted
  (0x840 for every non-16-bit bpp); fixed in src/CBaldurProjector.cpp to
  match, this case pins the fix.
  CreateSurface (ddraw2 COM slot +0x18, stdcall) into pSurfaces[8]; any
  failure rewrites dwCaps = 0x840 and retries once; second failure slots
  NULL.  The erase colorfill runs regardless: DDBLTFX.dwSize 0x64,
  dwFillColor = ConvertToSurfaceRGB(0) at fx+0x50, Blt (0x7B6840) with the
  same rect as dest and src, CheckResults (0x799F40), retrying the Blt on
  0x887601C2 / 0x8876021C only.

ours' compiled ctor (post-fix build) reads the same offsets live-resolved
below: cVideo.m_nBpp 0x7EA, cVidBlitter flags 0x7F4/0x7F2/0x7F6,
m_pDirectDraw2 0x930, m_pEngineProjector 0x1C5C, pSurfaces 0xA0,
pVidMode 4, font 0x14A (static_assert'd in src/CBaldurProjector.h).
Per-side divergences (fixture shape, not semantics): the exe inlines the
desc zero (rep stosd) while ours calls _memset (single-side inline_ok);
ours runs an extra CString default ctor before op= (single-side
inline_ok); the COM calls differ in ABI -- exe pushes the receiver
(GetPixelFormat slot +0x54 stdcall pop 8, CreateSurface slot +0x18
stdcall pop 16) while ours' compat layer keeps it in ECX (slots +0x28,
thiscall, pop 0/12), so one NAME carries per-side conv/nargs/slot, and
CreateSurface's out-slot lands at stack arg 2 (exe) vs 1 (ours).
"""
from pathlib import Path
from struct import pack

CASE = {
    'name': 'CProjectorSubtitles::ctor surface bootstrap',
    'short': 'CProjectorSubtitles::ctor 0x43F6D0',
    'exe': 0x43F6D0,
    'ours': ('map', '??0CProjectorSubtitles@@QAE@PAUCProjectorSubtitlesLine@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectorSubtitles',
    'this_size': 0x24,   # exe: operator new(0x24) at 0x43ED4B (EngineActivated)
    'members': (),
    'field_mapped': False,
    'returns': 'void',   # ctors hand back this in EAX on both sides; not compared
    'vptr_norm': True,   # exe ctor stores its own vtable at this+0 (0x8C179C); ours' port has no virtuals, so no vptr - normalize
    'vptr_keep_members': ('m_rgbColor',),  # plain 0xFFFFFF data, not a pointer (ours' image span covers 0xFFFFFF)
    'image': [],
    'extra': {
        'gfh': 0x793050,
        'gfh_ours': ('map', '?GetFontHeight@CVidFont@@QAEFE@Z'),
        'opas': 0x7FCD57,
        'opas_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'csct_ours': ('map', '??0CString@@QAE@XZ'),
        'mst_ours': ('map', '_memset'),
        'gpf': 0x43EECB,   # dead nop-pad before 0x43EED0 EngineDeactivated
        'gpf_ours': ('map', '?EraseScreen@CVidMode@@UAEHII@Z'),
        'cs': 0x43EC1C,    # dead nop-pad before 0x43EC20 EngineActivated
        'cs_ours': ('map', '?DxBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'c2s': 0x795D50,
        'c2s_ours': ('map', '?ConvertToSurfaceRGB@CVidMode@@QAEII@Z'),
        'ckr': 0x799F40,
        'ckr_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'blt': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'gch': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gchb': 0x8CF6DC,
        'gchb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# exe facts (decompile + disasm of 0x43F6D0)
G_PAE, PVM, SURF, SLOT8 = 0x3C4, 4, 0xA0, 0x20
PROJ, FONT = 0x1C5C, 0x14A     # gchB -> projector; embedded CVidFont
DESC_SIZE, DDPF_SIZE, FX_SIZE = 0x6C, 0x20, 0x64
CS_FAIL = 0x80070057           # any != DD_OK triggers the caps retry
BLT_WASSTILL = 0x8876021C      # DDERR_WASSTILLDRAWING


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    g = blk_alloc(0x1000)      # CChitin: pActiveEngine +0x3C4, cVideo +0x7EA
    eng = blk_alloc(0x10)      # pActiveEngine target
    vm2 = blk_alloc(0x100)     # pVidMode
    surf = blk_alloc(0x24)     # pSurfaces: slot 0 at +0, slot 8 at +0x20
    proj = blk_alloc(0x200)    # CBaldurProjector: font embedded at +0x14A
    dd2 = blk_alloc(0x10)      # IDirectDraw2 object
    dvt = blk_alloc(0x10)      # its vtable
    bsurf = blk_alloc(0x10)    # back surface object
    bvt = blk_alloc(0x10)      # its vtable
    sobj = blk_alloc(0x10)     # subtitle surface CreateSurface hands back
    plines = blk_alloc(4)      # pLines arg pointee (never derefed by the ctor)
    nwidth = blk_alloc(4)
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pLines', plines, 4, 'ref'), ('nWidth', nwidth, 4, 'val')])
    m.set_arg('nWidth', 0, pack('<I', inp['width']))

    # exe CChitin/CVideo/CVidBlitter offsets (exe facts; ours side re-resolves live)
    nbpp, fkey, ffast, fmirr, ddoff = 0x7EA, 0x7F4, 0x7F2, 0x7F6, 0x930
    epvm, psurf, eproj = PVM, SURF, PROJ
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        epvm = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        psurf = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
        eproj = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineProjector'][0]
        nbpp = layout.nested_offset(pdb, 'CChitin', ['cVideo', 'm_nBpp'])
        fkey = layout.nested_offset(pdb, 'CChitin', ['cVideo', 'cVidBlitter', 'm_bSoftSrcKeyBlt'])
        ffast = layout.nested_offset(pdb, 'CChitin', ['cVideo', 'cVidBlitter', 'm_bSoftSrcKeyBltFast'])
        fmirr = layout.nested_offset(pdb, 'CChitin', ['cVideo', 'cVidBlitter', 'm_bSoftMirrorBlt'])
        ddoff = layout.nested_offset(pdb, 'CChitin', ['cVideo', 'm_pDirectDraw2'])

    m.uc.mem_write(a('gch'), pack('<I', g))
    m.uc.mem_write(a('gchb'), pack('<I', proj))
    m.uc.mem_write(g + G_PAE, pack('<I', eng))
    m.uc.mem_write(eng + epvm, pack('<I', vm2))
    m.uc.mem_write(vm2 + psurf, pack('<I', surf))
    m.uc.mem_write(g + nbpp, pack('<H', inp['bpp']))
    m.uc.mem_write(g + fkey, pack('<B', inp['soft']))   # m_bSoftSrcKeyBlt
    m.uc.mem_write(g + ffast, pack('<B', 0))
    m.uc.mem_write(g + fmirr, pack('<B', 0))
    m.uc.mem_write(g + ddoff, pack('<I', dd2))
    m.uc.mem_write(dd2 + 0, pack('<I', dvt))
    # CreateSurface slot: exe COM vtable +0x18, ours' compat vtable +0x28
    m.uc.mem_write(dvt + (0x18 if side == 'orig' else 0x28), pack('<I', a('cs')))
    m.uc.mem_write(surf + 0, pack('<I', bsurf))
    m.uc.mem_write(bsurf + 0, pack('<I', bvt))
    # GetPixelFormat slot: exe COM +0x54, ours' compat +0x28
    m.uc.mem_write(bvt + (0x54 if side == 'orig' else 0x28), pack('<I', a('gpf')))
    m.uc.mem_write(surf + SLOT8, pack('<I', 0))

    # -- stubs -------------------------------------------------------------
    # font metrics drive dwHeight -> rcRect.bottom (final state); the
    # 'smallfont' set flips this ret to prove it drives the body
    m.add_stub({'name': 'CVidFont::GetFontHeight', 'kind': 'code',
                'addr': a('gfh'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'default': {'ret': inp['fh']}})
    # m_sText = "": both sides run op= (exe from the empty-string
    # singleton, ours after its own default ctor); per-side compiler
    # emission, records suppressed
    m.add_stub({'name': 'CString::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('opas'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        # ours only: MSVC default-constructs m_sText before assigning;
        # the exe's VC6 build assigns straight from the singleton
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('csct'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
        # ours only: the exe zeroes the desc with inlined rep stosd
        # (0x43F738); ours calls memset (0x492962 -> _memset)
        m.add_stub({'name': 'memset', 'kind': 'code', 'addr': a('mst'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [None] * 3, 'inline_ok': True,
                    'default': {'ret': 0}})
    # GetPixelFormat dispatches for real on both sides but the ABI
    # differs: exe COM stdcall pushes the receiver (pop 8), ours'
    # compat call keeps it in ECX (pop 0).  One NAME, per-side spec.
    if side == 'orig':
        m.add_stub({'name': 'IDirectDrawSurface::GetPixelFormat', 'kind': 'code',
                    'addr': a('gpf'), 'conv': 'stdcall', 'nargs': 2,
                    'pop': 8, 'arg_masks': [None] * 2,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'IDirectDrawSurface::GetPixelFormat', 'kind': 'code',
                    'addr': a('gpf'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}})
    # CreateSurface: same per-side ABI split; the out-slot (pSurfaces[8])
    # sits at stack arg 2 on the exe (receiver pushed) and arg 1 on ours.
    # It must write the new surface object on its successful call.
    csslot = 2 if side == 'orig' else 1
    if inp['cs'] == 0:
        cs_rets, cs_writes = None, [[(csslot, [sobj])]]
    elif inp['cs'] == 1:   # fail once, retry with 0x840 succeeds
        cs_rets, cs_writes = [CS_FAIL, 0], [[], [(csslot, [sobj])]]
    else:                  # both attempts fail -> slot NULL
        cs_rets, cs_writes = [CS_FAIL, CS_FAIL], [[], []]
    cs = {'name': 'IDirectDraw2::CreateSurface', 'kind': 'code',
          'addr': a('cs'), 'rets_writes': cs_writes,
          'arg_masks': [None] * (4 if side == 'orig' else 3),
          'default': {'ret': 0}}
    if cs_rets is not None:
        cs['rets'] = cs_rets
    if side == 'orig':
        m.add_stub(dict(cs, conv='stdcall', nargs=4, pop=16))
    else:
        m.add_stub(dict(cs, conv='thiscall', nargs=3, pop=12))
    # erase colorfill machinery
    m.add_stub({'name': 'CVidMode::ConvertToSurfaceRGB', 'kind': 'code',
                'addr': a('c2s'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None],
                'default': {'ret': 0x31718C}})
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': a('ckr'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'default': {'ret': 0}})
    blt = {'name': 'CVidBlitter::Blt', 'kind': 'code', 'addr': a('blt'),
           'conv': 'thiscall', 'nargs': 6, 'pop': 24,
           'arg_masks': [None] * 6, 'default': {'ret': 0}}
    if inp['blt']:         # WASSTILLDRAWING once -> CheckResults x2, one retry
        blt['rets'] = [BLT_WASSTILL, 0]
    m.add_stub(blt)
    return m


W = {'width': 0x140, 'bpp': 0x10, 'soft': 0, 'fh': 16, 'cs': 0, 'blt': 0}
SETS = {
    'hw':        dict(W),                        # 16bpp clean -> 0x4040 caps
    'soft':      dict(W, soft=1),                # 16bpp + soft key blit -> 0x840
    'bpp32soft': dict(W, bpp=0x20, soft=1),      # FIX ARM: exe still 0x4040 (jne 0x43F7E8); the old port said 0x840
    'smallfont': dict(W, fh=8),                  # dwHeight 32 -> rcRect.bottom in final state
    'failretry': dict(W, cs=1),                  # caps rewritten 0x840, slot written on call 2
    'failfail':  dict(W, cs=2),                  # both attempts fail -> slot NULL, Blt still runs
    'bltretry':  dict(W, blt=1),                 # WASSTILLDRAWING -> one Blt retry
}
