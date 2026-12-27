"""0x79BDF0 CVidInf::DeactivateVideoMode.

Differential check for the video-mode deactivate teardown (thiscall,
CVidMode* pNextVidMode @S+4, returns BOOL).  exe shape
(0x79bdf0-0x79b8b):

  * dword [g_pChitin+0x91c] cVideo.m_bIs3dAccelerated @0x79bdf8-0x79be04
    set -> tail-call DestroySurfaces3d(pNextVidMode) 0x7be210
    @0x79be09 (arg re-read from [esp+8]); the callee's return IS the
    function's return (`pop esi; ret 4` tail @0x79be0e).
  * pNextVidMode && virtual GetType() (arg vtable slot +0xe0,
    `call [edx+0xe0]` @0x79be18) == 0 -> early TRUE @0x79be20->0x79be85:
    NOTHING else runs (no SetClipper, no teardown).
  * byte [g_pChitin+0xe1] m_bFullscreen @0x79be27-0x79be2f CLEAR ->
    virtual SetClipper(NULL) (this vtable slot +0x60, push 0 /
    `call [edx+0x60]` @0x79be37); set -> skipped (jne 0x79be3a).
  * virtual DestroySurfaces() (slot +0x74, @0x79be3e), m_nSurfaces
    [this+0x9c] = 0 @0x79be47, free([this+0xa0] pSurfaces) via CRT
    free 0x7e9689 @0x79be56 guarded by the pointer itself (NULL ->
    0x79be68 skip, pointer zeroed @0x79be5e), then the same free for
    m_pVRamSurfaces [this+0x678] @0x79be73 (zeroed @0x79be7b).
    Return TRUE @0x79be85.

ours (src/CVidInf.cpp:473 DeactivateVideoMode): identical order and
polarity -- cVideo.m_bIs3dAccelerated -> DestroySurfaces3d,
pNextVidMode->GetType()==0 -> TRUE, !g_pChitin->m_bFullscreen ->
SetClipper(NULL), DestroySurfaces(), m_nSurfaces = 0, guarded
free(pSurfaces)/free(m_pVRamSurfaces) + NULL stores.  GetType (+0xe0,
src/CVidMode.h:157) and SetClipper/DestroySurfaces (+0x60/+0x74,
src/CVidMode.h:125/:130) dispatch virtually on BOTH sides, so the fake
vtables plant the same hooks and every neighbour slot is a tripwire.

Known compiler-traffic delta (documented, not fixed): the exe calls
DestroySurfaces3d DIRECTLY (`call 0x7be210` @0x79be09 -- VC6
devirtualized the CVidInf::DestroySurfaces3d override), ours keeps the
virtual dispatch (`mov eax,[esi]; call [eax+0x124]` @0x832a54-0x832a59
in ours' iwd2r.exe).  Both land in the same callee, so the fixture
stubs both sites under one name: 'code' kind on the exe body
0x7be210, 'func' kind on the ours-side fake-vtable hook, identical
recorded arg + 'r3d' knob.

Stub plan: DestroySurfaces3d thiscall 1 arg pop 4; GetType thiscall 0
args; SetClipper thiscall 1 arg (the pushed NULL, recorded exact);
DestroySurfaces thiscall 0 args; free -- exe kind 'code' on CRT free
0x7e9689, ours kind 'iat' on the ('import', 'free') slot (cdecl, pop
0, action 'free'); g_pChitin via ?g_pChitin@@3PAVCChitin@@A.  Exe
offsets 0x9c/0xa0/0x678/0xe1/0x91c listing-pinned; ours via
layout.our_offsets(CVidInf) + nested CChitin::m_bFullscreen and
CChitin::cVideo::m_bIs3dAccelerated.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::DeactivateVideoMode',
    'short': 'c79bdf0',
    'exe': 0x79BDF0,
    'ours': 'CVidInf::DeactivateVideoMode',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'free_ours': ('import', 'free'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

TRIPWIRE = 0x51510010  # every fake-vtable slot except the hooked ones

_HK_SETCLIP = 0x210    # this vtable slot +0x60 -> SetClipper(NULL)
_HK_DSTR = 0x220       # this vtable slot +0x74 -> DestroySurfaces
_HK_D3D = 0x230        # ours-side fake vtable slot +0x124 ->
                       # DestroySurfaces3d (exe stubs the direct call)
_HK_GT = 0x240         # arg vtable slot +0xe0 -> GetType

# fixture keys: d3d (chitin cVideo.m_bIs3dAccelerated dword), avm
# (pass a fake pNextVidMode), gt (GetType return), fs (chitin
# m_bFullscreen byte), ps/vr (allocate pSurfaces/m_pVRamSurfaces
# arrays), r3d (DestroySurfaces3d return).
SETS = {
    # 3d-accelerated arm: straight tail into DestroySurfaces3d; no
    # SetClipper/DestroySurfaces/free, TRUE path untouched.
    '3d-on':          dict(d3d=1, avm=1, gt=0, fs=0, ps=1, vr=1, r3d=1),
    # the 3d callee's return travels out verbatim.
    '3d-ret0':        dict(d3d=1, avm=1, gt=0, fs=0, ps=1, vr=1, r3d=0),
    # pNextVidMode->GetType()==0 -> early TRUE: NOTHING else runs (no
    # SetClipper, no DestroySurfaces, no frees, m_nSurfaces untouched).
    'early-true':     dict(d3d=0, avm=1, gt=0, fs=0, ps=1, vr=1),
    # type-1 arg, windowed: SetClipper(NULL) + DestroySurfaces +
    # free(pSurfaces)/free(m_pVRamSurfaces), both pointers zeroed.
    'type1-win':      dict(d3d=0, avm=1, gt=1, fs=0, ps=1, vr=1),
    # NULL arg + fullscreen: SetClipper skipped, teardown still runs.
    'null-fs':        dict(d3d=0, avm=0, fs=1, ps=1, vr=1),
    # NULL arg, windowed, BOTH arrays already NULL: teardown runs but
    # neither free fires.
    'null-win-empty': dict(d3d=0, avm=0, fs=0, ps=0, vr=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    amo = blk_alloc(0x40)   # fake pNextVidMode object
    argcell = blk_alloc(4)  # the pointer VALUE the function receives

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('pNextVidMode', argcell, 4, 'val')])

    if side == 'orig':
        o = {'nsurf': 0x9C, 'psurf': 0xA0, 'vram': 0x678, 'fs': 0xE1,
             'd3d': 0x91C}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CVidInf')
        o = {
            'nsurf': oo['m_nSurfaces'][0],
            'psurf': oo['pSurfaces'][0],
            'vram': oo['m_pVRamSurfaces'][0],
            'fs': layout.nested_offset(pdb, 'CChitin',
                                       ('m_bFullscreen',)),
            'd3d': layout.nested_offset(pdb, 'CChitin',
                                        ('cVideo', 'm_bIs3dAccelerated')),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['fs'], pack('<B', inp.get('fs', 0)))
    m.uc.mem_write(chitin + o['d3d'], pack('<I', inp.get('d3d', 0)))
    m.uc.mem_write(vm + o['nsurf'], pack('<I', 4))
    m.uc.mem_write(vm + o['vram'],
                   pack('<I', blk_alloc(16) if inp.get('vr') else 0))
    ps = blk_alloc(16) if inp.get('ps') else 0
    m.uc.mem_write(vm + o['psurf'], pack('<I', ps))

    # fake pNextVidMode: GetType hook at vtable slot +0xe0, neighbours
    # tripwires; the arg cell points at itself when avm is set, else 0.
    avt = blk_alloc(0x140)
    m.uc.mem_write(amo + 0, pack('<I', avt))
    for slot in range(0, 0x140, 4):
        m.uc.mem_write(avt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(avt + 0xE0, pack('<I', STUB_PAGE + _HK_GT))
    m.uc.mem_write(argcell, pack('<I', amo if inp.get('avm') else 0))

    # fake CVidInf vtable: SetClipper hook at slot +0x60,
    # DestroySurfaces at +0x74, the DestroySurfaces3d hook at +0x124
    # (ours' virtual dispatch arm only -- the exe calls 0x7be210
    # directly and never reads this slot), everything else tripwires.
    fvt = blk_alloc(0x140)
    m.uc.mem_write(vm + 0, pack('<I', fvt))
    for slot in range(0, 0x140, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt + 0x60, pack('<I', STUB_PAGE + _HK_SETCLIP))
    m.uc.mem_write(fvt + 0x74, pack('<I', STUB_PAGE + _HK_DSTR))
    m.uc.mem_write(fvt + 0x124, pack('<I', STUB_PAGE + _HK_D3D))

    # GetType: thiscall 0 args on the ARG's vtable; 'gt' drives the
    # ==0 early-TRUE gate.
    m.add_stub({
        'name': 'CVidMode::GetType', 'kind': 'func',
        'addr': STUB_PAGE + _HK_GT, 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'default': {'ret': inp.get('gt', 0)},
    })
    # SetClipper(NULL): thiscall 1 arg, the pushed NULL recorded
    # exact -- pins the push-0 @0x79be33 / @0x832a89.
    m.add_stub({
        'name': 'CVidInf::SetClipper', 'kind': 'func',
        'addr': STUB_PAGE + _HK_SETCLIP, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None], 'default': {'ret': 1},
    })
    # DestroySurfaces: thiscall void, return discarded.
    m.add_stub({
        'name': 'CVidInf::DestroySurfaces', 'kind': 'func',
        'addr': STUB_PAGE + _HK_DSTR, 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'default': {'ret': 0},
    })
    # DestroySurfaces3d under one name on both sides: exe stubbed at
    # the direct-call body 0x7be210 ('code'), ours at the fake-vtable
    # hook ('func'); 'r3d' drives DeactivateVideoMode's return.
    m.add_stub({
        'name': 'CVidInf::DestroySurfaces3d', 'kind': 'code',
        'addr': 0x7BE210, 'side': 'orig', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'arg_masks': [None], 'default': {'ret': inp.get('r3d', 1)},
    })
    m.add_stub({
        'name': 'CVidInf::DestroySurfaces3d', 'kind': 'func',
        'addr': STUB_PAGE + _HK_D3D, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None],
        'default': {'ret': inp.get('r3d', 1)},
    })
    # free: exe kind 'code' on CRT free 0x7e9689, ours kind 'iat' on
    # the free import; recorded arg pins WHICH array (pSurfaces first,
    # m_pVRamSurfaces second) and the action models the release.
    if side == 'orig':
        m.add_stub({
            'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
            'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
            'ret': 0,
        })
    else:
        m.add_stub({
            'name': 'free', 'kind': 'iat', 'addr': addrs['free_ours'],
            'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
            'ret': 0,
        })
    # tripwire: any fake-vtable dispatch other than the hooked slots
    # lands here (same guest address both sides).
    m.add_stub({
        'name': 'vtable tripwire', 'kind': 'func', 'addr': TRIPWIRE,
        'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'default': {'ret': 0},
    })
    return m
