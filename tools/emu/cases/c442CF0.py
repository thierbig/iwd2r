"""Case 0x442CF0: CChatBuffer::UpdateTextDisplay (exe) vs the port.

exe 0x442CF0 / ours ?UpdateTextDisplay@CChatBuffer@@QAEHPAVCUIControlTextDisplay@@H@Z
(0x49ab60).  int thiscall ret 8 (pDC, nCount): assert pDC non-null
(exe UtilAssert 0x780c00 reason 0xba; ours 0x4069ec -> 0x815be0
reason 0x40 -- noreturn, unreachable here because pDC is planted
non-null in every set), then display = min(m_nMessageCount - nCount,
list count) (exe cmp/jge 0x442d21-25; ours cmovge), skip =
count - display, fetch the skip-th node (exe CALLS CObList::FindIndex
0x7fb6c0; ours INLINES the same head+pNext walk), then for each node
from there: DisplayString(pDC; node->data, RGB 0xdca06e, arg3, FALSE)
-- exe 0x442d70 call 0x442d53, push order arg4..arg1; ours the SAME
push order through thunk 0x41afa0 -> 0x80fe00 -- and return
m_nMessageCount.

Seam decisions:
1.  DisplayString is a COMPARED call pair under one name with every
    arg compared: node->data pointer (node+8, identical heap layout
    both sides), the 0xdca06e RGB literal, arg3 and FALSE.  arg3 on
    the exe side is mov ecx,[0x84c960] -- the .data initial is
    0xFFFFFFFF (read from the mapped image) -- and ours pushes the
    literal -1; the static is seeded 0xFFFFFFFF explicitly so the
    arg comparison is deterministic.
2.  FindIndex is an EXE-ONLY inline_ok stub: ours inlines the
    identical walk (reads only, no writes), so a compared pair is
    impossible; the stub serves the set's expected node so the
    display loop starts in the same place both sides.
3.  UtilAssert (reason 0xba exe vs 0x40 ours -- different assert-site
    numbers and text pointers, not a semantic difference) is
    inline_ok on both sides and unreachable by the fixture: pDC is
    planted non-null in every set.
4.  ours carries two dead defensive guards after the skip
    computation (js / cmp,jge -- skip = count - min(count, v1) is
    always 0 <= skip < count after the jle guard).  Neither side
    writes memory in the guard region, so they are stream-invisible.
5.  SEH (exe) and /GS cookie + SEH frame (ours) are TIB/stack
    traffic, exempt from the compare.

Fixture: this blob 0x20 (list head +4 / tail +8 / count +0xC /
m_nMessageCount +0x1C, same offsets both sides per the row-1/2
listings), a two-node chain node1 -> node2 -> NULL with CStringData
blobs d1/d2 (+12 = m_pchData, row-1 convention), pDC passed as a
self-pointing 'val' cell (only tested non-null, then used as the
DisplayString ecx for the action-less stub).  Sets drive: both
messages displayed (skip 0), one message displayed (skip 1), and the
nothing-new jle tail (m_nMessageCount - nCount == 0 -> return early).
"""

import struct

EXE_FINDINDEX = 0x7FB6C0      # CObList::FindIndex (exe-only call site 0x442d30)
EXE_DISPLAYSTRING = 0x442D70
EXE_UTILASSERT = 0x780C00
EXE_STATIC_COLOR = 0x84C960   # arg3 static; .data initial 0xFFFFFFFF

CASE = {
    'name': 'CChatBuffer::UpdateTextDisplay',
    'short': 'display the messages arrived since nCount on pDC',
    'exe': 0x442CF0,
    'ours': ('map',
             '?UpdateTextDisplay@CChatBuffer@@QAEHPAVCUIControlTextDisplay@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CChatBuffer',
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'extra': {
        'ds_orig': EXE_DISPLAYSTRING,
        'ds_ours': ('map',
                    '?DisplayString@CUIControlTextDisplay@@QAEPAU__'
                    'POSITION@@ABVCString@@IHE@Z'),
        'fi_orig': EXE_FINDINDEX,
        'ua_orig': EXE_UTILASSERT,
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cdc = blk_alloc(0x10)        # pDC 'val' cell (self-pointing)
    cnc = blk_alloc(0x10)        # nCount 'val' cell
    n1 = blk_alloc(0x10)         # head node
    n2 = blk_alloc(0x10)         # tail node
    d1 = blk_alloc(0x20)         # node1's CStringData
    d2 = blk_alloc(0x20)         # node2's CStringData
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pdc', cdc, 4, 'val'), ('ncount', cnc, 4, 'val')])
    m.uc.mem_write(cdc, pack('<I', cdc))
    m.uc.mem_write(cnc, pack('<i', inp['ncount']))
    m.uc.mem_write(d1, pack('<iii', 1, 4, 4) + b'hai\0')
    m.uc.mem_write(d2, pack('<iii', 1, 4, 4) + b'bai\0')
    m.uc.mem_write(n1 + 0, pack('<I', n2))
    m.uc.mem_write(n1 + 4, pack('<I', 0))
    m.uc.mem_write(n1 + 8, pack('<I', d1 + 12))
    m.uc.mem_write(n2 + 0, pack('<I', 0))
    m.uc.mem_write(n2 + 4, pack('<I', n1))
    m.uc.mem_write(n2 + 8, pack('<I', d2 + 12))
    # this blob: list head +4 / tail +8 / count +0xC / mcount +0x1C
    m.uc.mem_write(this + 4, pack('<I', n1))
    m.uc.mem_write(this + 8, pack('<I', n2))
    m.uc.mem_write(this + 0xC, pack('<i', inp['count0']))
    m.uc.mem_write(this + 0x1C, pack('<i', inp['mcount0']))
    if side == 'orig':
        # arg3 static: seed the .data initial so the compared arg is
        # deterministic (ours pushes the same -1 as a literal)
        m.uc.mem_write(EXE_STATIC_COLOR, pack('<i', -1))

    # the node FindIndex(skip) must return (exe-side walk result)
    new = min(inp['count0'], inp['mcount0'] - inp['ncount'])
    skip = inp['count0'] - new
    find = n2 if skip >= 1 else n1

    # DisplayString: compared call pair, every arg compared
    m.add_stub({'name': 'DisplayString', 'kind': 'code',
                'addr': addrs['ds_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None] * 5,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CObList::FindIndex', 'kind': 'code',
                'addr': addrs['fi_orig'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'inline_ok': True, 'default': {'ret': find}})
    m.add_stub({'name': 'UtilAssert', 'kind': 'code',
                'addr': addrs['ua_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [None] * 5,
                'inline_ok': True, 'default': {'ret': 0}})
    return m


SETS = {
    # both messages new: skip 0 -> FindIndex = head, 2 DisplayString
    # calls (d1 then d2), return mcount 2
    'utd-full': dict(count0=2, mcount0=2, ncount=0),
    # one message new: v1 = 1 -> display = min(2,1) = 1, skip 1 ->
    # FindIndex = node2, 1 DisplayString call (d2), return 2
    'utd-skip1': dict(count0=2, mcount0=2, ncount=1),
    # nothing new: v1 = 0 -> the jle tail, 0 calls, return mcount 1
    'utd-none': dict(count0=2, mcount0=1, ncount=1),
    # count < v1: display = min(1,30) = 1 (the other cmov arm), skip 0,
    # 1 call, return 30
    'utd-cap': dict(count0=1, mcount0=30, ncount=0),
}
