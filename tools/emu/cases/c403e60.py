"""0x403E60 CAIAction::Decode(CGameAIBase*).

Pure forwarder: esi = this, edi = arg0 (CGameAIBase*), then three
thiscall calls of CAIObjectType::Decode 0x40B880 with receivers
this+2 / this+0x3E / this+0x7A (m_actorID / m_acteeID / m_acteeID2)
and the same ai pointer, then pop edi; pop esi; ret 4.  Ours
(0x46B470) is the same three-call forwarder into
?Decode@CAIObjectType@@QAEXPAVCGameAIBase@@@Z with identical
receivers (edi+2 / +0x3E / +0x7A).

CAIObjectType::Decode runs as a stub pair on both sides (same call
count -> compared).  Its per-call return values are scripted
[0x11, 0x22, 0x33] -- consumed in order by the same hook on both
sides, so the recorded stream proves the three receivers are visited
in the same order.  The ai pointer itself is planted as an identical
literal both sides and left unmasked (witness: both sides forward the
same pointer).  The stub writes nothing, so both sides leave the
this blk (planted with 0x5A markers) untouched -- any real-code stray
store would show as a state mismatch.

Fixture: this blk 0xD6 markers; ai = planted per set (val arg).

Expected verdict: EQUAL per set -- no writes, identical stub-call
streams, ret 0.  Driven: three distinct ai pointer literals (0,
stack-region marker, image-region marker).  Not driven: Decode
internals (covered by CAIObjectType cases), exe SEH unwind.
"""

import struct

CASE = {
    'name': 'CAIAction::Decode',
    'short': 'Decode: forward ai to the three member Decode calls',
    'exe': 0x403E60,
    'ours': ('map', '?Decode@CAIAction@@QAEXPAVCGameAIBase@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',           # both sides return 0 (void fn)
    'extra': {
        'decode_orig': 0x40B880,     # CAIObjectType::Decode(CGameAIBase*)
        'decode_ours': ('map',
                        '?Decode@CAIObjectType@@QAEXPAVCGameAIBase@@@Z'),
    },
}

SETS = {
    'ai-null': dict(ai=0),
    'ai-marker': dict(ai=0x10020100),
    'ai-marker2': dict(ai=0x10020104),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xD6)
    ablk = blk_alloc(4)          # ai pointer cell (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xD6,
                [('ai', ablk, 4, 'val')])
    m.set_arg('ai', 0, struct.pack('<I', inp['ai']))
    m.uc.mem_write(this, b'\x5a' * 0xD6)

    m.add_stub({'name': 'CAIObjectType::Decode',
                'addr': addrs['decode_' + ('orig' if side == 'orig'
                                           else 'ours')],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None],
                'rets': [0x11, 0x22, 0x33]})
    return m
