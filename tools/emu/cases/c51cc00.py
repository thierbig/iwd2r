"""0x51CC00 CGameObject84D624::Render(CGameArea*, CVidMode*, int)

exe: renders the object's particle list through the area's CInfinity FX
pipeline: tile-visibility early-out (inline idivs, divisors [0x84edd6]/
[0x84edd7] both 32 straight from its .data), rView = viewport shifted by
nCurrentX/Y, IntersectRect (IAT 0x8474d0) against m_rBounding, rFX ctor
(SetRect IAT 0x8474cc) + FXPrep, FXLock gate, per-particle
ApplyFadeAmount/ApplyBrightnessContrast + FXRender, then
FXRenderClippingPolys / FXUnlock / FXBltFrom. ours: same pipeline. Known
fix: ours stored ApplyFadeAmount's result to pParticle->m_rgbColor
(0x597fd9) before the bright call; the exe keeps it in eax and makes a
single store mov [edi+6],eax at 0x51cdb7 -- fixed in
src/CGameObject84D624.cpp (intermediate kept in a local, the rgbFaded
one since the second fix below). Second fix (task 263, found by
reading, then made visible): the exe
saves the ORIGINAL colour before the fade call (mov [esp+0x10],ecx at
0x51cd85) and restores THAT after FXRender (mov eax,[esp+0x10] at
0x51cdd8 + mov [edi+6],eax at 0x51cddc); ours restored the clobbered
local (the fade result) instead, compounding the per-frame fade tint
into the stored colour. The landed sets could not see it: the particle
blocks were plain blk_alloc, and final_state replays only
this/arg/heap -- writes to BLK_LO blocks are the dropped 'other'
region, so the part+6 restore read as EQUAL(state). The part blocks
are now preseed_heap (compared heap region; both sides bump from the
same base so addresses stay identical) and s01/s05/s06 reproduced the
DIFF (orig restores C0, ours FADE_RET) until the src fix; s07
(empty list) adds the exe's empty-list skip je 0x51cde5 / ours'
never-entered while, neither previously reached.

Fixture notes (waivers):
- exe inlines the PointToTile math (x/32 + (y/32)*width as int16,
  divisors 32/32); ours calls CVisibilityMap::PointToTile (ILT 0x4180ac
  -> 0x84ad10, reads the width word at vis+6 -- exe reads area+0x866
  with vis at 0x860, same signed div-by-32 math verified) -- ours-only
  stub whose ret is the same int16 the exe computes, inline_ok.
- ours inlines user32 SetRect/IntersectRect (rFX ctor stores + cmov/jle
  intersection) vs the exe's IAT calls -- exe-only IAT stubs,
  inline_ok. The IntersectRect ret stays geometry-consistent per set:
  s03 uses genuinely disjoint rects so ours' inline empty-test exits at
  the same point the exe's ret 0 exits.
- stack CRect/CPoint locals (rView, rFX, CPoint temporaries) live at
  per-side stack addresses: those pointer slots are masked to 0; the
  geometry still compares for real everywhere both sides read the same
  fixture memory (m_rBounding, m_pos, values pushed by value).
- receivers are identical absolute offsets on both sides (live-checked:
  m_cInfinity 0x4cc, CInfinity::pVidMode 0x1c -> area+0x4e8,
  m_visibility 0x860; exe viewport 0x514/0x518/0x51c/0x520, nCurrentX/Y
  0x55c/0x560 = inf+0x48..0x54/0x90/0x94) and compare unmasked.
- FXPREP flag and CParticle::DOTS are read from each image's own .data
  (exe [0x851938]=0x100 -> dwFlags 0x101 vs ours' FXPREP_CLEARFILL
  static at its own address; DOTS exe [0x85eb62]=1 vs ours 0xc639cc) --
  no planting, an honest compare of the compiled constants.
- chitin chain seeded both sides: g_pChitin -> +0x3c4 engine -> +4
  vmode (the fade/bright receiver walk, exe 0x51cd60..0x51cd95).
- pVidMode arg 2 is passed the fixture vmode block on both sides (exe
  stores it into a local, never dereferences; ours ignores it).

MEASURED (oracle emu, 2026-12-20): see docs/evidence/51CC00.md.
"""

import struct

