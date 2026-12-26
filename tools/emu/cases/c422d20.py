"""Differential emu case for exe 0x422D20 CBaldurChitin::GetSoundReverbMix.

Body (exe listing 0x422d20..0x422d6b): load m_pObjectGame this+0x1C54
(exe 0x422d20), NULL gate 0x422d29 -- non-null: push arg1/arg0
(right-to-left, 0x422d3b/0x422d3e) and CALL the CInfGame forwarder
0x5BB810 (itself a thin ECX-preserving hop to the real thiscall
CInfGame::GetSoundReverbMix 0x5457F0), then convert the callee's DOUBLE
return to float (0x422d43 fstp qword/fld qword/fstp dword/fld dword)
and ret 8; null arm 0x422d54 stores the double 0.0 (mov [esp],eax x2,
eax already xor-zero) into the same conversion tail.  Ours 0x48d9d0:
same m_pObjectGame read + NULL gate, null arm fldz, live arm a TAIL JMP
(ILT 0x417fa8) straight into ours' CInfGame::GetSoundReverbMix
(?GetSoundReverbMix@CInfGame@@QAEMHH@Z, FLOAT return in ST0 -- no
conversion tail needed).  The return crosses x87 ST0 on both sides,
which the framework's ret lane does not model, so 'returns': 'void' and
the verdict rides on the stub-call stream: the receiver lane pins the
forwarded m_pObjectGame pointer, the two arg lanes pin
(nSoundChannel, nReverb) order, and the null set pins that NO callee
fires when the gate closes.  Return-width double-vs-float lives in
CInfGame/CRuleTables (Bart's lane), not in this wrapper.

Expected verdicts: all three sets EQUAL -- live sets share one stub
call with live receiver+arg lanes, null set shares the empty stream.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: m_pObjectGame asserted live.
EXE_OBJG_REL = 0x1C54    # CBaldurChitin::m_pObjectGame
EXE_CALLEE = 0x5BB810    # CInfGame::GetSoundReverbMix (forwarder)

CASE = {
    'name': 'CBaldurChitin::GetSoundReverbMix',
    'short': 'CBaldurChitin-GetSoundReverbMix',
    'exe': 0x422D20,
    'ours': ('map', '?GetSoundReverbMix@CBaldurChitin@@UAEMHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'callee': EXE_CALLEE,
        'callee_ours': ('map', '?GetSoundReverbMix@CInfGame@@QAEMHH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    obj_rel = EXE_OBJG_REL
    if side == 'ours':
        import layout
        obj_rel = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    objgame = blk_alloc(0x40)
    b = blk_alloc(8)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nSoundChannel', b, 4, 'val'),
                 ('nReverb', b + 4, 4, 'val')])
    m.set_arg('nSoundChannel', 0, struct.pack('<i', inp['chan']))
    m.set_arg('nReverb', 0, struct.pack('<i', inp['rev']))

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this + obj_rel,
                   struct.pack('<I', objgame if inp['haveobj'] else 0))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CInfGame::GetSoundReverbMix', 'kind': 'code',
                'addr': a('callee'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


W = dict(chan=7, rev=2, haveobj=True)

SETS = {
    # live: forwarder fires with receiver=objgame, args (7, 2)
    'live': dict(W),
    # different channel/reverb: flow-through on the recorded arg lanes
    'alt-live': dict(W, chan=0x21, rev=-1),
    # m_pObjectGame NULL: gate closes, no callee fires on either side
    'null': dict(W, haveobj=False),
}
