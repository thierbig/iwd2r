"""CVidCell::StoreBackground (0x7AE3F0, 7-arg) vs ours.

VOID thiscall (ret 0x1C: nFrom, nTo, x, y, &rClip, &rStorage, bNumbered).
Gate: push 0; mov eax,[esi]; call [eax+0x18] = virtual GetFrame(FALSE)
(0x7ae3fa; ours slot /* 0018 */) -- zero skips EVERYTHING and leaves
rStorage untouched (exe je 0x7ae582 pops + ret 0x1C, no store).

Frame math from m_pFrame (this+0xD0; FRAMEENTRY {WORD nWidth+0,
WORD nHeight+2, short nCenterX+4, short nCenterY+6} on both sides):
left = x - nCenterX, top = y - nCenterY (movsx word reads at 0x7ae42c/31).
bNumbered arm (0x7ae42a test al): right = max(left+nWidth, x+g/2) and
bottom = max(top+nHeight, y+g/2) where g = BYTE [0x85DE4B] (0x7ae43b
movzx eax,byte; shr 1) -- the exe image's initial byte is 32 (verified
raw), so g/2 = 16 and ours' literal +16 matches the compiled-in value.
Non-numbered (0x7ae45d): right = left+nWidth, bottom = top+nHeight.

Clip intersect (0x7ae46e..0x7ae4b3, ebx = [esp+0x34] = &rClip): left/top
clamped UP (jge keep), right/bottom clamped DOWN (jl keep) -- ours'
"< clip.left / >= clip.right" guards, same compares. Empty-rect guard
0x7ae4b7/0x7ae4bf jge 0x7ae570: NO blit but rStorage IS still written
(0x7ae570 eax=[esp+0x38] &rStorage, four dwords), same as ours' guard.

Blit (0x7ae4c7..0x7ae516): edx = [0x8CF6D8] = g_pChitin (global sits 4
bytes below g_pBaldurChitin 0x8CF6DC); GetCurrentVideoMode() is INLINED
twice -- eax=[edx+0x3C4] (CChitin::pActiveEngine) then [+4]
(CWarp::pVidMode), NULL -> 0; pSurfaces at CVidMode+0xA0 (a pointer);
src = pSurfaces[nFrom], dst = pSurfaces[nTo]. Direct call
0x7B68B0(this=[edx]+0x7F2 = g_pChitin->cVideo(0x7EA).cVidBlitter(+8),
dst, 0, 0, src, &rect, 0x10) with lpSrcRect pointing at the exe's STACK
LOCAL copy (esp+0x10) -- ours passes &rStorage directly, so that arg is
masked. HRESULT -> esi; CheckResults 0x799F40(this=mode, hr) -- ours'
CChitin::GetCurrentVideoMode is a real out-of-line call (stubbed
ours-side; the fixture also seeds the exe's inlined chain on both sides
so either shape works). DDERR_SURFACELOST 0x887601C2 (0x7ae541 cmp) /
DDERR_WASSTILLDRAWING 0x8876021C (0x7ae547 cmp) fall to the retry
condition: eax=[edx+0x1932] (CChitin::field_1932), je 0x7ae4d5 = loop
back while field_1932 == 0 -- ours' do-while (!g_pChitin->field_1932).
A terminating TWO-iteration run is impossible (field_1932 is fixed
memory: 0 -> infinite, nonzero -> exit), so error sets use
field_1932=1 (one call, loop exits at the while) and document this.

Stubs: GetFrame (0x7B0980), BltFast (0x7B68B0), CheckResults (0x799F40)
both sides; GetCurrentVideoMode ours-only (inline_ok). BltFast's this is
NOT masked -- it compares ours' g_pChitin+cVideo.cVidBlitter offsets
against the exe literal +0x7F2 on every blit set.
"""

from struct import pack

CASE = {
    'name': 'CVidCell::StoreBackground',
    'short': 'c7ae3f0',
    'exe': 0x7AE3F0,
    'ours': ('map', '?StoreBackground@CVidCell@@UAEXHHHHABVCRect@@AAV2@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidCell',
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gframe_orig': 0x7B0980,
        'gframe_ours': 'CVidCell::GetFrame',
        'blt_orig': 0x7B68B0,
        'blt_ours': 'CVidBlitter::BltFast',
        'chk_orig': 0x799F40,
        'chk_ours': 'CVidMode::CheckResults',
        'gvm_ours': 'CChitin::GetCurrentVideoMode',
    },
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from layout.our_offsets.
    'frame': 0xD0,      # 0x7ae420 mov ecx,[esi+0xd0] (CVidCell::m_pFrame)
    'pae': 0x3C4,       # 0x7ae4d5 mov eax,[edx+0x3c4] (CChitin::pActiveEngine)
    'pvm': 0x4,         # 0x7ae4df mov ecx,[eax+4] (CWarp::pVidMode)
    'psurf': 0xA0,      # 0x7ae4f1 mov ecx,[ecx+0xa0] (CVidMode::pSurfaces)
    'blt': 0x7F2,       # 0x7ae4f9 lea ecx,[edx+0x7f2] (cVideo+8 cVidBlitter)
    'flag': 0x1932,     # 0x7ae54f mov eax,[edx+0x1932] (CChitin::field_1932)
    'gbyte': 0x85DE4B,  # 0x7ae43b movzx eax,byte [0x85de4b]; shr eax,1 (=16)
}

