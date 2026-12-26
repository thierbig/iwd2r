"""Case 0x795230 CVideo::CleanUp.

exe (iwd2.exe 0x795230, __thiscall, void): non-3d teardown of the DirectDraw
objects, in fixed order, each guarded by its own NULL test:
  - 3d early-out: cmp dword [esi+0x132] (m_bIs3dAccelerated); nonzero ->
    call 0x7BBA50 CleanUp3d (0x79523E) and return -- all four ddraw members
    stay UNTOUCHED.
  - [esi+0x15E] m_pCurrentVidMode: push 0; vcall [eax+0x6C]
    CVidMode::DeactivateVideoMode(0); member = 0 (0x795246-54).
  - [esi+0x14A] m_pDirectDrawClipper: vcall Release; member = 0
    (0x79525C-6C).
  - [esi+0x146] m_pDirectDraw2: NULL-check (0x795272); if non-null AND
    g_pChitin [0x8CF6D8] byte +0xE1 (m_bFullscreen) != 0 -> vcall
    RestoreDisplayMode (0x795282); then unconditional vcall Release +
    member = 0 (0x79528D-9C). Windowed mode releases WITHOUT restoring.
  - [esi+0x142] m_pDirectDraw: vcall Release; member = 0 (0x7952A2-B2).
  - bare ret; stack balanced by the two pushes.

ours (CVideo::CleanUp, src/CVideo.cpp:167): same arms in the same order with
the same gates (CleanUp3d early-out; DeactivateVideoMode(0); clipper Release;
dd2 gated on g_pChitin->m_bFullscreen -> RestoreDisplayMode then Release; dd
Release; each member nulled). Documented delta (fixture-shaped, not
semantic): the exe's ddraw interfaces are COM (stdcall, this pushed on the
stack, clipper Release at vtable +8, IDirectDraw2::RestoreDisplayMode at
+0x4C) while ours' platform/ddraw_shim.h deliberately declares "plain C++
classes with virtual methods, not COM objects" (thiscall, this in ecx;
IDirectDrawClipper::Release at +4; RestoreDisplayMode at +0x18 --
IDirectDraw2 is a typedef of ours' IDirectDraw; Release still +8). Each side
calls its own class's correct method through its own vtable: same methods,
same gates, same final memory. The fixture therefore seeds a PER-SIDE
synthetic vtable for each ddraw object at that side's own slots, with the
same stub names on both sides.

Stubs: each synthetic vtable slot points AT its own stub trampoline (a code
hook fires only where execution lands). DeactivateVideoMode has the same
shape on both sides (this in ecx, arg 0 pushed) -> one thiscall stub.
CleanUp3d is stubbed at its real entries (exe 0x7BBA50 direct call; ours
tail jmp through the ILT to the same entry).
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CVideo::CleanUp',
    'short': 'CVideo::CleanUp',
    'exe': 0x795230,
    'ours': 'CVideo::CleanUp',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_bIs3dAccelerated', 'm_pDirectDraw', 'm_pDirectDraw2',
                'm_pDirectDrawClipper', 'm_pCurrentVidMode'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cleanup3d': 0x7BBA50,
        'cleanup3d_ours': ('map', '?CleanUp3d@CVideo@@QAEXXZ'),
    },
}

SETS = {
    '3d-earlyout': dict(vid3d=1, fs=1, pvm=1, clipper=1, dd2=1, dd=1),
    'all-fs': dict(vid3d=0, fs=1, pvm=1, clipper=1, dd2=1, dd=1),
    'all-windowed': dict(vid3d=0, fs=0, pvm=1, clipper=1, dd2=1, dd=1),
    'pvm-only': dict(vid3d=0, fs=0, pvm=1, clipper=0, dd2=0, dd=0),
    'clipper-only': dict(vid3d=0, fs=0, pvm=0, clipper=1, dd2=0, dd=0),
    'dd2-fs': dict(vid3d=0, fs=1, pvm=0, clipper=0, dd2=1, dd=0),
    'dd2-windowed': dict(vid3d=0, fs=0, pvm=0, clipper=0, dd2=1, dd=0),
    'dd-only': dict(vid3d=0, fs=0, pvm=0, clipper=0, dd2=0, dd=1),
    'none': dict(vid3d=0, fs=0, pvm=0, clipper=0, dd2=0, dd=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(0x400)
    gch = blk_alloc(0x100)   # chitin object (g_pChitin pointee)
    # per-side ddraw objects + their vtables (slot layouts differ, see above)
    pvm = blk_alloc(0x40)
    pvt = blk_alloc(0x100)
    clip = blk_alloc(0x40)
    clipvt = blk_alloc(0x40)
    dd2 = blk_alloc(0x40)
    dd2vt = blk_alloc(0x100)
    dd = blk_alloc(0x40)
    ddvt = blk_alloc(0x40)

    if side == 'orig':
        o = {
            'vid3d': 0x132, 'pvm': 0x15E, 'dd': 0x142, 'dd2': 0x146,
            'clip': 0x14A, 'fs': 0xE1,
            # exe COM stdcall vtable slots
            'pvm_deact': 0x6C, 'clip_rel': 0x8, 'dd2_rdm': 0x4C,
            'dd2_rel': 0x8, 'dd_rel': 0x8,
        }
    else:
        import layout
        o = {
            'vid3d': layout.nested_offset(pdb, 'CVideo', ('m_bIs3dAccelerated',)),
            'pvm': layout.nested_offset(pdb, 'CVideo', ('m_pCurrentVidMode',)),
            'dd': layout.nested_offset(pdb, 'CVideo', ('m_pDirectDraw',)),
            'dd2': layout.nested_offset(pdb, 'CVideo', ('m_pDirectDraw2',)),
            'clip': layout.nested_offset(pdb, 'CVideo', ('m_pDirectDrawClipper',)),
            'fs': layout.nested_offset(pdb, 'CChitin', ('m_bFullscreen',)),
            # ours' shim vtable slots (platform/ddraw_shim.h)
            'pvm_deact': 0x6C, 'clip_rel': 0x4, 'dd2_rdm': 0x18,
            'dd2_rel': 0x8, 'dd_rel': 0x8,
        }

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    w = lambda off, data: m.uc.mem_write(this + off, data)

    w(o['vid3d'], pack('<I', inp['vid3d']))
    w(o['pvm'], pack('<I', pvm if inp['pvm'] else 0))
    w(o['clip'], pack('<I', clip if inp['clipper'] else 0))
    w(o['dd2'], pack('<I', dd2 if inp['dd2'] else 0))
    w(o['dd'], pack('<I', dd if inp['dd'] else 0))
    m.uc.mem_write(a('gchitin'), pack('<I', gch))
    m.uc.mem_write(gch + o['fs'], pack('<B', inp['fs']))
    m.uc.mem_write(pvm, pack('<I', pvt))
    m.uc.mem_write(clip, pack('<I', clipvt))
    m.uc.mem_write(dd2, pack('<I', dd2vt))
    m.uc.mem_write(dd, pack('<I', ddvt))
    # vtable slots must point AT the stub trampolines (a code hook fires only
    # where execution actually lands)
    m.uc.mem_write(pvt + o['pvm_deact'], pack('<I', pvt + o['pvm_deact']))
    m.uc.mem_write(clipvt + o['clip_rel'], pack('<I', clipvt + o['clip_rel']))
    m.uc.mem_write(dd2vt + o['dd2_rdm'], pack('<I', dd2vt + o['dd2_rdm']))
    m.uc.mem_write(dd2vt + o['dd2_rel'], pack('<I', dd2vt + o['dd2_rel']))
    m.uc.mem_write(ddvt + o['dd_rel'], pack('<I', ddvt + o['dd_rel']))

    # exe: COM stdcall -- this pushed on the stack (ecx holds the vtable), so
    # the stub is cdecl with the pushed this as arg 0. ours: thiscall -- this
    # in ecx, no stack args. Both record [this].
    m.add_stub({'name': 'IDirectDrawClipper::Release', 'kind': 'code',
                'addr': clipvt + o['clip_rel'],
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'rets': [1]})
    m.add_stub({'name': 'IDirectDraw2::RestoreDisplayMode', 'kind': 'code',
                'addr': dd2vt + o['dd2_rdm'],
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'rets': [0]})
    m.add_stub({'name': 'IDirectDraw2::Release', 'kind': 'code',
                'addr': dd2vt + o['dd2_rel'],
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'rets': [1]})
    m.add_stub({'name': 'IDirectDraw::Release', 'kind': 'code',
                'addr': ddvt + o['dd_rel'],
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'rets': [1]})
    # DeactivateVideoMode: same shape both sides (this in ecx, arg pushed)
    m.add_stub({'name': 'CVidMode::DeactivateVideoMode', 'kind': 'code',
                'addr': pvt + o['pvm_deact'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'rets': []})
    m.add_stub({'name': 'CVideo::CleanUp3d', 'kind': 'code', 'addr': a('cleanup3d'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'rets': []})
    return m
