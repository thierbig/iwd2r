"""0x79C720 CVidInf::GetSurfacePitch.

Differential checks for the locked-surface pitch getter (thiscall, no
args, returns DWORD).  exe shape (0x79c720-0x79c76b):

  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated clear
    -> 0x79c758: m_SurfaceDesc.lpSurface ([this+0x118]) non-NULL
    -> return m_SurfaceDesc.lPitch ([this+0x104]) @0x79c762; NULL
    -> xor eax,eax (0) @0x79c769.
  * 3d set: [chitin+0x924] (CVideo tex-image-data mode flag) non-zero
    -> return CVidTile::BYTES_PER_TEXEL << 9 (mov eax,[0x85e838]; shl
    eax,9 @0x79c739-73e); zero -> return BPT * (right-left) over
    m_rLockedRect ([this+0x168]-[this+0x160], imul [0x85e838]
    @0x79c742-750) -- Width() inlined on the exe side.

ours (src/CVidInf.cpp GetSurfacePitch) expresses the same four exits.
The exe reads the BPT const through its global 0x85e838 on every 3d
path; ours defines `const INT CVidTile::BYTES_PER_TEXEL = 4`
(src/CVidImage.cpp:13), and the image lane carries exe 0x85e838 vs the
ours-side symbol so the global itself stays under comparison.  The
bpt=2 preset set is the fold probe: if MSVC folded the const into a
literal 4 in ours, s5 returns 0x400 on the exe and 0x800 on ours and
the run must DIFF (disclose, do not mask).

5 sets: locked (lPitch), unlocked (0), 3d tex-mode (BPT<<9), 3d rect
mode (BPT*width over a seeded m_rLockedRect), and the bpt=2 tex-mode
fold probe.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::GetSurfacePitch',
    'short': 'surface pitch: lPitch / 0 / BPT<<9 / BPT*width',
    'exe': 0x79C720,
    'ours': 'CVidInf::GetSurfacePitch',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'image': [
        {'name': 'bytesPerTexel', 'orig': 0x85E838,
         'ours': ('map', '?BYTES_PER_TEXEL@CVidTile@@2HB'), 'size': 4},
    ],
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bpt_orig': 0x85E838,
        'bpt_ours': ('map', '?BYTES_PER_TEXEL@CVidTile@@2HB'),
    },
    'returns': 'u32',
}

FAKELP = 0x51510010

# fixture keys: d3d (chitin 3d flag), tex (CVideo tex-mode flag),
# lp (m_SurfaceDesc.lpSurface), pitch (m_SurfaceDesc.lPitch),
# l/r (m_rLockedRect left/right), bpt (BYTES_PER_TEXEL preset).
SETS = {
    's1_locked':          dict(lp=FAKELP, pitch=0x2D0),
    's2_unlocked':        dict(lp=0),
    's3_3d_texmode':      dict(d3d=1, tex=1, bpt=4),
    's4_3d_rectmode':     dict(d3d=1, tex=0, l=0x20, r=0x40, bpt=4),
    's5_3d_texmode_bpt2': dict(d3d=1, tex=1, bpt=2),
}


def _nested(pdb, path):
    # m_SurfaceDesc / m_rLockedRect / pSurfaces live on CVidMode
    # (primary base at 0), so the fallback resolves the same absolute
    # offset through the base record.
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    # CChitin stand-in: +0x91c m_bIs3dAccelerated, +0x924 CVideo
    # tex-mode flag; g_pChitin points here.
    chitin = blk_alloc(0x1000)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    if side == 'orig':
        o = {'d3d': 0x91C, 'tex': 0x924, 'lpsurface': 0x118,
             'lpitch': 0x104, 'rleft': 0x160, 'rright': 0x168}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'tex': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'field_13A')),
            'lpsurface': _nested(pdb, ('m_SurfaceDesc', 'lpSurface')),
            'lpitch': _nested(pdb, ('m_SurfaceDesc', 'lPitch')),
            'rleft': _nested(pdb, ('m_rLockedRect', 'left')),
            'rright': _nested(pdb, ('m_rLockedRect', 'right')),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(chitin + o['tex'], pack('<I', inp.get('tex', 0)))

    m.uc.mem_write(vm + o['lpsurface'], pack('<I', inp.get('lp', 0)))
    m.uc.mem_write(vm + o['lpitch'], pack('<I', inp.get('pitch', 0)))

    # seed left and right separately (each from its own resolved
    # offset; top/bottom stay zero between them).
    m.uc.mem_write(vm + o['rleft'], pack('<I', inp.get('l', 0)))
    m.uc.mem_write(vm + o['rright'], pack('<I', inp.get('r', 0)))

    # BYTES_PER_TEXEL preset on both sides (image lane mirrors it); the
    # default (unset) compares the two binaries' initialized value.
    if inp.get('bpt'):
        m.uc.mem_write(addrs['bpt_' + side], pack('<I', inp['bpt']))
    return m
