"""0x5D2530 CInfinity::RenderMessageScreen (evidence docs/evidence/5d2530.md).

exe shape (disasm 0x5D2530..0x5D291F): thiscall ret 8, (CVidMode* pNewVidMode,
INT nSurface).  Builds a UI_PANELHEADER over rViewPort (this+0x48) and a
UI_CONTROL_LABEL (nText = raw strref dword at this+0x280, "REALMS" resref)
on the stack, stack-constructs CUIManager (0x4D39B0, 0 args) whose
m_bDoubleSize comes from [g_pBaldurChitin 0x8CF6DC]+0x4A2C, CUIPanel
(0x4D2750, 2 args) and CUIControlLabel (0x4E4000, 2 args) -- all three
stubbed both sides (heavy ctors; ours' CUIControlLabel owns a real
CVidFont/CString inside).

Then: m_vbMessageScreen.pRes (this+0x26A == vbobj+0xA4, CVidBitmap this
edi+0x1C6) nonzero -> CVidBitmap::RenderDirect(0, left, top, &rViewPort,
0, 0) 0x7B3190 (6 stack args, ret 24).  Else:
  nSurface >= pNewVidMode->GetNumSurfaces() 0x799F80 -> return 0;
  nSurface >= [vm+0x9C] m_nSurfaces or [vm+0xA0] pSurfaces[n]==NULL -> 0;
  ApplyBrightnessContrast(RGB(0,0,0)) 0x795E00 -> token (proven by being
  fed to ConvertToSurfaceRGB 0x795D50 unmasked, whose result lands in
  fx.dwFillColor on the stack -- the &fx arg is masked, so the token
  hand-off is pinned at CTSRGB's arg slot);
  DDBLTFX fill via CVidBlitter::Blt 0x7B6840 (this g_pBaldurChitin+0x7F2,
  6 stack args: pSurface COMPARED, &rViewPort/&fx masked, NULLs and
  DDBLT_WAIT|DDBLT_COLORFILL 0x1000400 compared), CheckResults 0x799F40
  after each Blt; WASSTILLDRAWING 0x887601C2 / SURFACELOST 0x8876021C
  retry at the Blt (re-entering 0x5D27FE, no re-ABC/CTSRGB) then one
  unconditional second Blt;
  CUIControlLabel::Render(TRUE) 0x4E43E0; return 2.

Cleanup differs by shape, disclosed: the exe inlines ~CVidFont (0x792D10),
~CString (0x7FCC1A), and a conditional eh-array cleanup
(arr_destruct 0x7E78DE + operator delete 0x7FC984 gated on the label's
UNINITIALIZED member slot [esp+0x2FE] -- zero under the emulator's
zeroed stack, so the arm is skipped identically on both sides); ours has
no local CVidFont/CString and instead destructs the label object
(~CUIControlLabel, ours-only inline_ok).  Both sides end with the shared
~CUIPanel 0x4D2A60 / ~CUIManager 0x4D3AB0 (stubbed both sides: their
bodies are their own rows).

Sets: pRes path (RenderDirect, no Blt), fill happy path (1 Blt after
ABC/CTSRGB), retry path (Blt rets [WASSTILLDRAWING,0,0] -> 3 Blt +
2 CheckResults -- the control-flow-driving stub ret flip), and both
RENDER_ERROR arms (nSurface past GetNumSurfaces; pSurfaces[n] NULL).
"""

import struct