CASE = {
    'name': 'CGameObject84D624::Render',
    'short': 'CGameObject84D624::Render FX pipeline',
    'exe': 0x51CC00,
    'ours': ('map',
             '?Render@CGameObject84D624@@UAEXPAVCGameArea@@PAVCVidMode@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84D624',
    'this_size': 0xD0,
    'members': ('m_objectType', 'm_pos', 'm_posZ', 'm_pArea',
                'm_posVertList', 'm_listType', 'm_id', 'm_pVidMode',
                'm_particleList', 'm_rgbColors', 'm_nFadeHeights',
                'm_rBounding', 'm_wType', 'm_nPuff', 'm_nPuffs',
                'm_ptSource', 'm_nGravity'),
    'field_mapped': True,
    'extra': {
        'vis_orig': 0x553C00,
        'vis_ours': ('map', '?IsTileVisible@CVisibilityMap@@QAEEH@Z'),
        'ptt_ours': ('map', '?PointToTile@CVisibilityMap@@QAEFABVCPoint@@@Z'),
        'fxprep_orig': 0x5CE130,
        'fxprep_ours': ('map',
                        '?FXPrep@CInfinity@@QAEHAAVCRect@@IHABVCPoint@@1@Z'),
        'fxlock_orig': 0x5CE1F0,
        'fxlock_ours': ('map', '?FXLock@CInfinity@@QAEHAAVCRect@@I@Z'),
        'fxrend_orig': 0x79D220,
        'fxrend_ours': ('map',
                        '?FXRender@CVidInf@@QAEHPAVCParticle@@ABVCRect@@GG@Z'),
        'fade_orig': 0x795FB0,
        'fade_ours': ('map', '?ApplyFadeAmount@CVidMode@@QAEII@Z'),
        'bright_orig': 0x795E00,
        'bright_ours': ('map',
                        '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'fxrcp_orig': 0x5CE350,
        'fxrcp_ours': ('map', '?FXRenderClippingPolys@CInfinity@@'
                              'QAEHHHHABVCPoint@@ABVCRect@@EI@Z'),
        'fxunlock_orig': 0x5CE930,
        'fxunlock_ours': ('map',
                          '?FXUnlock@CInfinity@@QAEHIPBVCRect@@ABVCPoint@@@Z'),
        'fxblt_orig': 0x5CE0A0,
        'fxblt_ours': ('map', '?FXBltFrom@CInfinity@@QAEHHAAVCRect@@HHHHI@Z'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sec_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

FADE_RET = 0x00123456
BRIGHT_RET = 0x00ABCDEF


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]

    # block order must match across sides: addresses are shared so
    # pointer args and receiver tokens compare equal
    area = blk_alloc(0x900)
    chitin = blk_alloc(0x400)
    engine = blk_alloc(0x10)
    vmode = blk_alloc(0x10)
    cell_pa = blk_alloc(4)
    cell_vm = blk_alloc(4)
    cell_a3 = blk_alloc(4)
    this = blk_alloc(CASE['this_size'])

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_inf, off_vis = 0x4CC, 0x860   # lea esi,[ebx+0x4cc] / [eax+0x860]
        off_pv = 0x1C                     # mov ecx,[esi+0x1c]
        off_vp = (0x48, 0x4C, 0x50, 0x54)  # [ebx+0x514/518/51c/520]
        off_ncx, off_ncy = 0x90, 0x94     # [ebx+0x55c] / [ebx+0x560]
    else:
        off_inf = layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity',))
        off_vis = layout.nested_offset(pdb, 'CGameArea', ('m_visibility',))
        off_pv = layout.nested_offset(pdb, 'CInfinity', ('pVidMode',))
        off_vp = tuple(
            layout.nested_offset(pdb, 'CInfinity', ('rViewPort', k))
            for k in ('left', 'top', 'right', 'bottom'))
        off_ncx = layout.nested_offset(pdb, 'CInfinity', ('nCurrentX',))
        off_ncy = layout.nested_offset(pdb, 'CInfinity', ('nCurrentY',))

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pArea', cell_pa, 4, 'val'),
                 ('pVidMode', cell_vm, 4, 'val'),
                 ('a3', cell_a3, 4, 'val')])
    m.set_arg('pArea', 0, pack('<I', area))
    m.set_arg('pVidMode', 0, pack('<I', vmode))
    m.set_arg('a3', 0, pack('<I', inp['a3']))

    # chitin chain for the fade/bright receiver walk
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, pack('<I', engine))
    m.uc.mem_write(engine + 4, pack('<I', vmode))

    # area fields (absolute, identical offsets both sides -- live-checked)
    m.uc.mem_write(area + off_inf + off_pv, pack('<I', vmode))
    for d, v in zip(off_vp, inp['vp']):
        m.uc.mem_write(area + off_inf + d, pack('<i', v))
    m.uc.mem_write(area + off_inf + off_ncx, pack('<i', inp['ncx']))
    m.uc.mem_write(area + off_inf + off_ncy, pack('<i', inp['ncy']))
    # width word: exe [ebx+0x866] with vis at 0x860; ours' PointToTile
    # reads it at vis+6 -- the +6 is the exe's own displacement
    m.uc.mem_write(area + off_vis + 6, pack('<h', inp['width']))

    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_pos'], pack('<ii', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], pack('<i', inp['pz']))
    m.set_this(off['m_rBounding'], pack('<iiii', *inp['bound']))
    m.set_this(off['m_wType'], pack('<H', inp['wtype']))

    # particle list: 0xC nodes (pNext+0, pPrev+4, data+8), head list+4,
    # tail +8, count +0xC (exe walks [this+0x76] = list+4); colours at
    # part+6, exe's own displacement.  The part blocks are preseed_heap
    # (compared heap region): the post-FXRender colour restore writes
    # part+6 on both sides and that write must be visible to the
    # compare -- plain blk_alloc blocks are the dropped 'other' region.
    parts = [m.preseed_heap(0x30, b'\0' * 6 + pack('<I', p['color'])
                            + b'\0' * 0x26, 0)
             for p in inp['parts']]
    nodes = [blk_alloc(0xC) for _ in inp['parts']]
    for i, (node, part, p) in enumerate(zip(nodes, parts, inp['parts'])):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, pack('<III', nxt, prv, part))
    lst = off['m_particleList']
    if nodes:
        m.set_this(lst + 4, pack('<I', nodes[0]))
        m.set_this(lst + 8, pack('<I', nodes[-1]))
    m.set_this(lst + 0xC, pack('<I', len(nodes)))

    # the tile the exe's inline math produces (int16 of
    # (y/32)*width + x/32, divisors 32/32 from its .data)
    tile = ((inp['py'] // 32) * inp['width'] + inp['px'] // 32) & 0xFFFF
    if tile >= 0x8000:
        tile -= 0x10000

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # vis receiver + tile compare for real; ret drives the early-out
    # (s02 flips it to 0)
    stub('CVisibilityMap::IsTileVisible', addrs['vis_' + side], 'thiscall',
         1, 4, rets=[inp['vis_ret']], default={'ret': inp['vis_ret']})

    if side == 'ours':
        # exe inlines the same math; ours calls PointToTile (one-sided)
        stub('CVisibilityMap::PointToTile', addrs['ptt_ours'], 'thiscall',
             1, 4, inline_ok=True, rets=[tile], default={'ret': tile})
        stub('@__security_check_cookie@4', addrs['sec_ours'], 'cdecl',
             0, 0, inline_ok=True, keep_eax=True, default={'ret': 0})
    else:
        # ours inlines both user32 calls (rFX ctor + cmov intersection);
        # dst/src1 are per-side stack pointers (masked), src2 is
        # &m_rBounding at this+0xa6 on both sides (compared)
        m.add_stub({'name': 'user32!IntersectRect', 'kind': 'iat',
                    'addr': 0x8474D0, 'conv': 'stdcall', 'nargs': 3,
                    'pop': 12, 'inline_ok': True,
                    'arg_masks': [0, 0, None],
                    'rets': [inp['isect_ret']],
                    'default': {'ret': inp['isect_ret']}})
        m.add_stub({'name': 'user32!SetRect', 'kind': 'iat',
                    'addr': 0x8474CC, 'conv': 'stdcall', 'nargs': 5,
                    'pop': 20, 'inline_ok': True,
                    'arg_masks': [0, None, None, None, None],
                    'default': {'ret': 1}})

    # FXPrep(rFX, dwFlags, -1, pt, pt): flags/-1 compare for real (the
    # flag word is read from each image's own .data, |1 on both)
    stub('CInfinity::FXPrep', addrs['fxprep_' + side], 'thiscall',
         5, 20, arg_masks=[None, 0, None, None, 0, 0], default={'ret': 0})
    # FXLock(rFX, dwFlags): ret gates the loop (s04 flips it to 0)
    stub('CInfinity::FXLock', addrs['fxlock_' + side], 'thiscall',
         2, 8, arg_masks=[None, 0, None], rets=[inp['lock_ret']],
         default={'ret': inp['lock_ret']})
    # FXRender(particle, m_rBounding, DOTS, 5): everything compares --
    # particle and rect pointers are shared fixture addresses, DOTS is
    # loaded from each image's own .data word
    stub('CVidInf::FXRender', addrs['fxrend_' + side], 'thiscall',
         4, 16, default={'ret': 0})
    # fade/bright: receiver is the chitin chain, colour value compares;
    # fixed colours prove which call fed which store
    stub('CVidMode::ApplyFadeAmount', addrs['fade_' + side], 'thiscall',
         1, 4, default={'ret': FADE_RET})
    stub('CVidMode::ApplyBrightnessContrast', addrs['bright_' + side],
         'thiscall', 1, 4, default={'ret': BRIGHT_RET})
    # FXRenderClippingPolys(x, y, 0, CPoint(0,0), m_rBounding, FALSE, flags)
    stub('CInfinity::FXRenderClippingPolys', addrs['fxrcp_' + side],
         'thiscall', 7, 28,
         arg_masks=[None, None, None, None, 0, None, None, None],
         default={'ret': 0})
    # FXUnlock(rFX, dwFlags, 0)
    stub('CInfinity::FXUnlock', addrs['fxunlock_' + side], 'thiscall',
         3, 12, arg_masks=[None, 0, None, None], default={'ret': 0})
    # FXBltFrom(a3, rFX, ptBlit.x, ptBlit.y, 0, 0, dwFlags): a3 is the
    # raw arg, x/y exercise the m_wType blit arms for real
    stub('CInfinity::FXBltFrom', addrs['fxblt_' + side], 'thiscall',
         7, 28, arg_masks=[None, None, 0, None, None, None, None, None],
         default={'ret': 0})
    return m


COLORS = (0x336699, 0x224466)


def _s(name, n_parts=1, wtype=1, vis_ret=1, isect_ret=1, lock_ret=1,
       bound=(10, 20, 110, 120)):
    return dict(name=name, wtype=wtype, vis_ret=vis_ret,
                isect_ret=isect_ret, lock_ret=lock_ret, bound=bound,
                px=0x123, py=0x234, pz=5,
                vp=(40, 30, 280, 200), ncx=100, ncy=80, width=32,
                a3=0x007F0000,
                parts=[{'color': COLORS[i % len(COLORS)]}
                       for i in range(n_parts)])


SETS = {
    # full path: visible tile, overlapping rects, FXLock ok, plain blit
    # arm, two particles through fade/bright/FXRender
    's01-full-2parts': _s('full', n_parts=2),
    # flip IsTileVisible ret to 0: early-out before IntersectRect on
    # both sides (same fixture geometry as s01)
    's02-tile-hidden': _s('hidden', vis_ret=0),
    # flip IntersectRect with genuinely disjoint rects (rView
    # 100,80..340,250 vs bound 400,400..450,450): exe stub ret 0 and
    # ours' inline empty-test both exit before SetRect/FXPrep
    's03-rect-disjoint': _s('disjoint', bound=(400, 400, 450, 450),
                            isect_ret=0),
    # flip FXLock ret to 0: exit after FXPrep + blit-point math, before
    # the particle loop
    's04-fxlock-fail': _s('lockfail', lock_ret=0),
    # shower arm: blit y -= 8
    's05-shower': _s('shower', wtype=2),
    # explosion arm: blit y -= 50
    's06-explosion': _s('explosion', wtype=4),
    # zero particles: exe's empty-list skip (je 0x51cde5), ours' while
    # never entered; the FX tail still runs after the skipped loop
    's07-empty-list': _s('empty', n_parts=0),
}
