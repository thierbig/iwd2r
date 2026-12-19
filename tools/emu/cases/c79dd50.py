"""0x79DD50 CVidInf::BKLock.

Differential check for the backbuffer lock (thiscall, CRect& rBack
@S+4, returns BOOL).  exe shape (0x79dd50-0x79ddd2):

  * *rBack (4 dwords) -> [this+0x160] m_rLockedRect @0x79dd58-0x79dd73
    -- BEFORE the 3d test, so the copy happens on every arm.
  * g_pChitin (0x8cf6d8) -> [chitin+0x91c] m_bIs3dAccelerated set
    -> return TRUE @0x79dd8d (no dwSize write, no LockSurface call).
  * clear path: [this+0x118] lpSurface NON-NULL -> UTIL_ASSERT push 0
    / 0x8ba5e8 / 0x8ba324 / 0x20e9 (line 8425, ChVideo.cpp) + call
    CUtil::UtilAssert 0x780c00 @0x79ddab (je 0x79ddb3 skips it when
    lpSurface == NULL -- the assert guards "backbuffer not already
    locked").
  * [this+0xf4] m_SurfaceDesc.dwSize = 0x6c @0x79ddbf (written before
    the call), then thiscall CVidMode::LockSurface(0, &m_SurfaceDesc,
    rBack) 0x799fa0 @0x79ddc5.
  * tail: neg/sbb/neg BOOL-ize LockSurface's return; ret 4.

ours (src/CVidInf.cpp BKLock): identical order (copy -> 3d -> assert
"lpSurface == NULL" -- same polarity, fires iff lpSurface != NULL ->
dwSize = sizeof(DDSURFACEDESC) == 0x6c -> !!LockSurface(0,
&m_SurfaceDesc, rBack)).

Assert arm IS driven, per the same-class c799fa0 'assert-fire'
pattern: UtilAssert stubbed noreturn on BOTH sides, arg_masks
[0,0,0,None] mask the per-side line/file/cond literals (0x20e9 vs
ours) and keep the NULL text arg exact -- both sides terminate AT the
call with equal masked args (machine.py fix-3 EQUAL).

Stub plan: LockSurface 0x799FA0 /
?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@ABVCRect@@@Z (the real
callees -- LockSurface's own body is covered by c799fa0's case), UtilAssert noreturn both sides, g_pChitin.  CVidInf fields
m_SurfaceDesc (0xf4, static_assert-pinned) / m_rLockedRect (0x160)
from layout on ours, listing-pinned on the exe; chitin
m_bIs3dAccelerated 0x91C on the exe, nested cVideo.m_bIs3dAccelerated
on ours.  rBack seeded with four distinct dwords so the copy reads
honest values on both sides.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::BKLock',
    'short': 'c79dd50',
    'exe': 0x79DD50,
    'ours': 'CVidInf::BKLock',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ls_orig': 0x799FA0,
        'ls_ours': ('map',
                    '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@'
                    'ABVCRect@@@Z'),
        'ua_orig': 0x780C00,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

FAKELP = 0x51510010

# fixture keys: d3d (chitin 3d flag), lp (m_SurfaceDesc.lpSurface --
# NON-NULL fires the assert), rets (LockSurface return sequence,
# terminal value decided).
SETS = {
    # normal: assert skipped (lpSurface NULL), dwSize=0x6c, one
    # LockSurface(0,&desc,&rBack) -> DD_OK -> TRUE.
    'lock-ok':    dict(d3d=0, lp=0, rets=(0,)),
    # LockSurface returns DDERR -> FALSE.  Same call/write stream.
    'lock-fail':  dict(d3d=0, lp=0, rets=(0x887601C2,)),
    # 3d arm: TRUE right after the m_rLockedRect copy -- no dwSize
    # write, no call (assert never reached even with lpSurface set).
    'threed':     dict(d3d=1, lp=FAKELP, rets=(0,)),
    # lpSurface non-NULL: both sides terminate AT the UtilAssert call
    # (noreturn stubs, masked args -> EQUAL per fix 3; see docstring).
    'assert-fire': dict(d3d=0, lp=FAKELP, rets=(0,)),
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
    chitin = blk_alloc(0x1000)
    rect = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('rBack', rect, 4, 'ref')])     # const CRect&
    for k, v in ((0x00, 0x10), (0x04, 0x20), (0x08, 0x30), (0x0C, 0x40)):
        m.uc.mem_write(rect + k, pack('<I', v))

    if side == 'orig':
        o = {'d3d': 0x91C, 'lpsurface': 0x118, 'desc': 0xF4,
             'locked': 0x160}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
            'lpsurface': _nested(pdb, ('m_SurfaceDesc', 'lpSurface')),
            'desc': layout.our_offsets(pdb, 'CVidInf')['m_SurfaceDesc'][0],
            'locked': layout.our_offsets(
                pdb, 'CVidInf')['m_rLockedRect'][0],
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(vm + o['lpsurface'], pack('<I', inp.get('lp', 0)))

    # LockSurface: thiscall 3 stack args (nIndex, &m_SurfaceDesc,
    # &rBack), callee pops 0xC (exe ret 0xC); 'rets' drives the
    # sequence, terminal value decides the BOOL.
    m.add_stub({
        'name': 'CVidMode::LockSurface', 'kind': 'func',
        'addr': addrs['ls_' + side], 'conv': 'thiscall', 'nargs': 3,
        'pop': 0xC, 'arg_masks': [None, None, None],
        'rets': list(inp['rets']),
        'default': {'ret': 0},
    })
    # UtilAssert: noreturn on BOTH sides; per-side literals masked.
    m.add_stub({
        'name': 'CUtil::UtilAssert', 'kind': 'func',
        'addr': addrs['ua_' + side], 'conv': 'cdecl', 'nargs': 4,
        'pop': 0, 'arg_masks': [0, 0, 0, None], 'noreturn': True,
    })
    return m
