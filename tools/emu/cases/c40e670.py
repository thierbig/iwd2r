"""0x40E670 CAIResponseSet::Choose() -- weighted random pick.

Exe (40e670-listing): reads m_weightTotal at this+0x1C; when nonzero
`call rand 0x7e8160; cdq; idiv esi` (remainder = pick; rand() is nonnegative
so the remainder sign never matters), else pick = 0 with no call.  Then
walks the outer CPtrList head at this+4: per node `movsx ebx, word [data]`
(SIGNED weight), `mov ecx, [ecx]` next, `add esi, ebx` accum, `inc edi`
1-based index, and the hit test `cmp edx, esi; jle` (signed, pick <= accum)
stores `mov word [data+2], di` (m_responseNum WORD) and returns data; the
list ending first leaves eax = 0.

Ours (src/CAIResponse.cpp:168): the same body --
`LONG trigger = m_weightTotal != 0 ? rand() % m_weightTotal : 0;` then
GetHeadPosition/GetNext over m_responseList, `accum += m_weight` (SHORT
promoted signed), `responseNum++`, `trigger <= accum` ->
`m_responseNum = responseNum; return response;`, NULL at the end.  ours'
rand is the compat ?iwd2r_rand@@YAHXZ (Choose's ILT 0x4087d3 jumps to
0x902580); GetHeadPosition/GetNext run natively out of mfc_list.obj and
only read the 12-byte nodes.

Fixture: the CAIResponse blocks are preseed_heap blocks (HEAP lane --
final_state replays them, so the m_responseNum store is a compared byte),
planted with weight WORD at +0, a 0xBEEF sentinel at +2 (a hit overwrites
it with the index, a miss leaves it), unused inner list zeroed.  The outer
nodes are blk-arena 'other' lane (structure invisible; the ret pointer and
the heap bytes carry the verdict).  The rand stub returns the set's pick
via default {'ret'} (c4029f0 recipe) on BOTH machines; sets where
weightTotal == 0 never call it.

Sets cover: zero total (no rand call, pick 0 still selects the first
positive response), pick-first, pick-second (first accum under trigger),
the exact boundary trigger == accum (signed jle), walk-off-end NULL (no
m_responseNum store), negative weights (movsx: a leading -5 skips resp0 at
trigger 0), empty list NULL with rand already consumed, and a negative
m_weightTotal (idiv vs C % on a negative divisor, remainder still
nonnegative).
"""

import struct

CASE = {
    'name': 'CAIResponseSet::Choose()',
    'short': 'CAIResponseSet::Choose',
    'exe': 0x40E670,
    'ours': ('map', '?Choose@CAIResponseSet@@QAEPAVCAIResponse@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIResponseSet',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # CAIResponse blocks in the HEAP lane: weight WORD +0, m_responseNum
    # WORD +2 (0xBEEF sentinel -- hit overwrites, miss leaves), inner list
    # +8..+0x24 unused by Choose.
    weights = inp['weights']
    resps = []
    for w in weights:
        body = struct.pack('<HH', w & 0xFFFF, 0xBEEF) + b'\0' * 0x20
        resps.append(m.preseed_heap(0x24, body, 0))

    # outer CPtrList: 12-byte nodes in the blk arena, this header 7 dwords,
    # m_weightTotal LONG at +0x1C (signed -- the negative-total set feeds -7)
    nodes = [blk_alloc(12) for _ in resps]
    for i, r in enumerate(resps):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(nodes[i], struct.pack('<III', nxt, prv, r))
    head = nodes[0] if resps else 0
    tail = nodes[-1] if resps else 0
    m.uc.mem_write(this, struct.pack('<7I', 0, head, tail, len(resps),
                                     0, 0, 10))
    m.uc.mem_write(this + 0x1C, struct.pack('<i', inp['total']))
    # Machine.__init__ zeroed 'this' and snapshotted before planting, so
    # re-snapshot: the planted list IS the initial state (c40e5d0 recipe).
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # rand(): no args, cdecl; the set's pick comes back through default ret
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['rand']}})
    return m


SETS = {
    # zero total: no rand call on either side, pick 0 still hits resp0
    'weight-total-zero': dict(total=0, rand=0, weights=[5, 7]),
    # plain pick-first: trigger 2 <= 5
    'pick-first': dict(total=100, rand=2, weights=[5, 7]),
    # pick-second: trigger 5 > 3, then <= 12
    'pick-second': dict(total=100, rand=5, weights=[3, 9]),
    # exact boundary: trigger == accum (signed jle takes the hit)
    'exact-boundary': dict(total=100, rand=7, weights=[7]),
    # walk-off-end: trigger 50 never reached -> NULL, +2 stays 0xBEEF
    'walk-off-end': dict(total=100, rand=50, weights=[1]),
    # negative weights: movsx -5 keeps accum -5 < trigger 0 -> resp1
    'negative-weights': dict(total=100, rand=0, weights=[-5, 9]),
    # empty list: rand consumed, head NULL -> NULL
    'empty-list': dict(total=50, rand=10, weights=[]),
    # negative total: 15 % -7 == 1 both ways (idiv remainder sign = dividend)
    'negative-total': dict(total=-7, rand=15, weights=[3]),
}
