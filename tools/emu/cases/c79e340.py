"""0x79E340 CVidInf::BKTextOut -- differential emu case.

thiscall, 7 stack args (CVidFont* pFont, const CString& sString, int x,
int y, const CRect& rClip, DWORD dwFlags, BOOL bDemanded), BOOL.  Four
dispatch branches, verified branch-for-branch identical by paired decode
(exe 0x79E340 / ours built 0x008303f0):

  1. g_pChitin->cVideo.m_bIs3dAccelerated (chitin+0x91c BOTH sides,
     exe 0x79E352 cmp dword [eax+0x91c],0 / ours 0x83040B) -> build
     rect = clip moved by (m_rLockedRect.left, m_rLockedRect.top)
     (this+0x160/0x164 exe; ours codegen reads the same pair via the
     m_rLockedRect member) and tail-call CVidFont::TextOut3d(sString&,
     x+left, y+top, &rect, dwFlags, bDemanded) -- 6 stack args, ret 0x18.
  2. else if g_pChitin->m_sFontName.Compare("") == 0 (exe inlines
     strcmp: mov eax,[chitin+0x2e8]; push ""; push eax; call 0x7E7A54;
     ours calls CString::Compare -- unlike callee, same decision)
     -> CVidFont::TextOut(sString&, m_SurfaceDesc.lpSurface,
     m_SurfaceDesc.lPitch, x, y, &rClip, dwFlags, bDemanded) -- 8 stack
     args, ret 0x20; x/y/rClip passed through UNmoved.
  3. else if pFont->GetResRef() == "STATES2" (exe: lea ecx,[edi+0xac];
     push &s_STATES2 0x8abb60; call 0x78ABB0; ours: same ecx arithmetic,
     pushes &"STATES2" literal -- same decision, different string
     address) -> same TextOut branch.
  4. else rect moved again -> CVidFont::TextOutEx(CVIDINF_SURFACE_BACK,
     sString&, x+left, y+top, rect BY VALUE (4 dwords), dwFlags,
     bDemanded) -- 10 stack args, ret 0x28.  ours copies the by-value
     rect with movups xmm0 (0x83055e).

Ours' render-API dispatch guard (src/render/api.h, WSO delta) reads the
zero-initialised render::Active() global, so with no backend installed
it falls through on both emu images -- no stub needed and the guard is
not part of the measured contract (original has no guard).

Stubs: the three TextOut callees are kind-func stubs on the real callee
addresses with FULL arg records -- the x/y/rect moves are exactly what
this case verifies (rect left/top += locked.left/top, right/bottom
+= the same pair, per the source's all-four-sides move).  The two
decision callees are paired under one spec name per side with all args
masked: 'fontname-cmp' (exe cdecl strcmp nargs 2 pop 0 / ours thiscall
Compare nargs 1 pop 4 -- recorded streams both [0,0]) and
'CResRef::operator==' (arg_masks [None, 0]: keep ecx = pFont+0xac which
both sides compute identically, mask the string operand whose image
address differs).  The per-set stub rets drive branch selection; the
downstream TextOut* records carry the real verification.  Kind-func
hooking makes ours' jmp thunks (0x413543/0x411e5f/0x408e04/0x411865/
0x401e6f) transparent.

Sets cover: 3d branch (positive and negative locked/clip arithmetic,
TextOut3d ret passthrough 0 and 1), empty fontname -> unmoved TextOut,
STATES2 -> unmoved TextOut, default -> moved by-value TextOutEx (two
value variants incl. bDemanded/flags variation).
"""

from struct import pack

CASE = {
    'name': 'CVidInf::BKTextOut',
    'short': 'c79e340',
    'exe': 0x79E340,
    'ours': '?BKTextOut@CVidInf@@QAEHPAVCVidFont@@ABVCString@@HHABVCRect@@IH@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x180,
    'members': [],
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'textout3d_orig': 0x7A1210,
        'textout3d_ours': ('map', '?TextOut3d@CVidFont@@QAEHABVCString@@HHABVCRect@@IH@Z'),
        'textout_orig': 0x793820,
        'textout_ours': ('map', '?TextOut@CVidFont@@QAEHABVCString@@PAGHHHABVCRect@@IH@Z'),
        'textoutex_orig': 0x793A70,
        'textoutex_ours': ('map', '?TextOutEx@CVidFont@@QAEHHABVCString@@HHVCRect@@IH@Z'),
        'opeq_orig': 0x78ABB0,
        'opeq_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
        'fontcmp_orig': 0x7E7A54,
        'fontcmp_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
    },
    'returns': 'u32',       # BOOL in EAX (callee's ret passes through)
    'vptr_norm': False,
}

_OFFS = {}

_EXE_OFFS = {
    'locked_l': 0x160,   # m_rLockedRect.left  (0x79E37x mov [ebp+..],[esi+0x160])
    'locked_t': 0x164,   # m_rLockedRect.top
    'lpsurf': 0x118,     # m_SurfaceDesc.lpSurface -> TextOut arg1
    'lpitch': 0x104,     # m_SurfaceDesc.lPitch    -> TextOut arg2
    'is3d': 0x91c,       # cVideo.m_bIs3dAccelerated (0x79E352)
}

