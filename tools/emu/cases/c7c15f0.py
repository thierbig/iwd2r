"""0x7C15F0 CVidPoly::FillConvexPoly3d(rClip, dwColor, dwFlags, ptRef) [thiscall].

TRUE 3d convex fill: guard n<3 -> FALSE (0x7C1627 cmp [ebx+8],3 / jge),
decompose dwColor into the four COLORREF channels (bytes 0/1/2/3),
stage each over 255.0 (exe fild/fdiv 0x84EDF4) into four separate
stdcall slots and call glColor4f at 0x7C1698 via slot [0x9075A8] -- so
the call IS glColor4f(r, g, b, a).  ours src/CVidPoly.cpp:577
FillConvexPoly3d previously staged GetRValue into all four channels
(green and blue slots got red); fixed this row to the exe's channel
order (0x7C162C-0x7C1698 citation).  The stack-arg float comparison
(GL stdcall args are pushed dwords; fild/fdiv/fstp is bit-exact both
sides) is what pins the channels: any wrong channel shows up as a
glColor4f arg DIFF.  Also pinned by the same mechanism: the 255.0
divisor, SUB_PIXEL_SHIFT 0.2f (exe 0x848398 == ours CVideo3d::
SUB_PIXEL_SHIFT, added to each coordinate), and the vertex coordinates
themselves.

Then: CheckResults3d(0) (0x7BEA80; after every GL call except after
glBegin), glPolygonStipple(m_aDitherMask) under dwFlags&2 (0x7C16CB
push 0x85EAA4), glEnable(GL_POLYGON_STIPPLE=0xb42), glBegin(GL_POLYGON
=9; GL_TRIANGLES is 4) -- deliberately NO CheckResults3d between glBegin and glEnd (exe
0x7C1768..0x7C1844; ours matches) -- an n-1 edge loop over 4-byte
vertices ([eax+esi*4]: WORD x at +0, WORD y at +2) calling the cdecl
static ClipLine (0x795980, 5 args, caller `add esp,0x14`; when it
accepts an edge, two glVertex3f calls with `push 0` as z), glEnd,
CheckResults3d, then glDisable(GL_POLYGON_STIPPLE) + CheckResults3d
only when dwFlags&2 was set (exe `test ebp` at 0x7C1857), return TRUE.

Fixture: GL entry points live in fn-pointer DATA slots on both images
-- kind:'iat' stubs planted at the slot addresses (exe literals
0x9075xx/0x907xxx; ours ('map', decorated static from iwd2r.map); the
magic is planted at add_stub registration, per-side magics differ,
names match).  CheckResults3d stubbed (thiscall, callee pops its int
arg; rcx-style arg compared as None since the vidmode pointer is
per-image).  ClipLine stubbed cdecl nargs=5: its four int* args are
stack-local slots (frame shapes differ -> masked 0) and rClip is
masked too; the CLIPPED coordinates are proven downstream at
glVertex3f instead, and each set flips the accept/reject ret script
(the control-flow driver -- clip-false sets must change the
glVertex3f call count).  GetCurrentVideoMode: exe inlines the
g_pChitin+0x3C4 -> +4 chain (CChitin.cpp "NOTE: Inlined in many
places", 0x597E00); ours calls it out-of-line -> BOTH-side inline_ok
stub with default ret = the planted vidmode block; the chain itself
is planted by hand on both images with ours' offsets asserted from
the PDB against the exe literals (pActiveEngine 0x3C4, pVidMode +4).
The stipple mask pointer arg is masked (0) -- the 16-byte AA/55 content
match of exe 0x85EAA4 vs ours CVidPoly::m_aDitherMask is a listing
comparison, not an emulated read.

this seeded to CVidPoly layout: m_pVertices at +4 -> a vertex blk of
8 x (WORD x, WORD y), m_nVertices at +8 = set size.  ours' offsets
asserted from the PDB against the exe literals.  rClip/ptRef are
'Machine' arg blocks (their addresses flow into the masked ClipLine
call and nothing else reads them).  7 sets: the n<3 guard, plain,
dithered (flags&2), a quad, three clip-flip scripts (reject first /
mixed / all).

Second read (Task 259, whole listing 0x7C15F0-0x7C18A2 against the
source): same everywhere -- `jge` guard on m_nVertices, shr 24 / shr 16
and 0xFF / AH / AL channel split, four fild/fdiv 255.0 slots pushed
a,b,g,r so the call is glColor4f(r,g,b,a), 0.2f (0x848398) added to
every coordinate, `push 0` as z, flags `and 2` tested once and kept in
ebp for the tail, the n-1 edge loop (`jl`, WORD x/y at +0/+2 zero
extended), ClipLine(nXFrom, nYFrom, nXTo, nYTo, rClip), two glVertex3f
per accepted edge, return 1.  The first version called glBegin's mode
"GL_TRIANGLES"; 9 is GL_POLYGON.  New sets decide what the 7 left open:
ClipLine REWRITING its four int& arguments (which pointer feeds which
vertex argument and in which order), a rejected edge between accepted
ones, all 8 vertices (7 edges -- no closing edge back to vertex 0), WORD
coordinates with the high bit set, the channel extremes and odd values,
flag bits other than 2, and the signed guard.
"""

