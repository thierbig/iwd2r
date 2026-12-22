"""Emulation case for exe CAIGroup::Remove(CGameSprite*) 0x406210.

Unfiles a sprite from the group.  Exe body (Ghidra 406210.c, ~11 instrs):

- `[this+2] = 1` (m_groupChanged, dword store);
- if `[spr+0x5586] != 0` (CGameSprite::m_groupPosition): `push eax;
  call 0x7FB3E3` = CPtrList::RemoveAt(POSITION) on the m_memberList
  embedded at this+6, then `[this+2] = 1` again;
- `[spr+0x5586] = 0`.

Ours (src/CAIGroup.cpp:1028) is line-for-line the same: m_groupChanged =
TRUE twice bracketing m_memberList.RemoveAt(slot), slot = NULL.  This is
the twin of the inline block exe Add 0x406110 expands (c406110 case, whose
docstring cites this exact "NOTE: Uninline" relationship).

Stubs.
1.  CPtrList::RemoveAt: exe-only call at 0x7FB3E3 -- ours' compat
    mfc_list.h inlines the body.  Stubbed with the stock 'remove_at'
    action (machine.py models the MFC unlink + count--) on the exe side,
    inline_ok True (dropped from the compared call sequence since ours
    has no call).  The slot store is proven behaviorally: remove_at
    fires on the planted POSITION.
2.  ours' inline RemoveAt frees the planted 0xC node through real MSVCRT
    sized delete ??3@YAXPAXI@Z -> ucrt free -> unmapped HeapFree import;
    the exe seam keeps the node free unrecorded, so ours' delete is a
    single-side no-op stub (inline_ok drops its record).
3.  m_groupChanged and the sprite slot are compared via final state on
    this + a 0x5590 sprite blob (slot 0x5586 planted per set).  Live
    layout: ours CAIGroup m_groupChanged==2,
    ('m_memberList','m_pNodeHead')==0xA, ('m_memberList','m_nCount')==0x12,
    CGameSprite m_groupPosition==0x5586.

Sets: stale (slot = the one node -> RemoveAt fires, list empties),
stale-mid (two nodes, slot = tail -> tail rewires to n0, count 1),
no-slot (slot NULL -> RemoveAt skipped, m_groupChanged still stored).
"""
import struct

CASE = {
    'name': 'CAIGroup::Remove(CGameSprite*)',
    'short': 'Remove unfiles a sprite: RemoveAt on the planted POSITION',
    'exe': 0x406210,
    'ours': ('map', '?Remove@CAIGroup@@QAEXPAVCGameSprite@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIGroup',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'ra_orig': 0x7FB3E3,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
}

EXE_GROUPCHANGED = 0x2
EXE_HEAD = 0xA    # m_memberList.m_pNodeHead
EXE_TAIL = 0xE    # m_memberList.m_pNodeTail
EXE_COUNT = 0x12  # m_memberList.m_nCount
EXE_SLOT = 0x5586  # CGameSprite::m_groupPosition

SETS = {
    'stale':    {'nnodes': 1, 'slot': 'n0'},
    'stale-mid': {'nnodes': 2, 'slot': 'n1'},
    'no-slot':  {'nnodes': 2, 'slot': None},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    spr = blk_alloc(0x5590)  # spans slot 0x5586
    nodes = [blk_alloc(0xC) for _ in range(inp.get('nnodes', 0))]

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pSprite', spr, 4, 'val')])
    m.set_arg('pSprite', 0, pack('<I', spr))

    # list state: chain n0..nN, head/tail/count planted
    slot_key = inp.get('slot')
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, pack('<III', nxt, prv, 0x500 + i))
    if nodes:
        m.uc.mem_write(this + EXE_HEAD, pack('<I', nodes[0]))
        m.uc.mem_write(this + EXE_TAIL, pack('<I', nodes[-1]))
        m.uc.mem_write(this + EXE_COUNT, pack('<i', len(nodes)))
    slot = nodes[int(slot_key[1])] if slot_key else 0
    m.uc.mem_write(spr + EXE_SLOT, pack('<I', slot))

    # live-layout claims, ours side only
    if side != 'orig':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CAIGroup')['m_groupChanged'][0] \
            == EXE_GROUPCHANGED
        assert layout.nested_offset(pdb, 'CAIGroup',
                                    ('m_memberList', 'm_pNodeHead')) == EXE_HEAD
        assert layout.nested_offset(pdb, 'CAIGroup',
                                    ('m_memberList', 'm_nCount')) == EXE_COUNT
        assert layout.our_offsets(pdb, 'CGameSprite')['m_groupPosition'][0] \
            == EXE_SLOT

    # exe-only RemoveAt: inline_ok (ours inlines the body), stock
    # 'remove_at' performs the unlink + count-- against ECX's list
    m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                'addr': addrs['ra_orig'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'arg_masks': [None, None],
                'action': 'remove_at'})
    if side == 'ours':
        # ours' inline RemoveAt frees the 0xC node through real MSVCRT
        # sized delete -> ucrt free -> unmapped HeapFree import; the exe
        # seam keeps the node free unrecorded, so ours' delete is a
        # single-side no-op stub (inline_ok drops its record)
        m.add_stub({'name': 'operator delete(void*,size_t)', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