_BASE = {
    'gfret': 1,
    'bltret': 0,
    'flag1932': 0,
    'nFrom': 0,
    'nTo': 1,
    'x': 100,
    'y': 200,
    'w': 64,
    'h': 48,
    'cx': 32,
    'cy': 16,
    'clip': (0, 0, 1000, 1000),
    'bnum': 0,
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        vc = layout.our_offsets(pdb, 'CVidCell')
        cc = layout.our_offsets(pdb, 'CChitin')
        vm = layout.our_offsets(pdb, 'CVidMode')
        off = {
            'frame': vc['m_pFrame'][0],
            'pae': cc['pActiveEngine'][0],
            'pvm': layout.nested_offset(pdb, 'CWarp', ('pVidMode',)),
            'psurf': vm['pSurfaces'][0],
            'blt': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'cVidBlitter')),
            'flag': cc['field_1932'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = pack
    BLK_PTR[0] = BLK_LO
    off = _build_offsets(side, pe)
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1A00)
    warp = blk_alloc(0x10)
    mode = blk_alloc(0x100)
    surfarr = blk_alloc(0x20)
    sfa = blk_alloc(4)
    sfb = blk_alloc(4)
    clip = blk_alloc(0x10)
    storage = blk_alloc(0x10)
    vtbl = blk_alloc(0x30)
    nfrm = blk_alloc(4)
    nto = blk_alloc(4)
    nx = blk_alloc(4)
    ny = blk_alloc(4)
    nbnum = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nFrom', nfrm, 4, 'val'), ('nTo', nto, 4, 'val'),
                 ('x', nx, 4, 'val'), ('y', ny, 4, 'val'),
                 ('rClip', clip, 0x10, 'ref'),
                 ('rStorage', storage, 0x10, 'ref'),
                 ('bNumbered', nbnum, 4, 'val')])
    m.set_arg('nFrom', 0, p('<I', inp['nFrom'] & 0xFFFFFFFF))
    m.set_arg('nTo', 0, p('<I', inp['nTo'] & 0xFFFFFFFF))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('bNumbered', 0, p('<I', inp['bnum']))
    m.uc.mem_write(clip, p('<4i', *inp['clip']))
    m.uc.mem_write(storage, p('<4I', 0xAAAAAAAA, 0xAAAAAAAA,
                              0xAAAAAAAA, 0xAAAAAAAA))

    m.set_this(0, p('<I', vtbl))
    m.uc.mem_write(vtbl + 0x18, p('<I', addrs['gframe_' + side]))
    frame = blk_alloc(0x10)
    m.set_this(off['frame'], p('<I', frame))
    m.uc.mem_write(frame, p('<HHhh', inp['w'], inp['h'], inp['cx'], inp['cy']))

    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + off['pae'], p('<I', warp))
    m.uc.mem_write(warp + off['pvm'], p('<I', mode))
    m.uc.mem_write(mode + off['psurf'], p('<I', surfarr))
    m.uc.mem_write(surfarr, p('<II', sfa, sfb))
    m.uc.mem_write(chitin + off['flag'], p('<I', inp['flag1932']))

    m.add_stub({'name': 'CVidCell::GetFrame', 'kind': 'code',
                'addr': addrs['gframe_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': inp['gfret']}})
    m.add_stub({'name': 'CVidBlitter::BltFast', 'kind': 'code',
                'addr': addrs['blt_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18,
                'arg_masks': [None, None, None, None, None, 0, None],
                'default': {'ret': inp['bltret']}})
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': addrs['chk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gvm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': mode}})
    return m


def _s(**kw):
    base = dict(_BASE)
    base.update(kw)
    return base


SETS = {
    'A-gate-false': _s(gfret=0),
    'B-happy': _s(),
    'C-numbered-small': _s(bnum=1, w=4, h=4, cx=30, cy=40),
    'D-numbered-wide': _s(bnum=1, w=200, h=100, cx=10, cy=10),
    'E-clip-clamps': _s(x=10, y=10, cx=0, cy=0, clip=(20, 20, 50, 40)),
    'F-empty-rect': _s(clip=(200, 200, 300, 300)),
    'G-lost-exit': _s(bltret=0x887601C2, flag1932=1),
    'H-wasstill-exit': _s(bltret=0x8876021C, flag1932=1),
    'I-success-flag1': _s(bltret=0, flag1932=1),
    'J-extremes-negative': _s(cx=200, cy=250, clip=(-500, -500, 500, 500)),
}
