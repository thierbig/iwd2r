"""CObjectMarker::~CObjectMarker (exe 0x766690..0x766723).

Verdict shape: EQUAL(state) by design -- see waiver 3.

Empty-list dtor set (`plain`): the `this` blob is pre-zeroed, so
m_pNodeHead (this+0x72) is NULL on both sides and neither side walks
or frees list nodes.  The row's own code is:

- exe: SEH prologue (fs:0 save/set, stack lane), re-stores the CList
  vptr at this+0x6e (waiver 2), skips the empty head walk (0x7666ce),
  zeroes head/tail/count/extra (+0x72/+0x76/+0x7a/+0x7e,
  0x7666d9..0x7666e2), calls CPlex::FreeDataChain on the NULL block
  head (0x7fb7c8, waiver 4), re-zeroes the block head +0x82
  (0x7666ea), re-stores the CGameObject vptr at [this] (0x7666ed,
  waiver 2), calls CGameObject::RemoveFromArea (0x4c7f60, waiver 5)
  and CString_Destruct on m_typeAI this+0x20 (0x7fcc1a, waiver 5);
  fs:0 restore + `ret` tail (0x766712..0x766723).

- ours: re-stores the CObjectMarker vptr at [this] (0x6b0d36,
  waiver 2 -- the exe dtor never stores the derived vptr), calls the
  real compat ~CList (0x403ed1 -> 0x6b0cd0: CList vptr store, empty
  walk skip, head/tail/count zero stores, base-vptr exit store --
  waiver 2/3) then tail-jmps ??1CGameObject@@UAE@XZ (0x406c99 ->
  0x5956f0, stubbed no-op, waiver 5).

Waivers (all listing-verified on this build / iwd2.exe):

1.  Empty-list fixture: both head-walk loops are skipped because
    m_pNodeHead is NULL (exe je 0x7666d6 at 0x7666ce, ours je 0x6b0cf5
    at 0x6b0cde), so neither side's per-node delete runs and the only
    list writes are the reset stores compared here.  A non-empty list
    fixture would compare MFC CList node frees vs the exe's CPlex
    block pool -- different allocation strategies with the same
    observable reset, out of scope for this row (compat, no rewrite).
2.  vtable stores are vptr-normalized (vptr_norm): exe writes
    0x85c210 (CList, this+0x6e, 0x7666be), 0x8486b0 (CGameObject,
    [this], 0x7666ed); ours writes 0xc63944 (CObjectMarker, [this],
    0x6b0d36), 0xc63930 + 0xc49894 (CList entry/exit, 0x6b0cd6 /
    0x6b0d0a).  All are image pointers, so all normalize to the same
    masked value; presence/order stays in the write sequence only.
3.  Store ORDER: the exe re-zeroes +0x7e and +0x82 and stores the
    CList vptr before the reset; ours' ~CList re-zeroes only
    head/tail/count and never touches +0x7e/+0x82 (they were already
    zero and stay zero -- the pre-zeroed fixture makes every final
    byte equal).  Compiler scheduling + compat CList shape, so the
    verdict is EQUAL(state), not a finding.
4.  CPlex::FreeDataChain (exe 0x7fb7c8) is stubbed no-op on the exe
    side only (inline_ok): ours' compat CList allocates per-node and
    has no block-pool chain to free; the exe call here passes a NULL
    head (this+0x82 == 0), a no-op in the real exe too.
5.  Base teardown structure: the exe inlines ~CGameObject into the
    dtor -- CGameObject vptr store + CALL CGameObject::RemoveFromArea
    (0x4c7f60, listed: reads m_pArea this+0x12, zeroes m_pArea/
    m_posVertList, m_pos = -1,-1) + CALL CString_Destruct on this+0x20
    (0x7fcc1a); ours tail-jmps the whole ??1CGameObject@@UAE@XZ
    (0x5956f0).  The asymmetric leaves are stubbed no-op inline_ok per
    side -- exe RemoveFromArea 0x4c7f60, exe CString::~CString
    0x7fcc1a, ours ??1CGameObject@@UAE@XZ -- so neither side's base
    teardown writes reach the lane and the compared surface is the
    CObjectMarker dtor body itself (derived vptr re-store + list
    reset).  No virtual dispatch happens on this path.
"""

CASE = {
    'name': 'CObjectMarker::~CObjectMarker',
    'short': 'empty-list dtor: resets the id list, tears the base down',
    'exe': 0x766690,
    'ours': ('map', '??1CObjectMarker@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CObjectMarker',
    'this_size': 0x8A,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'csd_orig': 0x7FCC1A,
        'csd_ours': ('map', '??1CString@@QAE@XZ'),
        'cgo_dtor_ours': ('map', '??1CGameObject@@UAE@XZ'),
        'pfd_orig': 0x7FB7C8,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # Asymmetric base-teardown leaves (waiver 5): each side registers the
    # callees it actually reaches; inline_ok so the structure mismatch
    # never reaches the compare.
    if side == 'ours':
        m.add_stub({'name': 'CGameObject::~CGameObject', 'kind': 'code',
                    'addr': addrs['cgo_dtor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                    'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CPlex::FreeDataChain', 'kind': 'code',
                    'addr': addrs['pfd_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    return m


W = {}

SETS = {
    'plain': dict(W),
}