import struct

CASE = {
    'name': 'CVidPoly::FillConvexPoly3d',
    'short': 'VidPoly::3d convex fill',
    'exe': 0x7C15F0,
    'ours': 'CVidPoly::FillConvexPoly3d',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gvm': 0x597E00,
        'gvm_ours': 'CChitin::GetCurrentVideoMode',
        'cr3d': 0x7BEA80,
        'cr3d_ours': 'CVidMode::CheckResults3d',
        'cll': 0x795980,
        'cll_ours': 'CVidMode::ClipLine',
        'g4f': 0x9075A8,
        'g4f_ours': ('map', '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
        'gst': 0x90783C,
        'gst_ours': ('map', '?glPolygonStipple@CVideo3d@@2P6GXPBE@ZA'),
        'gen': 0x907634,
        'gen_ours': ('map', '?glEnable@CVideo3d@@2P6GXI@ZA'),
        'gds': 0x907610,
        'gds_ours': ('map', '?glDisable@CVideo3d@@2P6GXI@ZA'),
        'gbg': 0x907524,
        'gbg_ours': ('map', '?glBegin@CVideo3d@@2P6GXI@ZA'),
        'ged': 0x90763C,
        'ged_ours': ('map', '?glEnd@CVideo3d@@2P6GXXZA'),
        'gv3': 0x907A14,
        'gv3_ours': ('map', '?glVertex3f@CVideo3d@@2P6GXMMM@ZA'),
    },
}

MAX_V = 8
VERTS = [(10, 20), (30, 40), (50, 60), (70, 80),
         (90, 100), (110, 120), (130, 140), (150, 160)]

