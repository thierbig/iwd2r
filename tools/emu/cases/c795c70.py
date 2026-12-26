"""CVidMode::DisplayFrameRate (exe 0x795C70) vs ours.

exe decode (0x795C70, SEH frame, thiscall ret 4; arg nSurface @S+4):

- gate 0x795C86: eax = [0x8CF6D8] (g_pChitin); [eax+0x1A2A] == 0 ->
  exit (no calls).  Ours: g_pChitin->field_1A2A (src/CVidMode.cpp:566).
- counts 0x795C8E..: edi = [eax+0x188] (m_nAIPerSec), ebp = [eax+0x194]
  (m_nRenderPerSec); vcall [edx+0xE4] (GetNumVRamSurfaces) -> nvram.
- CString sFrameRate; Format("%02d %02d %d ", rp, ai, nvram) via
  0x7FAEE8 -- a cdecl variadic thunk (this as first stack arg, fmt,
  3 ints; `add esp,0x14` caller-cleans).  Ours: real CString ctor +
  FormatArg glue + FormatPrintf ?FormatPrintf@CString@@AAAXPBDZZ with
  the same 5 stack args (source order m_nRenderPerSec, m_nAIPerSec,
  GetNumVRamSurfaces()), `add esp,0x20` incl. folded glue cleanup.
  The Format call is STUBBED under one shared name both sides
  (arg_masks slot 1 -> 0: the fmt literal is a per-image address;
  slot 0 &sFrameRate normalizes to STACK*), which makes the integer
  ORDER the differential observable -- a swapped (rp, ai) pair would
  DIFF.
- x = ([0x8BA31C] (CVideo::SCREENWIDTH, seeded 2 bytes) >> 1) - 0xF0
  (exe `and 0xffff`/`shr 1`/`sub 0xF0` at 0x795CE5; ours
  `movzx/shr/sub` -- same value, compiler traffic only).
- DoTextOut(nSurface, sFrameRate, x, 4, 0xFF) through the FAKE vtable
  on `this`: exe 0x795D13 `call [edx+0x80]`; ours 0x839FF7 called
  [edx+0x7c] BEFORE the fix -- the base CVidMode vtable 0x85DE58 has
  6-arg DoTextOut at 0x7C (0x799E40, ret 0x18) and 5-arg at 0x80
  (0x799E30, ret 0x14), while ours' built vtable ??_7CVidMode@@6B@
  0xC7A52C had them swapped (fix ad0dc994f, MSVC reverse declaration
  order per 276b1ecd2).  After the fix both sides call [edx+0x80].
  The 5-arg slot is hooked at STUB_PAGE+0x210 on BOTH sides; slot
  0x7C is hooked SEPARATELY (STUB_PAGE+0x220, named
  CVidMode::DoTextOut6) as a tripwire -- a residual wrong-slot call
  records a DIFFERENT stub name and DIFFs, it is never masked.
- two CString dtors (0x7FCC1A / ours 0x8FDED0 via ILT) run native,
  unrecorded; `add esp,0x14; ret 4` tail both sides.  returns 'void':
  the exe leaves eax garbage on the exit arm; the verdict ignores it.

Stub plan: GetNumVRamSurfaces and both DoTextOut overloads hooked
through the fake vtable (slots 0xE4 / 0x80 / 0x7C, same hook layout
both sides); CString::Format/FormatPrintf stubbed at the listing/map
addresses (cdecl, nargs 5, pop 0 -- caller cleans both sides).
Chitin block at BLK_LO+0x2000 seeded with field_1A2A, m_nAIPerSec,
m_nRenderPerSec (exe literals 0x1A2A/0x188/0x194; ours via
layout.nested_offset); g_pChitin seeded per side (0x8CF6D8 /
?g_pChitin@@3PAVCChitin@@A); CVideo::SCREENWIDTH seeded per side
(0x8BA31C / ?SCREENWIDTH@CVideo@@2GA).  No CVidMode fields are read
off `this` -- this_size 0x20 covers the vptr only.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::DisplayFrameRate',
    'short': 'c795c70',
    'exe': 0x795C70,
    'ours': '?DisplayFrameRate@CVidMode@@UAEXI@Z',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0x20,     # vptr only; no this-fields are read
    'members': (),
    'field_mapped': False,
    'extra': {
        'fmt_orig': 0x7FAEE8,
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sw_orig': 0x8BA31C,
        'sw_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
    },
    'returns': 'void',     # exe exit arm leaves eax garbage
    'vptr_norm': True,     # fake vtable on `this`
}

_OFFS = {}

_EXE_OFFS = {
    'gate': 0x1A2A,        # 0x795C86 cmp/test [eax+0x1A2A]
    'ai': 0x188,           # m_nAIPerSec
    'rp': 0x194,           # m_nRenderPerSec
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'gate': layout.nested_offset(pdb, 'CChitin', ('field_1A2A',)),
            'ai': layout.nested_offset(pdb, 'CChitin', ('m_nAIPerSec',)),
            'rp': layout.nested_offset(pdb, 'CChitin', ('m_nRenderPerSec',)),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


# Fake-vtable hook pages (shared addresses both sides; parity with
# c799b40's per-slot planting).  Distinct hooks per slot: slot 0x7C is
# a TRIPWIRE, never folded into the 5-arg hook.
_HK_DTO5 = 0x210
_HK_DTO6 = 0x220
_HK_NVRAM = 0x230


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    cns = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nSurface', cns, 4, 'val')])
    m.uc.mem_write(cns, pack('<I', inp['nsurface']))

    # g_pChitin -> one shared chitin block; seed the gate + both counts.
    chitin = BLK_LO + 0x2000
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    for k in ('gate', 'ai', 'rp'):
        m.uc.mem_write(chitin + off[k], pack('<I', inp[k]))

    # CVideo::SCREENWIDTH (unsigned short, 2-byte seed).
    m.uc.mem_write(addrs['sw_' + side], pack('<H', inp['sw']))

    # Fake CVidMode vtable: 0x80 -> 5-arg DoTextOut hook (the slot the
    # exe calls), 0x7C -> 6-arg tripwire, 0xE4 -> GetNumVRamSurfaces.
    fvt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', fvt))
    m.uc.mem_write(fvt + 0x80, pack('<I', STUB_PAGE + _HK_DTO5))
    m.uc.mem_write(fvt + 0x7C, pack('<I', STUB_PAGE + _HK_DTO6))
    m.uc.mem_write(fvt + 0xE4, pack('<I', STUB_PAGE + _HK_NVRAM))

    # 5-arg DoTextOut(nSurface, sText, x, y, color): raw = [this, nSurface,
    # &str, x, y, color]; &str normalizes to STACK*, everything else exact.
    m.add_stub({
        'name': 'CVidMode::DoTextOut', 'kind': 'func',
        'addr': STUB_PAGE + _HK_DTO5, 'conv': 'thiscall', 'nargs': 5,
        'pop': 0x14,
        'arg_masks': [None, None, None, None, None, None],
        'default': {'ret': 0},
    })
    # Tripwire: a wrong-slot call lands here under a different name.
    m.add_stub({
        'name': 'CVidMode::DoTextOut6', 'kind': 'func',
        'addr': STUB_PAGE + _HK_DTO6, 'conv': 'thiscall', 'nargs': 6,
        'pop': 0x18,
        'arg_masks': [None, None, None, None, None, None, None],
        'default': {'ret': 0},
    })
    # GetNumVRamSurfaces(): ret drives the third Format integer.
    m.add_stub({
        'name': 'CVidMode::GetNumVRamSurfaces', 'kind': 'func',
        'addr': STUB_PAGE + _HK_NVRAM, 'conv': 'thiscall', 'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': inp['nvram']},
    })
    # CString::Format (exe thunk 0x7FAEE8) / FormatPrintf (ours): cdecl,
    # 5 stack args [&str, fmt, rp, ai, nvram], caller cleans.  fmt
    # literal masked; &str -> STACK*; the int ORDER is the observable.
    m.add_stub({
        'name': 'CString::Format', 'kind': 'func',
        'addr': addrs['fmt_' + side], 'conv': 'cdecl', 'nargs': 5,
        'pop': 0,
        'arg_masks': [None, 0, None, None, None],
        'default': {'ret': 0},
    })
    return m


_SETS_BASE = {
    'gate': 1,              # field_1A2A
    'nsurface': 0,
}

SETS = {
    # Happy path: gate on, Format(rp=50, ai=30, nvram=4), x = 800>>1-240.
    'happy':        dict(_SETS_BASE, rp=50, ai=30, nvram=4, sw=800),
    # Gate off -> straight exit, no calls.
    'gate-off':     dict(_SETS_BASE, gate=0, rp=50, ai=30, nvram=4, sw=800),
    # Variant counts + width: x = 1024>>1-240, nSurface=2.
    'variant':      dict(_SETS_BASE, rp=999, ai=1, nvram=12, sw=1024,
                         nsurface=2),
    # Zero counts (all three Format ints 0), x = 640>>1-240, nSurface=1.
    'zero-counts':  dict(_SETS_BASE, rp=0, ai=0, nvram=0, sw=640,
                         nsurface=1),
}