CASE = {
    'name': 'CInfinity::RenderMessageScreen',
    'short': 'CInfinity::RenderMessageScreen',
    'exe': 0x5D2530,
    'ours': ('map', '?RenderMessageScreen@CInfinity@@QAEIPAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,     # exe sizeof (reads to +0x284); our_end enlarges
    'members': ('rViewPort',),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6DC,                   # frozen exe g_pBaldurChitin
        'gchitin_ours': ('map', 'g_pBaldurChitin'),
        'mgrctor_orig': 0x4D39B0,
        'mgrctor_ours': ('map', 'CUIManager::CUIManager'),
        'pnlctor_orig': 0x4D2750,
        'pnlctor_ours': ('map', 'CUIPanel::CUIPanel'),
        'lblctor_orig': 0x4E4000,
        'lblctor_ours': ('map', 'CUIControlLabel::CUIControlLabel'),
        'lblrender_orig': 0x4E43E0,
        'lblrender_ours': ('map', 'CUIControlLabel::Render'),
        'lbldtor_ours': ('map', 'CUIControlLabel::~CUIControlLabel'),
        'rndirect_orig': 0x7B3190,
        'rndirect_ours': ('map', 'CVidBitmap::RenderDirect'),
        'gns_orig': 0x799F80,
        'gns_ours': ('map', 'CVidMode::GetNumSurfaces'),
        'abc_orig': 0x795E00,
        'abc_ours': ('map', 'CVidMode::ApplyBrightnessContrast'),
        'ctsrgb_orig': 0x795D50,
        'ctsrgb_ours': ('map', 'CVidMode::ConvertToSurfaceRGB'),
        'chkres_orig': 0x799F40,
        'chkres_ours': ('map', 'CVidMode::CheckResults'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map', 'CVidBlitter::Blt'),
        'pnldtor_orig': 0x4D2A60,
        'pnldtor_ours': ('map', 'CUIPanel::~CUIPanel'),
        'mgrdtor_orig': 0x4D3AB0,
        'mgrdtor_ours': ('map', 'CUIManager::~CUIManager'),
        'vfdtor_orig': 0x792D10,                    # exe-only: local CVidFont
        'strdtor_orig': 0x7FCC1A,                   # exe-only: local CString
        'arrdtor_orig': 0x7E78DE,                   # exe-only: eh array dtor
        'delop_orig': 0x7FC984,                     # exe-only: operator delete
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',       # RENDER_ERROR 0 / RENDER_MESSAGESCREEN 2 both sides
}

# exe-frozen offsets (listing); ours side reads the same cells via the
# live nested offsets written alongside (union plant, c793050 pattern).
VM_NSURF_EXE = 0x9C         # CVidMode::m_nSurfaces
VM_PSURF_EXE = 0xA0         # CVidMode::pSurfaces
PRES_EXE = 0x26A            # CInfinity m_vbMessageScreen.pRes gate
STRREF_EXE = 0x280          # CInfinity m_strMessageText (raw strref)
CHITIN_DBL_EXE = 0x4A2C     # CBaldurChitin field_4A2C (m_bDoubleSize source)

WASSTILLDRAWING = 0x887601C2


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    off = ctx['off'][side]

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vm = blk_alloc(0xB0)                   # fake CVidMode (param 1)
    sarr = blk_alloc(8)                    # pSurfaces[2]
    surf = blk_alloc(0x40)                 # fake IDirectDrawSurface (non-NULL)
    chitin = blk_alloc(0x4A40)             # g_pBaldurChitin pointee
    fakeres = blk_alloc(0x20)              # non-NULL m_vbMessageScreen.pRes

    ns = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pNewVidMode', vm, 4, 'ref'), ('nSurface', ns, 4, 'val')])
    m.set_arg('nSurface', 0, struct.pack('<i', inp['nsurface']))

    # g_pBaldurChitin -> chitin block; the +0x4A2C dword is union-planted at
    # the exe's frozen 0x4A2C and ours' live nested offset (same name).
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + CHITIN_DBL_EXE,
                   struct.pack('<i', inp['dblsize']))
    m.uc.mem_write(chitin + layout.nested_offset(ctx['pdb'], 'CBaldurChitin',
                                                 ('field_4A2C',)),
                   struct.pack('<i', inp['dblsize']))

    # rViewPort (compared member) drives the panel/label geometry.
    r = inp
    m.set_this(off['rViewPort'],
               struct.pack('<iiii', r['rleft'], r['rtop'], r['rright'],
                           r['rbottom']))

    # pRes gate + strref, union-planted (exe frozen / ours live offsets).
    m.uc.mem_write(this + PRES_EXE, struct.pack('<I', inp['pres'] and fakeres))
    m.uc.mem_write(this + layout.nested_offset(ctx['pdb'], 'CInfinity',
                                               ('m_vbMessageScreen', 'pRes')),
                   struct.pack('<I', inp['pres'] and fakeres))
    m.uc.mem_write(this + STRREF_EXE, struct.pack('<I', inp['strref']))
    m.uc.mem_write(this + layout.nested_offset(ctx['pdb'], 'CInfinity',
                                               ('m_strMessageText',)),
                   struct.pack('<I', inp['strref']))

    # fake CVidMode: m_nSurfaces / pSurfaces union-planted.
    m.uc.mem_write(vm + VM_NSURF_EXE, struct.pack('<I', inp['nsurf']))
    m.uc.mem_write(vm + layout.our_offsets(ctx['pdb'],
                                           'CVidMode')['m_nSurfaces'][0],
                   struct.pack('<I', inp['nsurf']))
    m.uc.mem_write(vm + VM_PSURF_EXE, struct.pack('<I', sarr))
    m.uc.mem_write(vm + layout.our_offsets(ctx['pdb'],
                                           'CVidMode')['pSurfaces'][0],
                   struct.pack('<I', sarr))
    # body indexes pSurfaces[inp['nsurface']]; plant the pointer at that slot
    # (guard: d-bad-idx nsurface=5 stays out of the 2-slot array — its
    # nSurface >= GetNumSurfaces() gate trips before any deref)
    if inp['nsurface'] < 2:
        m.uc.mem_write(sarr + 4 * inp['nsurface'],
                       struct.pack('<I', inp['surf0'] and surf))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    # stack-object ctors/dtor: per-side stack addrs masked, nothing written.
    stub('CUIManager::CUIManager', addrs['mgrctor_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    stub('CUIPanel::CUIPanel', addrs['pnlctor_' + side], 'thiscall',
         2, 8, masks=[None, 0, 0], default={'ret': 0})
    stub('CUIControlLabel::CUIControlLabel', addrs['lblctor_' + side],
         'thiscall', 2, 8, masks=[None, 0, 0], default={'ret': 0})
    stub('CUIPanel::~CUIPanel', addrs['pnldtor_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    stub('CUIManager::~CUIManager', addrs['mgrdtor_' + side], 'thiscall',
         0, 0, default={'ret': 0})
    stub('CUIControlLabel::Render', addrs['lblrender_' + side], 'thiscall',
         1, 4, masks=[None, None], default={'ret': 1})

    stub('CVidBitmap::RenderDirect', addrs['rndirect_' + side], 'thiscall',
         6, 24, masks=[None, None, None, None, 0, None, None],
         default={'ret': 1})

    stub('CVidMode::GetNumSurfaces', addrs['gns_' + side], 'thiscall',
         0, 0, default={'ret': inp['gns']})
    stub('CVidMode::ApplyBrightnessContrast', addrs['abc_' + side],
         'thiscall', 1, 4, masks=[None, None],
         default={'ret': inp['abc']})
    # arg0 COMPARED: the ABC ret token must arrive here (color chain pin).
    stub('CVidMode::ConvertToSurfaceRGB', addrs['ctsrgb_' + side],
         'thiscall', 1, 4, masks=[None, None],
         default={'ret': inp['rgb']})
    stub('CVidMode::CheckResults', addrs['chkres_' + side], 'thiscall',
         1, 4, masks=[None, None], default={'ret': 1})

    # Blt: pSurface + NULLs + DDBLT_WAIT|DDBLT_COLORFILL compared; this,
    # &rViewPort and &fx are per-side computed/masked.  rets scripted per
    # set (retry arm).
    stub('CVidBlitter::Blt', addrs['blt_' + side], 'thiscall',
         6, 24, masks=[None, None, 0, None, None, None, 0],
         default={'ret': 0}, rets=inp['bltrets'])

    if side == 'ours':
        stub('CUIControlLabel::~CUIControlLabel', addrs['lbldtor_ours'],
             'thiscall', 0, 0, default={'ret': 0}, inline_ok=True)
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, default={'ret': 0}, inline_ok=True, keep_eax=True)
    else:
        # exe-only local cleanup: ~CVidFont / ~CString for the label's
        # members, and the conditional eh-array arm (skipped: reads a
        # zeroed stack slot).
        stub('~CVidFont', addrs['vfdtor_orig'], 'thiscall', 0, 0,
             default={'ret': 0}, inline_ok=True)
        stub('CString::~CString', addrs['strdtor_orig'], 'thiscall', 0, 0,
             default={'ret': 0}, inline_ok=True)
        stub('eh_vec_dtor', addrs['arrdtor_orig'], 'stdcall', 4, 16,
             masks=[0, 0, 0, 0, 0], default={'ret': 0}, inline_ok=True)
        stub('operator delete', addrs['delop_orig'], 'cdecl', 1, 0,
             masks=[0, 0], default={'ret': 0}, inline_ok=True)
    return m


SETS = {
    # bitmap path: pRes non-NULL -> RenderDirect(0,left,top,&rv,0,0), no
    # Blt at all, Render(TRUE), return 2.
    'a-bitmap': dict(pres=1, nsurface=0, gns=2, nsurf=2, surf0=1,
                     dblsize=1, abc=0x00AA0011, rgb=0x00BB0022,
                     bltrets=[0, 0],
                     rleft=10, rtop=20, rright=300, rbottom=200,
                     strref=0x12345),
    # fill happy path: 1 Blt + 1 CheckResults after ABC->CTSRGB, return 2.
    'b-fill': dict(pres=0, nsurface=1, gns=2, nsurf=2, surf0=1,
                   dblsize=0, abc=0x00AA0022, rgb=0x00BB0044,
                   bltrets=[0, 0],
                   rleft=3, rtop=4, rright=305, rbottom=201,
                   strref=0x23456),
    # retry path: Blt rets WASSTILLDRAWING,0,0 -> 3 Blt + 2 CheckResults
    # (the stub ret flip driving control flow), return 2.
    'c-retry': dict(pres=0, nsurface=1, gns=2, nsurf=2, surf0=1,
                    dblsize=1, abc=0x00AA0033, rgb=0x00BB0066,
                    bltrets=[WASSTILLDRAWING, 0, 0],
                    rleft=7, rtop=8, rright=310, rbottom=205,
                    strref=0x34567),
    # error arm A: nSurface >= GetNumSurfaces -> return 0, no Blt; label
    # still renders and all dtors run.
    'd-bad-idx': dict(pres=0, nsurface=5, gns=2, nsurf=2, surf0=1,
                      dblsize=0, abc=0x00AA0044, rgb=0x00BB0088,
                      bltrets=[0, 0],
                      rleft=1, rtop=2, rright=303, rbottom=202,
                      strref=0x45678),
    # error arm B: inside range but pSurfaces[n] NULL -> return 0.
    'e-null-surf': dict(pres=0, nsurface=0, gns=2, nsurf=2, surf0=0,
                        dblsize=1, abc=0x00AA0055, rgb=0x00BB00AA,
                        bltrets=[0, 0],
                        rleft=5, rtop=6, rright=308, rbottom=204,
                        strref=0x56789),
    # not driven: pRes non-NULL with an exhausted/bogus surface list (the
    # RenderDirect arm never touches pSurfaces; nothing new reachable).
}