_BASE = {
    'is3d': 0,                   # chitin+0x91c
    'cmp': 1,                    # fontname-cmp stub ret (0 = empty -> TextOut)
    'eq': 0,                     # CResRef::operator== ret (1 = STATES2 -> TextOut)
    'ml': 40, 'mt': 30,          # m_rLockedRect.left/.top
    'x': 15, 'y': 25,
    'cl': 10, 'ct': 20, 'cr': 110, 'cb': 80,
    'dem': 1,                    # bDemanded
    'flags': 2,                  # dwFlags
    'pitch': 1280,               # m_SurfaceDesc.lPitch value
    't3dret': 0,                 # TextOut3d stub ret (passthrough pin)
}

SETS = {
    't3d':     {**_BASE, 'is3d': 1},
    't3d2':    {**_BASE, 'is3d': 1, 'ml': -5, 'mt': -7, 'x': -3, 'y': 60,
                'cl': -2, 'ct': -4, 'cr': 55, 'cb': 44, 't3dret': 1},
    'bitmap':  {**_BASE, 'cmp': 0},
    'states2': {**_BASE, 'eq': 1},
    'ex':      {**_BASE},
    'ex2':     {**_BASE, 'ml': -5, 'mt': -7, 'x': -3, 'y': 60,
                'cl': -2, 'ct': -4, 'cr': 55, 'cb': 44,
                'dem': 0, 'flags': 0x40},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidInf')
        off = {
            'locked_l': vi['m_rLockedRect'][0],
            'locked_t': vi['m_rLockedRect'][0] + 4,
            'lpsurf': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lpSurface')),
            'lpitch': layout.nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lPitch')),
            'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # g_pChitin -> one chitin block; only m_bIs3dAccelerated is read.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['is3d'], pack('<I', inp['is3d']))

    # this (CVidInf): locked-rect origin pair + surface desc cells.  The
    # chitin+0x2e8 CString cell stays zero (exe pushes its content as
    # strcmp s1; ours pushes its address -- both callees stubbed/masked).
    m.uc.mem_write(this + off['locked_l'], pack('<i', inp['ml']))
    m.uc.mem_write(this + off['locked_t'], pack('<i', inp['mt']))
    m.uc.mem_write(this + off['lpitch'], pack('<i', inp['pitch']))
    surf = blk_alloc(0x40)          # lpSurface value: recorded, never read
    m.uc.mem_write(this + off['lpsurf'], pack('<I', surf))

    # Stack args, left-to-right arg0..arg6 (start() pushes reversed).
    font = blk_alloc(0x100)         # CVidFont: only pFont and pFont+0xac
                                    # (op-eq this) are ever recorded
    sstr = blk_alloc(0x10)          # CString&: opaque, callees stubbed
    clip = blk_alloc(0x10)
    m.uc.mem_write(clip, pack('<4i', inp['cl'], inp['ct'], inp['cr'],
                              inp['cb']))
    vals = {}
    for nm, v in (('x', inp['x']), ('y', inp['y']),
                  ('flags', inp['flags']), ('dem', inp['dem'])):
        b = blk_alloc(4)
        m.uc.mem_write(b, pack('<i', v))
        vals[nm] = b
    m.arg_blocks = [
        ('pFont', font, 4, 'ref'),
        ('sString', sstr, 4, 'ref'),
        ('x', vals['x'], 4, 'val'),
        ('y', vals['y'], 4, 'val'),
        ('rClip', clip, 0x10, 'ref'),
        ('dwFlags', vals['flags'], 4, 'val'),
        ('bDemanded', vals['dem'], 4, 'val'),
    ]

    # Three TextOut callees: full arg record (the moves ARE the test).
    m.add_stub({
        'name': 'CVidFont::TextOut3d', 'kind': 'func',
        'addr': addrs['textout3d_' + side], 'conv': 'thiscall',
        'nargs': 6, 'pop': 24,
        'default': {'ret': inp['t3dret']},
    })
    m.add_stub({
        'name': 'CVidFont::TextOut', 'kind': 'func',
        'addr': addrs['textout_' + side], 'conv': 'thiscall',
        'nargs': 8, 'pop': 32,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidFont::TextOutEx', 'kind': 'func',
        'addr': addrs['textoutex_' + side], 'conv': 'thiscall',
        'nargs': 10, 'pop': 40,
        'default': {'ret': 0},
    })

    # Unlike-callee pairing under one spec name: the decision rets drive
    # branch selection; arg streams masked to [0,0] on both sides.
    m.add_stub({
        'name': 'fontname-cmp', 'kind': 'func',
        'addr': addrs['fontcmp_' + side],
        'conv': 'cdecl' if side == 'orig' else 'thiscall',
        'nargs': 2 if side == 'orig' else 1,
        'pop': 0 if side == 'orig' else 4,
        'arg_masks': [0, 0],
        'default': {'ret': inp['cmp']},
    })
    m.add_stub({
        'name': 'CResRef::operator==', 'kind': 'func',
        'addr': addrs['opeq_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4,
        'arg_masks': [None, 0],     # keep ecx (pFont+0xac), mask string
        'default': {'ret': inp['eq']},
    })
    return m
