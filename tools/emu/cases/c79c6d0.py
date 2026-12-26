"""0x79C6D0 CVidInf::GetLockedSurface.

Differential check for the locked-surface pointer getter (thiscall,
no args, returns void*).  exe shape (0x79c6d0-0x79c713):

  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated set
    -> return CVideo3d::texImageData (0x907b20) @0x79c6e2.
  * clear: m_SurfaceDesc.lpSurface ([this+0x118]) non-NULL -> return it
    @0x79c70c.
  * NULL -> UTIL_ASSERT fires: push 0 / 0x8ba54c / 0x8ba324 / 0x1ce6
    (line 7398, ChVideo.cpp) + call CUtil::UtilAssert 0x780c00
    @0x79c704.

UNDRIVEN ARM (both of them, per the c4022e0/c428ad0/c47a1c0
precedent):

  * 3d arm: returns each side's own CVideo3d::texImageData static
    (exe 0x907b20 vs ours' different address by construction) -- an
    uncomparable return, excluded and disclosed rather than stubbed
    around.
  * assert-miss arm (lpSurface == NULL): UtilAssert ENDS THE PROCESS
    (docs/evidence/780C00.md: "the function ends the process, so no
    case can run it"; ours' __declspec(noreturn) body is faithful and
    dead-ends at the call).  Any set reaching the call dies at it on
    both sides and measures nothing; the assert arguments themselves
    (line number, file string) are image-local literals that can never
    compare EQUAL across sides.  Keeping ours' noreturn is REQUIRED:
    making UtilAssert returnable is a divergence, NOT copied
    (c47a1c0).  The guarded path is still driven: s1 proves both
    sides return the live lpSurface when non-NULL, and an ours-side
    polarity inversion would trap at the assert and show as ERROR.

1 set: locked (returns the seeded lpSurface sentinel).
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::GetLockedSurface',
    'short': 'locked surface ptr: lpSurface return (3d/assert arms undriven)',
    'exe': 0x79C6D0,
    'ours': 'CVidInf::GetLockedSurface',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'ptr',
}

FAKELP = 0x51510010

# fixture keys: d3d (chitin 3d flag), lp (m_SurfaceDesc.lpSurface).
SETS = {
    's1_locked': dict(lp=FAKELP),
}


def _nested(pdb, path):
    # m_SurfaceDesc lives on CVidMode (primary base at 0).
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    # CChitin stand-in for +0x91c m_bIs3dAccelerated.
    chitin = blk_alloc(0x1000)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    if side == 'orig':
        o = {'d3d': 0x91C, 'lpsurface': 0x118}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'lpsurface': _nested(pdb, ('m_SurfaceDesc', 'lpSurface')),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(vm + o['lpsurface'], pack('<I', inp.get('lp', 0)))

    return m
