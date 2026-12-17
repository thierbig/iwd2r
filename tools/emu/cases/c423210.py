"""emu case 0x423210 CBaldurChitin::AllocResObject(nType=1022) -- CResBIO.

exe (listing-verified): the case-1022 arm sits at 0x423637 (right after
the 0x423634 `ret 4` of the previous arm): `push 0x54; call 0x7FC95B`
(operator new, 84 = sizeof(CRes)+4 bytes), /GS state store 0x13, NULL
check to the shared 0x423284 fail arm, CRes::CRes 0x77E250, vtable
0x8480C8 store, `[this+0x50] = 0` (CResBIO::m_bParsed = FALSE), then
return.  vtable 0x8480C8 check: slot 0x04 = 0x423770, the scalar
deleting dtor wrapping the real dtor 0x423790 -- ours' CResBIO.h
already cites both.  ours (src/CBaldurChitin.cpp AllocResObject) gains
`case 1022: return new CResBIO();` with the same ctor body
(m_bParsed = FALSE; the exe has no stand-alone CResBIO ctor -- it is
inlined into this arm).

Waivers:
1. CRes::CRes stubbed no-op on BOTH sides (c5549d0 base-dtor
   precedent): the exe ctor builds a CCriticalSection (0x7E6C5E) and
   an IAT call through [0x8472D4] -- not runnable on a raw image.
   State-safe: every field write it makes stores zero into Machine's
   zero-filled block, its vtable stores (0x85DA70 outer, 0x848218
   CCriticalSection) are zapped by vptr_norm, and the derived
   vtable 0x8480C8 immediately overwrites the outer one.  ours'
   ctor (#binary-identical 0x77E250) is the same zeroing shape.
2. operator new stubbed `bump_new` on both sides (exe 0x7FC95B /
   ours ??2@YAPAXI@Z): identical fixed bump order -> identical
   returned block addresses, so the 'ptr' return compares equal.
3. This arm is reached with no `this` traffic (the arm never reads
   ecx), so `this` is a fresh scratch block on both sides.
"""

import struct

CASE = {
    'name': 'CBaldurChitin::AllocResObject',
    'short': 'AllocResObject-1022',
    'exe': 0x423210,
    'ours': ('map', '?AllocResObject@CBaldurChitin@@UAEPAVCRes@@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'vptr_norm': True,
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'resc': 0x77E250,
        'resc_ours': ('map', '??0CRes@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    this = blk_alloc(0x10)
    nt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nType', nt, 4, 'val')])
    m.set_arg('nType', 0, struct.pack('<i', inp['nType']))
    # CRes::CRes: CCriticalSection + IAT import inside -- see waiver 1.
    m.add_stub({'name': 'CRes::CRes', 'kind': 'code', 'addr': a('resc'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'inline_ok': True})
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    return m


SETS = {
    'bio-1022': dict(nType=1022),
}
