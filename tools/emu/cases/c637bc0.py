"""0x637BC0 CScreenJournal::CancelEngine -- differential emu case.

The exe runs a tail-pop loop: read m_lPopupStack.m_pNodeTail ([esi+0x44e]),
read the node's data ([eax+8], the CUIPanel*), and while both are non-NULL
call OnCancelButtonClick (0x637B50) and jump back.  Ours spells the same
loop as `while (GetTopPopup() != NULL) OnCancelButtonClick();` with
GetTopPopup (0x636EA0) folding the exe's two tests into its ternary.

The first draft of this case pinned the list empty, so every set stopped
before the loop body and the live body (637bcd/637bd4/637bdb) was NOT
TESTED.  These sets plant a real-shaped node chain and drive one / two
full rounds on both sides:

- OnCancelButtonClick is a seam stub on both sides whose action performs
  the RemoveTail side effect the real callee has (tail <- tail->pPrev,
  count--) and returns 0: the loop cannot terminate unless the callee
  actually pops, and a stub without the mutation would hang both sides
  alike.  The callee's own behaviour is covered by c637B50 (6/6 blocks
  EQUAL); GetTopPopup runs for real on the ours side (the exe inlines
  it, so there is nothing to stub there) over the same planted cells.
- the chain is planted as raw cells at per-side offsets (exe literals:
  list base 0x446, head 0x44a, tail 0x44e, count 0x452; ours via
  layout.nested_offset on the build PDB), node = {pNext, pPrev, data}
  with data at +8, matching compat/mfc_list.h; a depth-0 set keeps the
  empty-list exit covered.

Result: all 6 basic blocks of the original are reached (the first
draft reached 2 of 6), with the call lane proving the round count --
calls 1/1 and 2/2 (orig/ours) on the one-/two-round sets, receivers
equal, final state equal.
"""
import world
from struct import pack, unpack

CASE = dict(world.case(0x637BC0, 31, 'CScreenJournal', 'CScreenJournal::CancelEngine'),
            this_size=0x800,
            extra={'chitin_orig': 0x8CF6DC,
                   'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
                   'base_orig': 0x8CF6D8,
                   'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
                   'cancel_orig': 0x637B50,
                   'cancel_ours': 'CScreenJournal::OnCancelButtonClick'})


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)

    # field offsets: exe literals / live build-PDB offsets
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_head = layout.nested_offset(pdb, 'CScreenJournal', ('m_lPopupStack', 'm_pNodeHead'))
        off_tail = layout.nested_offset(pdb, 'CScreenJournal', ('m_lPopupStack', 'm_pNodeTail'))
        off_cnt = layout.nested_offset(pdb, 'CScreenJournal', ('m_lPopupStack', 'm_nCount'))
    else:
        off_head, off_tail, off_cnt = 0x44a, 0x44e, 0x452

    depth = inp['depth']
    node1 = blk_alloc(0x10)
    node2 = blk_alloc(0x10)
    panel = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    m.set_this(0, pack('<I', 0) * (size // 4))
    if depth >= 1:
        m.uc.mem_write(node1, pack('<III', 0, 0, panel))
    if depth >= 2:
        m.uc.mem_write(node2, pack('<III', node1, node1, panel))
    m.uc.mem_write(this + off_head, pack('<I', node1 if depth >= 1 else 0))
    m.uc.mem_write(this + off_tail, pack('<I', node2 if depth >= 2 else (node1 if depth >= 1 else 0)))
    m.uc.mem_write(this + off_cnt, pack('<I', depth))

    def cancel(_m, a):
        recv = a[0]
        tail = unpack('<I', m.uc.mem_read(recv + off_tail, 4))[0]
        cnt = unpack('<I', m.uc.mem_read(recv + off_cnt, 4))[0]
        if tail:
            prev = unpack('<I', m.uc.mem_read(tail + 4, 4))[0]
            m.uc.mem_write(recv + off_tail, pack('<I', prev))
        m.uc.mem_write(recv + off_cnt, pack('<I', max(cnt - 1, 0)))
        return 0, ['this']

    m.add_stub({'name': 'CScreenJournal::OnCancelButtonClick', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'action': cancel})
    return m


SETS = {
    'empty': dict(depth=0),
    'one-round': dict(depth=1),
    'two-rounds': dict(depth=2),
}
