"""Differential emu case for CVidInf::FXTextOut (exe 0x79D970).

exe decode (listing in /tmp/t111/79d970.txt; RVAs shown are VA-0x400000):

  head (0x79D970): thiscall, ret 0x1C, 7 stack args
    pFont=[esp+0xC] &sString=[esp+0x10] x=[esp+0x14] y=[esp+0x18]
    &rClip=[esp+0x1C] dwFlags=[esp+0x20] bDemanded=[esp+0x24]
    - 0x79D97B mov ecx,[eax+0x91C]   g_pChitin->cVideo.m_bIs3dAccelerated
      -> nonzero = 3d path, else non-3d path at 0x79DA13
  3d path:
    - 0x79D981 mov ecx,[eax+0x924]   cVideo.field_13A
    - arm1 (field_13A != 0, 0x79D991-0x79D9C9): pitch = [0x85E838] << 9
      (bytes-per-texel const 4 * FX width 512 = 2048); pushes bDemanded,
      dwFlags, &rClip, y, x, 2048, 0x907B20 (texImageData), &sString;
      call 0x7A1090 CVidFont::TextOut3d (thiscall, pop 0x20)
    - arm2 (field_13A == 0, 0x79D9CC-0x79DA10): width = [esi+0x168] -
      [esi+0x160] (m_rLockedRect right-left), pitch = width *
      [0x85E838]; same 8-arg push; call 0x7A1090
  non-3d path:
    - 0x79DA13 mov ecx,[esi+0x118]   m_SurfaceDesc.lpSurface
      NULL -> xor eax,eax; ret 0x1C (FALSE)
    - 0x79DA24 mov eax,[eax+0x2e8]   g_pChitin->m_sFontName.m_pchData
      (GetCurrentVideoMode/GetFontName are INLINED here, not called)
    - 0x79DA3A push 0x8C5CF8 (""); call 0x7E7A54 (in-image CRT strcmp,
      cdecl, caller cleans 8)
    - empty font (strcmp == 0) -> TextOut arm at 0x79DACF
    - else 0x79DA44: push 0x8ABB60 ("STATES2"); lea ecx,[edi+0xac]
      (pFont->cResRef); call 0x78ABB0 CResRef::operator==(PCSTR)
      (thiscall, callee cleans 4); equal -> TextOut arm
    - TextOut arm (0x79DACF-0x79DAFD): pushes bDemanded, dwFlags,
      &rClip, y, x, [esi+0x104] lPitch, [esi+0x118] lpSurface,
      &sString; mov ecx,edi; call 0x793820 CVidFont::TextOut
    - GetFXSurface path (0x79DA58): mov edx,[0x8CF6D8]; mov
      eax,[edx+0x3c4] pActiveEngine; mov ecx,[eax+4] pVidMode (inlined
      CChitin::GetCurrentVideoMode); mov esi,[esp+0x20] saves dwFlags;
      lea edx,[esp+0x20] -- the dwFlags ARG SLOT doubles as the
      nSurface out-local; push esi; push edx; call [eax+0xC4] virtual
      CVidMode::GetFXSurface(&nSurface, dwFlags) (callee cleans 8);
      eax 0 -> ret FALSE
    - else 0x79DA8A: pushes bDemanded, dwFlags(esi), then copies the
      clip rect BY VALUE (sub esp,0x10; 4 dwords left/top/right/bottom
      from [ecx]..[ecx+0xC] -- rClip is a by-value CRect, matching the
      TextOutEx ABI fix 1658dc582), pushes y, x, &sString, [esp+0x3c]
      (= the written nSurface); mov ecx,edi; call 0x793A70
      CVidFont::TextOutEx (10 slots, pop 0x28)

ours (src/CVidInf.cpp:1467): same shape --
  render::Active() backend guard first (EXEMPT per 79D970.md front
  matter; the case plants the backend global NULL ours-side so it
  short-circuits identically), cVideo.Is3dAccelerated() / field_13A,
  TextOut3d, lpSurface NULL, GetFontName()=="" (out-of-line call +
  CStringCompare + temp CString dtor where the exe inlines all three),
  GetResRef()=="STATES2" (out-of-line ??8CResRef), GetCurrentVideoMode
  (out-of-line where the exe inlines the +0x3C4/+4 chain), virtual
  GetFXSurface(nSurface, dwFlags), TextOutEx by-value rect.

Stub/token notes:
  - TextOut3d/TextOut/TextOutEx stubbed both sides (rendering callees;
    their own units are separate rows). The texImage lane (exe literal
    0x907B20 vs ours' CVideo3d::texImageData symbol) is masked; pitch,
    rect and string lanes stay live.
  - GetFXSurface is reached through a planted vtbl slot 0xC4 on a fake
    CVidMode both sides (exe 0x79DA71 call [eax+0xc4]); its stub writes
    nSurface into the caller-provided out slot (STACK both sides) and
    TextOutEx's first arg reads it back live.
  - font-name compare: exe in-image CRT strcmp 0x7E7A54 vs ours
    CStringCompare -- same stub name + action 'strcmp' over the live
    bytes; arg_cstr pins the content tokens.
  - CResRef::operator==(LPCSTR) stubbed both sides, result scripted
    per set; arg_cstr pins the "STATES2" literal content.
  - ours-only inline_ok stubs (compiler-codegen placement, c5549d0
    precedent): GetCurrentVideoMode, GetFontName (sret writes
    m_pchData), CString::~CString.

Sets cover: both 3d arms + zero-width, lpSurface NULL, empty font,
STATES2 resref, FX ok / FX fail, int extremes.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CVidInf::FXTextOut',
    'short': 'c79d970',
    'exe': 0x79D970,
    'ours': ('map', '?FXTextOut@CVidInf@@QAEHPAVCVidFont@@ABVCString@@HHABVCRect@@IH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        't3d_orig': 0x7A1090,
        't3d_ours': ('map', '?TextOut3d@CVidFont@@QAEHABVCString@@PAGHHHABVCRect@@IH@Z'),
        'to_orig': 0x793820,
        'to_ours': ('map', '?TextOut@CVidFont@@QAEHABVCString@@PAGHHHABVCRect@@IH@Z'),
        'tx_orig': 0x793A70,
        'tx_ours': ('map', '?TextOutEx@CVidFont@@QAEHHABVCString@@HHVCRect@@IH@Z'),
        'scmp_orig': 0x7E7A54,
        'scmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'op2_orig': 0x78ABB0,
        'op2_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
        'gfn_ours': ('map', '?GetFontName@CChitin@@QAE?AVCString@@XZ'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'gvm_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'rend_ours': ('map', '?active@detail@render@@3PAUBackend@2@A'),
    },
}

# exe-side member offsets (iwd2.exe, VA-0x400000):
_EXE_OFFS = {
    'sfn': 0x2E8,      # 0x79DA24 mov eax,[eax+0x2e8]  m_sFontName.m_pchData
    'is3d': 0x91C,     # 0x79D97B mov ecx,[eax+0x91c]  cVideo.m_bIs3dAccelerated
    'f13a': 0x924,     # 0x79D981 mov ecx,[eax+0x924]  cVideo.field_13A
    'pae': 0x3C4,      # 0x79DA5B mov eax,[edx+0x3c4]  pActiveEngine
    'pvm': 0x4,        # 0x79DA68 mov ecx,[eax+4]      CWarp::pVidMode
    'lpitch': 0x104,   # 0x79DAEF mov edx,[esi+0x104]  m_SurfaceDesc.lPitch
    'lpsurf': 0x118,   # 0x79DA13 mov ecx,[esi+0x118]  m_SurfaceDesc.lpSurface
    'rlleft': 0x160,   # 0x79D9D5 mov edi,[esi+0x160]  m_rLockedRect.left
    'resref': 0xAC,    # 0x79DA4B lea ecx,[edi+0xac]   CVidFont::cResRef
}


def _build_offsets(side, pe):
    if side != 'ours':
        return dict(_EXE_OFFS)
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    cc = layout.our_offsets(pdb, 'CChitin')
    off = {
        'sfn': cc['m_sFontName'][0],
        'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
        'f13a': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13A')),
        'pae': cc['pActiveEngine'][0],
        'lpitch': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lPitch')),
        'lpsurf': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lpSurface')),
        'rlleft': layout.nested_offset(pdb, 'CVidInf', ('m_rLockedRect', 'left')),
        'resref': layout.our_offsets(pdb, 'CVidFont')['cResRef'][0],
    }
    try:
        off['pvm'] = layout.nested_offset(pdb, 'CChitin', ('pActiveEngine', 'pVidMode'))
    except Exception:
        off['pvm'] = None  # ours' GetCurrentVideoMode is stubbed; chain never walked
    return off


_BASE = {
    'is3d': 0,
    'f13a': 1,
    'lpsurf': 0x40000000,     # fake surface pointer (TextOut stubbed, never derefs)
    'lpitch': 2048,
    'fname': 'MYFONT',        # g_pChitin->m_sFontName content
    'fontres': 'MYFONT  ',    # pFont->cResRef content (8-byte resref)
    'cmp2': 0,                # CResRef::operator==(LPCSTR) result
    'gfxret': 1,
    'nsurf': 7,
    'txret': 1,
    'toret': 1,
    't3dret': 1,
    'x': 10,
    'y': 20,
    'clip': (1, 2, 300, 200),
    'dwflags': 0x40,
    'bdem': 1,
    'rlrect': (0, 0, 128, 64),
}


def _s(**kw):
    d = dict(_BASE)
    d.update(kw)
    return d


def build(side, inp, pe, addrs, ctx):
    # lazy import: the contract test loads case modules without unicorn
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    p = pack
    BLK_PTR[0] = BLK_LO
    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1A00)
    warp = blk_alloc(0x10)
    mode = blk_alloc(0x40)
    vtbl = blk_alloc(0x100)      # needs slot 0xC4
    font = blk_alloc(0x100)
    scstr = blk_alloc(8)         # the sString CString object (m_pchData)
    sbytes = blk_alloc(0x20)     # sString chars (never read; TextOut* stubbed)
    clip = blk_alloc(0x10)
    pfont = blk_alloc(4)
    nx = blk_alloc(4)
    ny = blk_alloc(4)
    nfl = blk_alloc(4)
    nbd = blk_alloc(4)

    fname = inp['fname'].encode()
    strb = blk_alloc(12 + len(fname) + 1)   # CStringData (locked: nRefs -1)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pFont', pfont, 4, 'val'),
                 ('sString', scstr, 4, 'ref'),
                 ('x', nx, 4, 'val'),
                 ('y', ny, 4, 'val'),
                 ('rClip', clip, 0x10, 'ref'),
                 ('dwFlags', nfl, 4, 'val'),
                 ('bDemanded', nbd, 4, 'val')])
    m.set_arg('pFont', 0, p('<I', font))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('dwFlags', 0, p('<I', inp['dwflags']))
    m.set_arg('bDemanded', 0, p('<I', inp['bdem']))

    # CVidInf surface/lock state
    m.uc.mem_write(this + off['lpitch'], p('<I', inp['lpitch']))
    m.uc.mem_write(this + off['lpsurf'], p('<I', inp['lpsurf']))
    m.uc.mem_write(this + off['rlleft'], p('<i', inp['rlrect'][0]))
    m.uc.mem_write(this + off['rlleft'] + 8, p('<i', inp['rlrect'][2]))

    # font object: cResRef at off['resref']; sString CString -> chars
    m.uc.mem_write(font + off['resref'], inp['fontres'].ljust(8, '\0').encode())
    m.uc.mem_write(scstr, p('<I', sbytes))
    m.uc.mem_write(sbytes, b'HELLO\0')
    m.uc.mem_write(clip, p('<4i', *inp['clip']))

    # g_pChitin -> m_sFontName CString -> strb chars; 3d flags in cVideo
    m.uc.mem_write(strb, p('<iii', -1, len(fname), len(fname)) + fname + b'\0')
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + off['sfn'], p('<I', strb + 12))
    m.uc.mem_write(chitin + off['is3d'], p('<I', inp['is3d']))
    m.uc.mem_write(chitin + off['f13a'], p('<I', inp['f13a']))

    # engine chain (exe walks it inlined; ours' GetCurrentVideoMode stubbed)
    m.uc.mem_write(chitin + off['pae'], p('<I', warp))
    if off.get('pvm'):
        m.uc.mem_write(warp + off['pvm'], p('<I', mode))
    else:
        m.uc.mem_write(warp + _EXE_OFFS['pvm'], p('<I', mode))
    m.uc.mem_write(mode, p('<I', vtbl))

    # fake GetFXSurface entry behind the CVidMode vtbl slot 0xC4 (both sides)
    fxbuf = STUB_PAGE + 0x800
    m.uc.mem_write(vtbl + 0xC4, p('<I', fxbuf))

    if side == 'ours':
        # render backend NULL -> Active() short-circuits (exempt guard,
        # docs/evidence/79D970.md front matter)
        m.uc.mem_write(addrs['rend_ours'], p('<I', 0))

    # rendering callees (their own units are separate rows)
    m.add_stub({'name': 'CVidFont::TextOut3d', 'kind': 'code',
                'addr': addrs['t3d_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 0x20,
                # texImage lane: exe literal 0x907B20 vs ours'
                # CVideo3d::texImageData symbol
                'arg_masks': [None, None, 0, None, None, None, None, None, None],
                'default': {'ret': inp['t3dret']}})
    m.add_stub({'name': 'CVidFont::TextOut', 'kind': 'code',
                'addr': addrs['to_' + side], 'conv': 'thiscall',
                'nargs': 8, 'pop': 0x20,
                'arg_masks': [None] * 9,
                'default': {'ret': inp['toret']}})
    m.add_stub({'name': 'CVidFont::TextOutEx', 'kind': 'code',
                'addr': addrs['tx_' + side], 'conv': 'thiscall',
                'nargs': 10, 'pop': 0x28,
                'arg_masks': [None] * 11,
                'default': {'ret': inp['txret']}})

    # font-name compare over live bytes (exe in-image CRT strcmp vs ours
    # CStringCompare); arg_cstr pins content tokens, not raw addresses
    m.add_stub({'name': 'CStringCompare', 'kind': 'code',
                'addr': addrs['scmp_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'action': 'strcmp',
                'arg_cstr': [True, True]})

    # CResRef::operator==(LPCSTR): result scripted per set, literal
    # content pinned
    m.add_stub({'name': 'CResRef::operator==(LPCSTR)', 'kind': 'code',
                'addr': addrs['op2_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_cstr': [None, True],
                'default': {'ret': inp['cmp2']}})

    # GetFXSurface(&nSurface, dwFlags): writes the out slot (stack_args[0])
    m.add_stub({'name': 'CVidMode::GetFXSurface', 'kind': 'code',
                'addr': fxbuf, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': inp['gfxret'],
                            'writes': [(0, [(inp['nsurf'], 4)])]}})

    if side == 'ours':
        # exe inlines the +0x3C4/+4 chain (0x79DA5B/0x79DA68); ours calls
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': mode}})
        # exe inlines GetFontName to a direct [chitin+0x2e8] read
        # (0x79DA24); ours calls it out-of-line into a temp CString
        m.add_stub({'name': 'CChitin::GetFontName', 'kind': 'code',
                    'addr': addrs['gfn_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                    'inline_ok': True, 'ret': 'arg0',
                    'rets_writes': [[(0, [(strb + 12, 4)])]]})
        # ours' temp CString dtor: compiler codegen placement (locked
        # string, no free); exe's inlined compare never constructs it
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                    'inline_ok': True})
    return m


SETS = {
    'A-3d-f13a-fxwidth': _s(is3d=1, f13a=1),                           # pitch [4]<<9 = 2048
    'B-3d-locked-width': _s(is3d=1, f13a=0, rlrect=(0, 0, 300, 200)),  # pitch 300*4 = 1200
    'C-3d-zero-width':   _s(is3d=1, f13a=0, rlrect=(50, 50, 50, 50)),  # pitch 0
    'D-lpsurf-null':     _s(lpsurf=0),                                 # FALSE, no callees
    'E-empty-font':      _s(fname=''),                                 # strcmp==0 -> TextOut
    'F-states2':         _s(cmp2=1, fontres='STATES2'),                # op== -> TextOut
    'G-fx-ok':           _s(),                                         # GetFXSurface -> TextOutEx
    'H-fx-fail':         _s(gfxret=0),                                 # FALSE
    'I-extremes':        _s(x=-100000, y=0x7FFFFFFF, dwflags=0xFFFFFFFF,
                           bdem=0, clip=(-50, -50, 0, 0), nsurf=0x7FFFFFFF),
}
