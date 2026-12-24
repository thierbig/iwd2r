"""0x47BB90 CGameAreaNotes::Marshal(BYTE**& pArea, DWORD& cnt) -> void.
exe 0x47BB90: thiscall; [esp+4]=&pArea, [esp+8]=&cnt.  Head gate
mov eax,[ecx+0x24] (m_areaNoteList.m_pNodeHead; empty -> ret 8);
walk nodes {+0 pNext, +4 pPrev, +8 value}: memcpy(*pArea + cnt, note,
sizeof(CAreaUserNote)=0x34) as rep movsd 0xD dwords, then
[&cnt] += 0x34, until pNext == 0.
ours 0x53C690 is the same shape (head [ecx+0x24], ret 8) but the copy
is 3x movups xmm + a dword tail -- same 0x34 bytes, different store
granularity, so copy sets may demote to EQUAL(state).
No callees on either side (memcpy fully inlined) -- stub-free case.
Sets: empty / one / three / three-rev."""
import struct
from pathlib import Path

EXE_HEAD = 0x24
EXE_COUNT = 0x2C

SETS = {
    'empty': dict(n=0, cnt0=0x0),
    'one': dict(n=1, cnt0=0x8),
    'three': dict(n=3, cnt0=0x10),
    'three-rev': dict(n=3, cnt0=0x0, rev=True),
}

CASE = {
    'name': 'CGameAreaNotes::Marshal',
    'short': 'CGameAreaNotes::Marshal',
    'exe': 0x47BB90,
    'ours': ('map', '?Marshal@CGameAreaNotes@@QAEXAAPAPAEAAI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    # Reference-arg chain: cellA = &pArea (BYTE** var), cellB = the
    # BYTE* it points at, dst = *pArea buffer, cellC = &cnt var.
    cellA = blk_alloc(4)
    cellB = blk_alloc(4)
    cellC = blk_alloc(4)
    dst = blk_alloc(0x120)
    nnodes = [blk_alloc(12) for _ in range(inp['n'])]
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pArea', cellA, 4, 'ref'), ('cnt', cellC, 4, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CGameAreaNotes')
        head = oc['m_areaNoteList'][0] + 4
        count = oc['m_areaNoteList'][0] + 0xC
    else:
        head, count = EXE_HEAD, EXE_COUNT

    # Note blobs on the heap lane so their pre-run content is compared;
    # 0x33 content bytes + the preseed refcount byte fill the 0x34
    # reservation (c47be80 shape).
    blobs = []
    for i in range(inp['n']):
        content = bytes([((i + 1) * 0x41 + k) & 0xFF for k in range(0x33)])
        blobs.append(m.preseed_heap(0x34, content, 0))

    chain = nnodes + [0]
    for i, node in enumerate(nnodes):
        prev = nnodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], prev,
                                         blobs[i] & 0xFFFFFFFF))
    m.uc.mem_write(this + head,
                   struct.pack('<I', nnodes[0] if nnodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', inp['n']))
    m.uc.mem_write(cellA, struct.pack('<I', cellB))
    m.uc.mem_write(cellB, struct.pack('<I', dst))
    m.uc.mem_write(cellC, struct.pack('<I', inp['cnt0']))
    return m
