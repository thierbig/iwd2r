"""0x585CC0 IcewindMisc::CreateEffectColorGlowDissipate(BYTE, BYTE, BYTE,
BYTE) -> CGameEffect* [static].

ColorGlowDissipate-effect factory; same skeleton as CreateEffectSTR
(c5855b0) / CreateEffectSkillUnsummon (c585c20), but ALL-scalar args
and NO pEffect tail (bare `ret` right after DecodeEffect, eax = its
return -- unlike 0x585C20 there is no GetPos/m_id tail):
  1. ClearItemEffect(&effect, 0xE8 /*ColorGlowDissipate*/, call
     0x4A2E00 at 0x585CCD) -- real on both sides.  CDECL: caller
     leaves its 2 pushed args on the stack until the tail
     `add esp,0x58` (0x585D43 = 0x40 locals + 8 + 0x10).
  2. effect buffer at E-0x30 (`lea eax,[esp+0x10]` 0x585CC3 with
     esp=E-0x40).  With the 2 call pushes live (esp=E-0x48) the exe
     reads the 4 BYTE args masked &0xff: a1 [esp+0x4C] 0x585CD2,
     a2 [esp+0x50] 0x585CF9, a3 [esp+0x54] 0x585CDC, a4 [esp+0x58]
     0x585CD6.  Fills:
     - dwFlags = (a4&0xff)<<16 -> +0x08 dword (0x585CEE mov
       [esp+0x20]).
     - four -1 dwords (`or eax,-1` 0x585CF2; stores 0x585CF5/
       0x585CFD/0x585D01/0x585D05 -> E-0x40/E-0x38) = two
       CPoint(-1,-1) DecodeEffect points.
     - targetType = 2 -> +0x02 byte (0x585D09 mov [esp+0x1A],2).
     - savingThrow = 0 -> +0x24 dword (0x585D0E mov [esp+0x3C],0).
     - effectAmount = ((a3<<8|a2)<<8|a1)<<8 = (a3<<24)|(a2<<16)|
       (a1<<8) -> +0x04 dword (0x585D23 mov [esp+0x20],ecx with one
       DecodeEffect push live).
     - durationType = word [0x8491AA] -> +0x0C word (0x585D27 mov
       cx,[0x8491AA] / 0x585D33 mov [esp+0x2C],cx with two pushes
       live).  The image word is 0x0000 while ours writes the
       literal 1 (src/IcewindMisc.cpp:912) -- the same dead-on-stack
       pattern as c585c20 (word [0x8491B0]=0 vs literal 4,
       committed all-EQUAL): DecodeEffect never propagates +0x0C
       into the decoded effect, so the difference stays in the
       stack buffer and never reaches compared state.
  3. DecodeEffect 0x48C800 at 0x585D3E with FOUR stack pushes
     (0x585D22 &point1 E-0x40 / 0x585D2E -1 / 0x585D38 &point2
     E-0x38 / 0x585D3D &effect E-0x30) -- real on both sides.
     Matches ours src/IcewindMisc.cpp:904-920 exactly.

Fixture: NO object blob (function touches only its own frame) -- a
small zeroed anchor for the machine's this lane; operator new
returns a fixed planted block (DecodeEffect news internally),
operator delete insurance; ours-only memset/memcpy IAT stubs (inline
plumbing).  Return contract: the decoded CGameEffect* (blk anchor,
normalized).
"""

import struct

CASE = {
    'name': 'IcewindMisc::CreateEffectColorGlowDissipate',
    'short': 'CreateEffectColorGlowDissipate',
    'exe': 0x585CC0,
    'ours': ('map', '?CreateEffectColorGlowDissipate@IcewindMisc@@'
                    'SAPAVCGameEffect@@EEEE@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x10,          # zeroed anchor: no object on this path
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,          # DecodeEffect ctor stores each side's vtable
    'extra': {
        'clr_orig': 0x4A2E00,   # CGameEffect::ClearItemEffect
        'clr_ours': ('map', '?ClearItemEffect@CGameEffect@@'
                            'SAXPAUItem_effect_st@@G@Z'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete (insurance; not on path)
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'mset_ours': ('import', 'memset'),      # ours-only inline plumbing
        'mcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    anchor = blk_alloc(0x10)    # zeroed this anchor (no object on this path)
    efx = blk_alloc(0x200)      # operator new result = decoded effect
    cells = blk_alloc(0x10)     # the 4 BYTE arg cells

    m = Machine(side, pe, addrs[side], 'cdecl', anchor, 0x10,
                [('a1', cells + 0x00, 4, 'val'),
                 ('a2', cells + 0x04, 4, 'val'),
                 ('a3', cells + 0x08, 4, 'val'),
                 ('a4', cells + 0x0C, 4, 'val')])

    for i, val in enumerate((inp['a1'], inp['a2'], inp['a3'], inp['a4'])):
        m.uc.mem_write(cells + 4 * i, pack('<I', val & 0xFFFFFFFF))

    # ClearItemEffect + DecodeEffect NOT stubbed: both sides run their
    # real bodies (see c585440 for why a ret-only stub faults).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': efx}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True, 'default': {'ret': 0}})
    return m


_BASE = dict(a1=0x11, a2=0x22, a3=0x33, a4=0x44)

SETS = {k: dict(_BASE, **v) for k, v in {
    # base: distinct sentinel per byte -> effectAmount 0x33221100
    # (a3<<24|a2<<16|a1<<8) and dwFlags 0x00440000; pins every arg
    # position in one shot.
    's1-base':    dict(),
    # zero: pins the constant fills (targetType 2, savingThrow 0, the
    # two CPoint(-1,-1) pairs, durationType) with all arg-derived
    # fields zero.
    's2-zero':    dict(a1=0, a2=0, a3=0, a4=0),
    # max: effectAmount 0xFFFFFF00 / dwFlags 0x00FF0000 -- full-width
    # byte masks.
    's3-max':     dict(a1=0xFF, a2=0xFF, a3=0xFF, a4=0xFF),
    # single-byte probes: a1 alone -> effectAmount 0x00008600; a4
    # alone -> dwFlags 0x007C0000.  Proves each arg lands only in its
    # own field.
    's4-a1':      dict(a1=0x86, a2=0, a3=0, a4=0),
    's5-a4':      dict(a1=0, a2=0, a3=0, a4=0x7C),
    # high junk: only the low byte of each arg dword may survive
    # (&0xff on the exe side 0x585CE0/0x585CE5/0x585CED, BYTE params
    # on ours) -- same effective bytes as s1-base.
    's6-lowbyte': dict(a1=0xF11, a2=0xF22, a3=0xF33, a4=0xF44),
}.items()}
