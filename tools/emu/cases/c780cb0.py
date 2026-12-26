"""0x780CB0 int CUtil::GetCurrentBitsPerPixels(void) -- the desktop
depth probe (ours src/CUtil.cpp under `// 0x780CB0`).  Shape, verified
on the exe listing (/tmp/task217/780c80.asm):

  cdecl static, no args, ret eax.  0x780cb3 `push 0` -> GetDC(NULL)
  IAT [0x8474A0] (0x780cb5); hdc -> esi.  0x780cbb loads the
  GetDeviceCaps IAT [0x847060] into ebx once, then:
    0x780cc3 push 0xE (PLANES); push hdc; call ebx   -> planes -> edi
    0x780cc8 push 0xC (BITSPIXEL); push hdc; call ebx
    0x780ccf imul edi,eax                            -> planes*bpp
  then ReleaseDC(NULL,hdc) IAT [0x8474A4], `mov eax,edi`, epilogue
  pops, ret.  Ours is the same source expression
  `GetDeviceCaps(dc, PLANES) * GetDeviceCaps(dc, BITSPIXEL)` and the
  same operand order (PLANES first), so the call STREAMS compare with
  the caps indexes as literals.

WinAPI surface: exe stdcall imports via the IAT slots; ours' window.obj
wrappers are cdecl (caller cleans; c791610 GetWindowRect pop pattern:
exe pop = their share, ours pop 0).  GetDC's ret is a planted fake HDC
(the same scratch block both sides) so the hdc arg compares; the
GetDeviceCaps stub returns a per-set SCRIPT [planes, bitspixel]
consumed in call order, which drives every product regime.

SETS: the four shipped depths (1x32, 1x24, 1x16, 1x8), 15-bit
(1x15 -> 15), multi-plane (2x16 -> 32, 4x8 -> 32), and the probe-fail
lane (PLANES 0 -> bpp 0 -- OnDisplayChange's 16/24/32 gate rejects it).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUtil::GetCurrentBitsPerPixels',
    'short': 'desktop depth probe: GetDC(NULL), PLANES*BITSPIXEL via '
             'GetDeviceCaps, ReleaseDC, ret the product',
    'exe': 0x780CB0,
    'ours': ('map', '?GetCurrentBitsPerPixels@CUtil@@SAHXZ'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': False,
    'extra': {
        'getdc_orig': 0x8474A0,
        'getdc_ours': ('map', '?GetDC@@YAPAUHDC__@@PAUHWND__@@@Z'),
        'caps_orig': 0x847060,
        'caps_ours': ('map', '?GetDeviceCaps@@YAHPAUHDC__@@H@Z'),
        'rdc_orig': 0x8474A4,
        'rdc_ours': ('map', '?ReleaseDC@@YAHPAUHWND__@@PAUHDC__@@@Z'),
    },
}

# (planes, bitspixel) per set: the GetDeviceCaps rets script
SETS = {
    's1-32bit':   dict(p=1, b=32),
    's2-24bit':   dict(p=1, b=24),
    's3-16bit':   dict(p=1, b=16),
    's4-8bit':    dict(p=1, b=8),
    's5-15bit':   dict(p=1, b=15),
    's6-2plane':  dict(p=2, b=16),
    's7-4plane':  dict(p=4, b=8),
    's8-noplanes': dict(p=0, b=16),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    fake_hdc = blk_alloc(4)
    cells = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', cells, 4, [])

    # exe stdcall imports via the IAT slot; ours' window.obj wrappers are
    # cdecl (caller cleans -- c791610 pop pattern).  GetDC hands back the
    # planted fake HDC on both sides so the hdc arg compares.
    m.add_stub({'name': 'GetDC',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['getdc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': fake_hdc}})
    # two calls per run: PLANES then BITSPIXEL -- per-set rets script
    m.add_stub({'name': 'GetDeviceCaps',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['caps_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'rets': [inp['p'], inp['b']]})
    m.add_stub({'name': 'ReleaseDC',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['rdc_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 1}})
    return m
