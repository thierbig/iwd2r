"""0x56CF00 CGameObject84F0DC::~CGameObject84F0DC(this) -- the explosion
object dtor (evidence docs/evidence/56CF00.md).

Exe 0x56CF00 (thiscall, ret): stamps vtable 0x84F0DC; deletes m_pGrid
(this+0x194), m_pParticles (+0x1A0), m_pStates (+0x1A4) through operator
delete 0x7FC984 when non-null; releases the four explosion TStrings
inline (m_explosion3.m_sound +0x256, .m_animation +0x246,
m_explosion2.m_sound +0x224, .m_animation +0x214): decrement the refcount
byte at ptr-1, delete when 0/0xFF, zero the pointer/length/capacity trio;
CString_Destruct on field_20C (+0x20C); CSound::~CSound (+0x1A8);
CVidPalette::~CVidPalette (+0x164); CVidCell::~CVidCell (+0x8A); base
CGameObject vtable stamp, RemoveFromArea (0x4C7F60), final CString_Destruct
(the inlined CAIObjectType tail +0x20).

Ours (src/CGameObject84F0DC.cpp:198) deletes the three arrays with
delete[] (??_V@YAXPAX@Z) and lets the compiler emit the member dtors:
std::string _Tidy_deallocate x4 (0x40a353 -> 0x449E40), CString dtor on
field_20C (+0x20C), CSound (+0x1A8), CVidPalette (+0x164), CVidCell
(+0x8A), then tails into CGameObject::~CGameObject (real, which calls
RemoveFromArea + CAIObjectType dtor -> CString dtor). Stubs: operator
delete / delete[] compared for the three buffer frees (same fixture
pointers); CString/CSound/CVidPalette/CVidCell dtors compared with
arg_masks [0] (embedded member drift, arm ORIG/OURS offset); RemoveFromArea
unmasked. The four std::string members go through the string lane with
their exe TString m_pData offsets and live std::string offsets (content
both empty, representation writes dropped). vptr_norm; field_mapped
through the three buffer members. returns 'void'.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObject84F0DC::~CGameObject84F0DC',
    'short': 'CGameObject84F0DC::dtor',
    'exe': 0x56CF00,
    'ours': ('map', '??1CGameObject84F0DC@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject84F0DC',
    'this_size': 0x300,
    'members': ('m_pGrid', 'm_pParticles', 'm_pStates'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [
        # ours: std::string member offsets read from the PDB with
        # layout.nested_offset after the layout pass + task 107 (2026-12-18):
        # every pair is now exe m_pData = ours member + 4 (TString's m_pData
        # sits at +4), i.e. the explosion members match the exe layout.
        {'orig': 0x214, 'ours': 0x210},
        {'orig': 0x224, 'ours': 0x220},
        {'orig': 0x246, 'ours': 0x242},
        {'orig': 0x256, 'ours': 0x252},
    ],
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'cstr_orig': 0x7FCC1A,
        'cstr_ours': ('map', '??1CString@@QAE@XZ'),
        'snd_orig': 0x7A8E20,
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'pal_orig': 0x7BEEE0,
        'pal_ours': ('map', '??1CVidPalette@@QAE@XZ'),
        'vid_orig': 0x7AD0F0,
        'vid_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'rmv_orig': 0x4C7F60,
        'rmv_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    for nm in ('m_pGrid', 'm_pParticles', 'm_pStates'):
        if inp.get(nm):
            b = blk_alloc(0x20)
            m.set_this(off[nm], struct.pack('<I', b))
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'action': 'free'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['pal_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::~CVidCell', 'kind': 'code',
                'addr': addrs['vid_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rmv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'A-all-null': dict(),
    'B-grid-only': dict(m_pGrid=True),
    'C-particles-states': dict(m_pParticles=True, m_pStates=True),
    'D-all-three': dict(m_pGrid=True, m_pParticles=True, m_pStates=True),
}