SETS = {
    'guard-2verts': dict(nv=2, color=0x40C08010, flags=0),
    'base-3': dict(nv=3, color=0x40C08010, flags=0),
    'dither-3': dict(nv=3, color=0x40C08010, flags=2),
    'quad-4': dict(nv=4, color=0x12345678, flags=0),
    'clip-false-first': dict(nv=3, color=0x40C08010, flags=0,
                             clip=[0, 1, 1, 1, 1, 1, 1, 1]),
    'clip-mixed': dict(nv=4, color=0x40C08010, flags=2,
                       clip=[1, 0, 1, 1, 1, 1, 1, 1]),
    'clip-false-all': dict(nv=3, color=0x01020304, flags=2,
                           clip=[0, 0, 0, 0, 0, 0, 0, 0]),
    # second read: ClipLine rewrites (nXFrom, nYFrom, nXTo, nYTo)
    'clip-rewrite-3': dict(nv=3, color=0x40C08010, flags=0,
                           clip=[1, 1],
                           clipw=[(11, 12, 13, 14), (-21, -22, 0x7FFFFFFF, -5)]),
    'clip-rewrite-mixed': dict(nv=5, color=0x40C08010, flags=2,
                               clip=[1, 0, 1, 0],
                               clipw=[(11, 12, 13, 14), (0, 0, 0, 0),
                                      (-31, 0x12345678, 33, 34), (0, 0, 0, 0)]),
    'clip-rewrite-octo': dict(nv=8, color=0x40C08010, flags=0,
                              clip=[1, 1, 1, 1, 1, 1, 1],
                              clipw=[(11 * k + 1, 11 * k + 2, 11 * k + 3, 11 * k + 4)
                                     for k in range(7)]),
    # second read: signed guard
    'guard-0': dict(nv=0, color=0x40C08010, flags=2),
    'guard-neg': dict(nv=-1, color=0x40C08010, flags=2),
    # second read: WORD coordinates with the high bit set (zero extended)
    'word-high-bit': dict(nv=3, color=0x40C08010, flags=0,
                          verts=[(0xFF00, 0x8001), (0xFFFF, 0x7FFF), (0, 1)]),
    # second read: channel extremes and odd values
    'color-white': dict(nv=3, color=0xFFFFFFFF, flags=0),
    'color-black': dict(nv=3, color=0, flags=2),
    'color-odd': dict(nv=3, color=0xFEDCBA98, flags=0),
    # second read: flag bits other than 2
    'flags-1-4': dict(nv=3, color=0x40C08010, flags=5),
    'flags-all-but-2': dict(nv=3, color=0x40C08010, flags=0xFFFFFFFD),
    'flags-all': dict(nv=3, color=0x40C08010, flags=0xFFFFFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from layout import our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    vidmode = blk_alloc(8)
    warp = blk_alloc(8)
    chi = blk_alloc(0x800)
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    verts = blk_alloc(4 * MAX_V)
    rect = blk_alloc(16)
    ptref = blk_alloc(8)
    cells = blk_alloc(8)

    verts_in = [tuple(v) for v in inp['verts']] if 'verts' in inp else VERTS
    assert len(verts_in) <= MAX_V
    mdata = b''.join(struct.pack('<HH', x & 0xFFFF, y & 0xFFFF)
                     for x, y in verts_in)

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidPoly')
        off_verts = oo['m_pVertices'][0]
        off_nverts = oo['m_nVertices'][0]
        co = our_offsets(pdb, 'CChitin')
        wo = our_offsets(pdb, 'CWarp')
        off_pe = co['pActiveEngine'][0]
        off_pv = wo['pVidMode'][0]
        # (nested_offset can't walk pActiveEngine: it is a #guess member
        # with a pointer type the PDB does not type as a class.)
    else:
        # exe literals: m_pVertices [ebx+4], m_nVertices [ebx+8],
        # pActiveEngine [g_pChitin+0x3C4], pVidMode [warp+4]
        off_verts, off_nverts, off_pe, off_pv = 0x4, 0x8, 0x3C4, 0x4
    if side == 'ours':
        # ours' layout must equal the exe's (exe literals on the right)
        assert off_verts == 0x4, off_verts
        assert off_nverts == 0x8, off_nverts
        assert off_pe == 0x3C4, off_pe
        assert off_pv == 0x4, off_pv

    def seed(uc):
        uc.mem_write(this, b'\x77' * size)
        uc.mem_write(this + off_verts, struct.pack('<I', verts))
        # int member: the guard is a signed jge
        uc.mem_write(this + off_nverts, struct.pack('<i', inp['nv']))
        uc.mem_write(verts, mdata)
        # g_pChitin -> warp -> pVidMode, both images
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_pe, struct.pack('<I', warp))
        uc.mem_write(warp + off_pv, struct.pack('<I', vidmode))
        # ClipLine's rClip arg and ptRef get distinct junk coords
        uc.mem_write(rect, struct.pack('<iiii', 5, 7, 195, 115))
        uc.mem_write(ptref, struct.pack('<ii', 33, 44))

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('rClip', rect, 16, 'ref'), ('dwColor', cells, 4, 'val'),
                 ('dwFlags', cells + 4, 4, 'val'), ('ptRef', ptref, 8, 'ref')])
    m.set_arg('dwColor', 0, struct.pack('<I', inp['color']))
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    seed(m.uc)

    # GL entry points: stdcall fn-pointer data slots, planted per side.
    m.add_stub({'name': 'glColor4f', 'addr': a('g4f'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 4, 'pop': 16})
    # mask pointer arg is an own-image data address -> mask it; the
    # 16-byte AA/55 content match (exe 0x85EAA4 vs ours m_aDitherMask)
    # is a listing comparison recorded in the evidence Notes.
    m.add_stub({'name': 'glPolygonStipple', 'addr': a('gst'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0]})
    m.add_stub({'name': 'glEnable', 'addr': a('gen'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'glDisable', 'addr': a('gds'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'glBegin', 'addr': a('gbg'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 1, 'pop': 4})
    m.add_stub({'name': 'glEnd', 'addr': a('ged'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 0})
    m.add_stub({'name': 'glVertex3f', 'addr': a('gv3'), 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 3, 'pop': 12})

    # CheckResults3d: real callee both sides; receiver is the per-image
    # vidmode block -> mask it, keep the int arg compared.
    m.add_stub({'name': 'CVidMode::CheckResults3d', 'addr': a('cr3d'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})

    # ClipLine: cdecl static, 4 int* stack-local slots (frame shapes
    # differ) + rClip, all masked; coordinates are proven at glVertex3f.
    # The ret script is the control-flow driver: reject sets must change
    # the glVertex3f call count (flip proof).
    cll = {'name': 'CVidMode::ClipLine', 'addr': a('cll'),
           'conv': 'cdecl', 'nargs': 5,
           'arg_masks': [0, 0, 0, 0, None], 'default': {'ret': 1}}
    if 'clip' in inp:
        cll['rets'] = list(inp['clip'])
    if 'clipw' in inp:
        # ClipLine rewrites its int& arguments: one [(slot, [dwords])]
        # list per call, consumed in lockstep with 'rets'.
        cll['rets_writes'] = [[(i, [v]) for i, v in enumerate(w)]
                              for w in inp['clipw']]
    m.add_stub(cll)

    # exe inlines GetCurrentVideoMode (CChitin.cpp NOTE); ours calls it
    # out-of-line -> both-side inline_ok stub, ret = the planted vidmode.
    m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'addr': a('gvm'),
                'conv': 'thiscall', 'nargs': 0, 'inline_ok': True,
                'default': {'ret': vidmode}})

    return m
