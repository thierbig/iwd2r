"""0x4C9010 CGameSound::~CGameSound -- complete object destructor.

exe 0x4C9010: vptr <- CGameSound 0x84C540 (0x4C902D); when
m_bLoopPlaying (this+0x1A6, BOOL, read whole dword) is nonzero
CSound::Stop on m_looping (this+0x142, 0x4C904B); ~CSound on
m_looping (0x7A8E20, 0x4C905B); vptr <- CGameObject 0x8486B0
(0x4C9060) and CGameObject::RemoveFromArea (0x4C7F60, direct call
0x4C9070 -- the inlined base dtor tail); CString_Destruct on the
CAIObjectType's string at this+0x20 (0x7FCC1A, 0x4C9080).  The SEH
frame is machine-dropped (c4f9590 waiver).

ours: the ported body (if (m_bLoopPlaying) m_looping.Stop(),
src/CGameSound.cpp:103) plus the compiler-generated chain: member
~CSound, base ~CGameObject (RemoveFromArea, src/CGameObject.cpp
dtor) and the m_typeAI/CString teardown at +0x20 -- so every callee
except the ported body is stubbed on both sides and the comparison
is the CALL/RECEIVER sequence and the m_bLoopPlaying read:
- CSound::Stop (exe 0x7AA910 / ours map),
- CSound::~CSound (exe 0x7A8E20 / ours map),
- CGameObject::RemoveFromArea (exe 0x4C7F60 / ours map),
- the +0x20 string teardown (exe CString_Destruct 0x7FCC1A / ours
  CString::~CString -- both run with receiver this+0x20; exe's
  CAIObjectType carries its CString at CGameObject+0x20, ours' m_typeAI
  at the same offset destructs its compat CString the same way).
vptr_norm: True so each image's own vtable values normalise away
and the vptr STORES at +0 still compare.

Layout is pinned byte-identical (src/CGameSound.h static_asserts
m_soundObject +0x6E / m_looping +0x142 / m_bLoopPlaying +0x1A6);
ours-side offsets still resolve live from the PDB.

Returns 'void' (dtor); exe `ret` (0x4C9094).
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CGameSound::~CGameSound',
    'short': 'CGameSound dtor',
    'exe': 0x4C9010,
    'ours': 'CGameSound::~CGameSound',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1B8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', 'CSound::Stop'),
        'sdtor_orig': 0x7A8E20,
        'sdtor_ours': ('map', 'CSound::~CSound'),
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', 'CGameObject::RemoveFromArea'),
        'strdtor_orig': 0x7FCC1A,
        'strdtor_ours': ('map', 'CString::~CString'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'orig':
        off_loop, off_playing = 0x142, 0x1A6
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        snd = layout.our_offsets(pdb, 'CGameSound')
        off_loop = snd['m_looping'][0]
        off_playing = snd['m_bLoopPlaying'][0]

    this = blk_alloc(0x1B8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # m_looping content is inert (both its callees stubbed) but seeded
    # so a stray real read shows up in the trace.
    m.uc.mem_write(this + off_loop, bytes([inp['seed'] & 0xFF]) * 0x64)
    m.uc.mem_write(this + off_playing,
                   struct.pack('<I', inp['looping'] & 0xFFFFFFFF))

    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['sdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['strdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m


SETS = {
    # playing: Stop fires, then the full teardown chain
    'set1-playing': dict(looping=1, seed=0x11),
    # not playing: no Stop, same teardown
    'set2-idle': dict(looping=0, seed=0x22),
    # m_bLoopPlaying read as a whole dword: 0x100 is "playing" too
    'set3-highbyte': dict(looping=0x100, seed=0x33),
    # -1 is nonzero -> Stop
    'set4-neg_one': dict(looping=-1, seed=0x44),
}
