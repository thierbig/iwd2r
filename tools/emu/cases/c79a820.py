"""0x79A820 CVidMode::UnLockSurface(UINT nIndex, LPVOID lpSurfaceData)
-- differential emu case.

thiscall, 2 stack args (ret 8), returns BOOL.  Exe body (annotate
0x79a820-0x79a859): nIndex >= [this+0x9c] (m_nSurfaces) -> FALSE
(0x79a830); pSurfaces = [this+0xa0], pSurface = [pSurfaces + 4*nIndex]
NULL -> FALSE (0x79a840); else virtual Unlock: push lpv, push pSurface,
call [vtbl+0x80] (0x79a84b), then neg/sbb/inc turns DD_OK (0) into 1
and anything else into 0.  Ours src/CVidMode.cpp:2343 is the same
shape (`Unlock(lpv) == DD_OK`).

Stub plan: the COM surface is a planted object with a fake vtable --
every slot points at one synthetic STUB_PAGE target (c4679e0/c7aead0
pattern) so either side's slot arithmetic lands on the same stub.  The
Unlock stub is 'stdcall' 2 args pop 8 on BOTH sides (exe pushes
this+lpv for COM calls; ours compiles the same stdcall COM idiom);
its ret is the DD return code under test.  m_nSurfaces/pSurfaces come
from CASE['members'] (exe 0x9c/0xa0, ours live).

Sets cover: index-out-of-range (>= m_nSurfaces), the last legal index,
NULL pSurfaces entry (FALSE without any vtable call), Unlock == DD_OK
(TRUE), and Unlock != DD_OK (FALSE) -- plus a SURFACELOST-style code.
"""

import struct

CASE = {
    'name': 'CVidMode::UnLockSurface',
    'short': 'VidMode::UnLockSurface',
    'exe': 0x79A820,
    'ours': 'CVidMode::UnLockSurface',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xF4,
    'members': ('m_nSurfaces', 'pSurfaces'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}

VTBL_STUB = 0x61000000 + 0x300   # STUB_PAGE + 0x300, exe vtable slots
VTBL_STUB_OURS = 0x61000000 + 0x340  # ours vtable slots (own hook addr)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    sarr = blk_alloc(0x20)
    surf = blk_alloc(0x10)
    vtblk = blk_alloc(0x100)
    ablk = blk_alloc(4)
    lblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nIndex', ablk, 4, 'val'),
                 ('lpSurfaceData', lblk, 4, 'val')])
    m.set_arg('nIndex', 0, struct.pack('<I', inp['idx']))
    m.set_arg('lpSurfaceData', 0, struct.pack('<I', 0x51515151))
    m.set_this(off['m_nSurfaces'], struct.pack('<I', inp['nsurf']))
    m.set_this(off['pSurfaces'], struct.pack('<I', sarr))
    for i in range(2):
        m.uc.mem_write(sarr + 4 * i, struct.pack('<I', surf))
    if inp.get('null0'):
        m.uc.mem_write(sarr, struct.pack('<I', 0))
    m.uc.mem_write(surf, struct.pack('<I', vtblk))
    # The interface call shapes differ per side (both fill covers the exe's
    # +0x80 slot and ours' +0xC slot):
    #   exe  0x79A849-0x79A84B: push lpv; push pSurface; call [edx+0x80]
    #        -- COM stdcall, callee pops 8.
    #   ours 0x844B7D-0x844B80: push [ebp+0xc]; call [eax+0xc] with the
    #        receiver still in ECX -- callee pops 4.
    if side == 'orig':
        hook = VTBL_STUB
        m.add_stub({'name': 'IDirectDrawSurface::Unlock', 'kind': 'code',
                    'addr': hook, 'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None, None],
                    'default': {'ret': inp['ddr']}})
    else:
        hook = VTBL_STUB_OURS
        m.add_stub({'name': 'IDirectDrawSurface::Unlock', 'kind': 'code',
                    'addr': hook, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, None],
                    'default': {'ret': inp['ddr']}})
    for i in range(0x100 // 4):
        m.uc.mem_write(vtblk + 4 * i, struct.pack('<I', hook))
    return m


SETS = {
    # out of range: nIndex == m_nSurfaces -> FALSE, no vtable call
    's1-oob-last':     dict(idx=2, nsurf=2, ddr=0),
    # way out of range
    's2-oob-big':      dict(idx=0xFFFFFF, nsurf=2, ddr=0),
    # last legal index, DD_OK -> TRUE
    's3-last-ok':      dict(idx=1, nsurf=2, ddr=0),
    # index 0, DD_OK -> TRUE
    's4-first-ok':     dict(idx=0, nsurf=2, ddr=0),
    # legal index but pSurfaces[0] NULL -> FALSE, no vtable call
    's5-null-entry':   dict(idx=0, nsurf=2, ddr=0, null0=True),
    # Unlock fails with SURFACELOST -> FALSE
    's6-lost':         dict(idx=1, nsurf=2, ddr=0x887601C2),
    # Unlock fails with a small nonzero code -> FALSE
    's7-small-code':   dict(idx=1, nsurf=2, ddr=1),
}
