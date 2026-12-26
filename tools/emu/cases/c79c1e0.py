"""0x79C1E0 CVidInf::Flip.

Differential check for the frame flip dispatcher (thiscall, BOOL
bRenderCursor @S+4, returns BOOL).  exe shape (0x79c1e0-0x79c22d):

  * byte [this+0x8f] m_bPrintScreen set -> virtual SaveScreen()
    (vtable slot +0x00, `call dword ptr [eax]` @0x79c1ef) then
    m_bPrintScreen = 0 @0x79c1f1.
  * virtual DisplayFrameRate(0) (slot +0x78, push 0 /
    `call [edx+0x78]` @0x79c1fe) -- nSurface literal 0 on EVERY arm.
  * byte [g_pChitin+0xe1] m_bFullscreen @0x79c201-0x79c20c: set ->
    tail-call FullScreenFlip(bRenderCursor) 0x79c230 @0x79c217
    (arg re-read from [esp+8]); clear -> WindowedFlip(bRenderCursor)
    0x79c400 @0x79c227.  Flip's return IS the callee's return.

ours (src/CVidInf.cpp Flip): identical order and polarity --
m_bPrintScreen -> SaveScreen() + clear, DisplayFrameRate(0),
g_pChitin->FullScreen() ? FullScreenFlip : WindowedFlip.  SaveScreen
(slot +0x00 override, src/CVidInf.h:32) and DisplayFrameRate (CVidMode
slot +0x078, src/CVidMode.h:131) dispatch virtually on BOTH sides, so
the fake vtable plants the same hook at both slots and every
neighbour slot is a tripwire.  FullScreenFlip/WindowedFlip are stubbed
at their real bodies (0x79c230 / 0x79c400 on the exe, map symbols
?FullScreenFlip@CVidInf@@QAEHH@Z / ?WindowedFlip@CVidInf@@QAEHH@Z on
ours) with recorded args pinning bRenderCursor on each path and a
'fret' knob driving Flip's return (fs-ret0 / win-ret0).

Stub plan: vtable hooks SaveScreen + DisplayFrameRate (thiscall 0/1
args), FullScreenFlip / WindowedFlip thiscall 1 arg pop 4, g_pChitin
via ?g_pChitin@@3PAVCChitin@@A; m_bPrintScreen 0x8f listing-pinned on
the exe, layout-resolved on ours; chitin m_bFullscreen 0xe1 (byte) on
the exe, nested CChitin::m_bFullscreen on ours.
"""

import struct
from pathlib import Path

import layout

pack = struct.pack

CASE = {
    'name': 'CVidInf::Flip',
    'short': 'c79c1e0',
    'exe': 0x79C1E0,
    'ours': 'CVidInf::Flip',
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'fsf_orig': 0x79C230,
        'fsf_ours': ('map', '?FullScreenFlip@CVidInf@@QAEHH@Z'),
        'wf_orig': 0x79C400,
        'wf_ours': ('map', '?WindowedFlip@CVidInf@@QAEHH@Z'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

TRIPWIRE = 0x51510010  # every fake-vtable slot except +0x00 / +0x78

_HK_SAVE = 0x210       # fake vtable slot +0x00 -> SaveScreen
_HK_DFR = 0x220        # fake vtable slot +0x78 -> DisplayFrameRate

# fixture keys: pscreen (m_bPrintScreen byte), fs (chitin
# m_bFullscreen), cur (bRenderCursor arg), fret (flip-path return).
SETS = {
    # fullscreen arm: no SaveScreen, DisplayFrameRate(0),
    # FullScreenFlip(1) -> 1.
    'flip-fs':   dict(pscreen=0, fs=1, cur=1, fret=1),
    # windowed arm: WindowedFlip(0) -> 1.
    'flip-win':  dict(pscreen=0, fs=0, cur=0, fret=1),
    # m_bPrintScreen set: SaveScreen() FIRST via vtable slot 0, the
    # flag byte CLEARED (final-state pins the store), then
    # FullScreenFlip(0).
    'ps-fs':     dict(pscreen=1, fs=1, cur=0, fret=1),
    # SaveScreen is independent of the fullscreen split.
    'ps-win':    dict(pscreen=1, fs=0, cur=1, fret=1),
    # the flip callee's return travels out of Flip verbatim.
    'fs-ret0':   dict(pscreen=0, fs=1, cur=1, fret=0),
    'win-ret0':  dict(pscreen=0, fs=0, cur=0, fret=0),
}


def _nested(pdb, path):
    # m_bPrintScreen lives on CVidMode (primary base at 0); ours' PDB
    # may file it under CVidInf or CVidMode.
    try:
        return layout.nested_offset(pdb, 'CVidInf', path)
    except KeyError:
        return layout.nested_offset(pdb, 'CVidMode', path)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE

    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)
    chitin = blk_alloc(0x1000)
    curcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [('bRenderCursor', curcell, 4, 'val')])

    if side == 'orig':
        o = {'pscreen': 0x8F, 'fs': 0xE1}
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        o = {
            'pscreen': _nested(pdb, ('m_bPrintScreen',)),
            'fs': layout.nested_offset(pdb, 'CChitin',
                                       ('m_bFullscreen',)),
        }

    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + o['fs'], pack('<B', inp.get('fs', 0)))
    m.uc.mem_write(vm + o['pscreen'], pack('<B', inp.get('pscreen', 0)))

    # fake CVidInf vtable: SaveScreen hook at slot +0x00,
    # DisplayFrameRate hook at +0x78, everything else a tripwire.
    fvt = blk_alloc(0x100)
    m.uc.mem_write(vm + 0, pack('<I', fvt))
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fvt + 0x00, pack('<I', STUB_PAGE + _HK_SAVE))
    m.uc.mem_write(fvt + 0x78, pack('<I', STUB_PAGE + _HK_DFR))
    m.uc.mem_write(curcell, pack('<I', inp.get('cur', 0)))

    # SaveScreen: thiscall 0 args, return discarded by both sides.
    m.add_stub({
        'name': 'CVidInf::SaveScreen (vtable slot 0)', 'kind': 'func',
        'addr': STUB_PAGE + _HK_SAVE, 'conv': 'thiscall', 'nargs': 0,
        'pop': 0, 'default': {'ret': 0},
    })
    # DisplayFrameRate: thiscall 1 arg (nSurface), recorded exact --
    # the exe pushes the literal 0 on every arm.
    m.add_stub({
        'name': 'CVidMode::DisplayFrameRate', 'kind': 'func',
        'addr': STUB_PAGE + _HK_DFR, 'conv': 'thiscall', 'nargs': 1,
        'pop': 4, 'arg_masks': [None], 'default': {'ret': 0},
    })
    # FullScreenFlip / WindowedFlip: stubbed at the real bodies on
    # both sides; recorded arg pins bRenderCursor per path, 'fret'
    # drives Flip's return.
    for key, nm in (('fsf', 'CVidInf::FullScreenFlip'),
                    ('wf', 'CVidInf::WindowedFlip')):
        m.add_stub({
            'name': nm, 'kind': 'func', 'addr': addrs[key + '_' + side],
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'arg_masks': [None],
            'default': {'ret': inp.get('fret', 1)},
        })
    # tripwire: any fake-vtable dispatch other than +0x00/+0x78 lands
    # here (same guest address both sides).
    m.add_stub({
        'name': 'vtable tripwire', 'kind': 'func', 'addr': TRIPWIRE,
        'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'default': {'ret': 0},
    })
    return m
