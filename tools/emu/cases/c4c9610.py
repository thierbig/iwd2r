"""0x4C9610 CGameSound::SetActive(bActive).

exe 0x4C9610: bActive=[esp+4].  Nonzero arm 0x4C9656: byte test
m_soundObject.m_dwFlags bit0 (this+0xFE) -- already set jumps the
store (0x4C965E), else `or 1` (0x4C9660).  Zero arm 0x4C961B: bit0
clear jumps the tail (0x4C9622); set -- and only when
m_bLoopPlaying (this+0x1A6, BOOL) is nonzero -- CSound::Stop on
m_looping (this+0x142, 0x4C9634), m_bLoopPlaying = 0 (0x4C9639),
then `and ~1` (0x4C9649).  Other m_dwFlags bits must survive both
arms; the bActive test is `test eax,eax` so any nonzero value takes
the set arm.

Layout is byte-identical in both images (src/CGameSound.h pins
m_soundObject +0x6E / m_looping +0x142 / m_bLoopPlaying +0x1A6 with
static_asserts; CAreaFileSoundObject.m_dwFlags is +0x90 into the
0xD4-byte object, exe Marshal 0x4C9680 copies 0xD4), but ours-side
offsets are still resolved live from the build PDB (no pinned
numbers) and the exe constants are the frozen image's own.

CSound::Stop is stubbed both sides (exe 0x7AA910 / ours map-named);
its receiver address is compared through the write sequence.  All
flow here is input-driven, so the sets flip bActive / m_dwFlags /
m_bLoopPlaying instead of stub returns.

Returns 'void' -- `void SetActive(BOOL)` (src/CGameSound.h); exe
`ret 4` (0x4C966A), EAX not part of the contract.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CGameSound::SetActive',
    'short': 'CGameSound::SetActive',
    'exe': 0x4C9610,
    'ours': 'CGameSound::SetActive',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1B8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', 'CSound::Stop'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # exe frozen: m_dwFlags = m_soundObject(+0x6E).m_dwFlags(+0x90),
    # m_bLoopPlaying +0x1A6.  ours: same cells through the live PDB.
    if side == 'orig':
        off_flags, off_loop = 0xFE, 0x1A6
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        snd = layout.our_offsets(pdb, 'CGameSound')
        off_loop = snd['m_bLoopPlaying'][0]
        off_flags = layout.nested_offset(
            pdb, 'CGameSound', ('m_soundObject', 'm_dwFlags'))

    this = blk_alloc(0x1B8)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bActive', arg, 4, 'val')])
    m.set_arg('bActive', 0, struct.pack('<I', inp['bActive']))

    m.uc.mem_write(this + off_flags, struct.pack('<I', inp['flags']))
    m.uc.mem_write(this + off_loop, struct.pack('<I', inp['looping']))

    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m


W = dict(bActive=1, flags=0x0, looping=0)

SETS = {
    # set arm, bit0 clear -> or 1 (other bits preserved)
    'set-clear': dict(W, bActive=1, flags=0x3FFFE, looping=0),
    # set arm, bit0 already set -> no store
    'set-already': dict(W, bActive=1, flags=0x1),
    # clear arm, bit0 clear -> no store, no Stop
    'clear-nobit': dict(W, bActive=0, flags=0x2, looping=1),
    # clear arm, bit0 set, not playing -> plain and~1
    'clear-idle': dict(W, bActive=0, flags=0x3, looping=0),
    # clear arm, bit0 set, playing -> Stop, m_bLoopPlaying=0, and~1
    'clear-playing': dict(W, bActive=0, flags=0x1, looping=0x55),
    # bActive edge: any nonzero (2) takes the set arm; bit0 set -> no-op
    'set-edge-2': dict(W, bActive=2, flags=0x1, looping=0),
    # clear arm with the top bits set: they survive the and~1
    'clear-highbits': dict(W, bActive=0, flags=0xFFFFFFFF, looping=1),
    # bActive edge: 0x80000000 is still "nonzero"
    'set-edge-neg': dict(W, bActive=0x80000000, flags=0x101, looping=0),
}
