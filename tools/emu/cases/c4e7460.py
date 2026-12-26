"""emu case 0x4E7460 CImmunitiesItemEquipList::OnList(const CResRef&,
STRREF& strError, CGameEffect*& pEffect).

exe (listing-verified /tmp/task118/exe_0x4E7460.txt, 0x4E7460..0x4E74C4):
walks the embedded CPtrList from [this+4] (m_pNodeHead), node {pNext@0,
pPrev@4, data@8} with data = CImmunitiesItemEquip* {m_res@0 (8-byte CResRef),
m_error@8 STRREF, m_pEffect@0xC}; per node the resref compare is INLINED as
two dword cmps ([data+0] == [arg1], [data+4] == [arg1+4], 0x4E746F..0x4E7486);
hit: strError = [data+8] (0x4E7488..0x4E748E), pEffect = [data+0xC] virtual
CGameEffect::Copy() through vtable slot 1 (0x4E7492..0x4E749E), return TRUE;
miss (or empty head): pEffect = 0 FIRST then strError = -1 (0x4E74A9..), eax
0, `ret 0xC`.

ours (src/CImmunities.cpp:356, CImmunitiesItemEquipList : CTypedPtrList
<CPtrList, CImmunitiesItemEquip*>): identical walk through the compat CList
(head@+4, CNode {pNext@0, pPrev@4, data@8}, mfc_list.h); the resref compare
compiles to a real call to CResRef::operator== (ILT 0x409e30 ->
??8CResRef@@QBEHABV0@@Z 0x6f0c30, two dword cmps after a GetResRef call that
is a leaf `mov eax,ecx; ret` 0x6f0f30 -- reads only, no writes).  It is left
UNSTUBBED: unstubbed calls are not recorded in the stub call stream, so the
exe's inline compare and ours' call-based compare both stay invisible to the
stream compare while still reading the same planted bytes.  The hit path
calls [vtable+4] (slot 1) Copy on both sides.

Stubbed on both sides:
- CGameEffect::Copy (exe = nop pocket 0x4E74C9 inside 0x4E74C4..0x4E74CF,
  the padding between 0x4E7460 and the next function 0x4E74D0; ours =
  map-resolved ?Copy@CGameEffect@@UAEPAV1@XZ): the exe's CGameEffect::Copy
  address is not statically resolvable (no AVCGameEffect@@ RTTI, vtables go
  through ILT thunks -- same situation as c431140, whose exe-side slots
  point at a dead-code pocket inside the case function itself); the stub is
  address-hooked (pc == addr, no byte validation) so the pocket works as the
  slot target, name-matched against ours' map-resolved entry.  Virtual
  thiscall with no args: nargs 0 pop 0, per-set default ret injected so the
  [arg3] store is proven with a distinct value.

Planted per side: the 0x10-byte this (vptr 0, m_pNodeHead@+4, m_pNodeTail@+8,
m_nCount@+0xC -- exe CPtrList ctor 0x7fb239 layout, identical to
compat/mfc_list.h per c4808a0), the CNode chain, a 0x10-byte
CImmunitiesItemEquip record per node, one 8-byte CResRef argument block, and
the two out-cells (strError, pEffect) pre-filled with sentinel 0x5A5A5A5A.
Record offsets are per-side by design: exe pins 0/8/0xC (listing), ours
resolves m_res/m_error/m_pEffect LIVE via layout.our_offsets(pdb,
'CImmunitiesItemEquip').  The pEffect object is a fake block with a planted
vtable whose slot 1 is each side's Copy stub address ([obj] = vt, [vt+4] =
copy).

Sets cover: empty miss; single-node mismatch; single-node hit; half resref
match (first dword equal, second differs -- pins the full 8-byte compare);
two nodes with the second hitting (loop continuation, first node's error
must NOT leak into strError).
"""

import struct
from pathlib import Path

import layout

CASE = {
    'name': 'CImmunitiesItemEquipList::OnList',
    'short': 'CImmunitiesItemEquipList-OnList',
    'exe': 0x4E7460,
    'ours': ('map',
             '?OnList@CImmunitiesItemEquipList@@QAEHABVCResRef@@AAIAAPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'copy': 0x4E74C9,  # nop pocket 0x4E74C4..0x4E74CF (objdump)
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
    },
}

# exe CImmunitiesItemEquip offsets frozen from the listing (0x4E7474/0x4E7488/
# 0x4E7496); ours resolved live in build().
EXE_OFF = {'m_res': 0x0, 'm_error': 0x8, 'm_pEffect': 0xC}
FIELDS = ('m_res', 'm_error', 'm_pEffect')
SENTINEL = 0x5A5A5A5A


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    nodes = inp['nodes']
    this = blk_alloc(0x10)
    resblk = blk_alloc(8)          # arg1: const CResRef& (8-byte payload)
    strcell = blk_alloc(4)         # arg2: STRREF& out-cell
    objcell = blk_alloc(4)         # arg3: CGameEffect*& out-cell
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('resRef', resblk, 8, 'ref'),
                 ('strError', strcell, 4, 'ref'),
                 ('pEffect', objcell, 4, 'ref')])
    if side == 'orig':
        off = EXE_OFF
    else:
        off = {k: layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                     'CImmunitiesItemEquip')[k][0]
               for k in FIELDS}

    m.uc.mem_write(resblk, struct.pack('<II', inp['a0'], inp['a1']))
    m.uc.mem_write(strcell, struct.pack('<I', SENTINEL))
    m.uc.mem_write(objcell, struct.pack('<I', SENTINEL))

    # fake CGameEffect object + vtable (slot 1 = Copy) for the hit path
    vt = blk_alloc(0x10)
    obj = blk_alloc(0x10)
    m.uc.mem_write(vt + 4, struct.pack('<I', a('copy')))
    m.uc.mem_write(obj, struct.pack('<I', vt))

    chain = [blk_alloc(0xC) for _ in nodes]
    recs = [blk_alloc(0x10) for _ in nodes]
    for i, (nd, rc) in enumerate(zip(chain, recs)):
        m.uc.mem_write(nd, struct.pack('<III',
                                       chain[i + 1] if i + 1 < len(chain) else 0,
                                       chain[i - 1] if i > 0 else 0, rc))
        m.uc.mem_write(rc + off['m_res'], struct.pack('<II', nodes[i]['r0'],
                                                      nodes[i]['r1']))
        m.uc.mem_write(rc + off['m_error'], struct.pack('<I', nodes[i]['err']))
        m.uc.mem_write(rc + off['m_pEffect'], struct.pack('<I', obj))
    m.uc.mem_write(this, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                     chain[-1] if chain else 0, len(nodes)))
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code', 'addr': a('copy'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['copy']}, 'inline_ok': True})
    return m


SETS = {
    'empty0': dict(nodes=[], a0=0x30303152, a1=0x00003030, copy=0xEE00000),
    'miss1': dict(nodes=[dict(r0=0x11223344, r1=0x55667788, err=0x2A001)],
                  a0=0xAABBCCDD, a1=0xEEFF0011, copy=0xEE00001),
    'hit1': dict(nodes=[dict(r0=0x11223344, r1=0x55667788, err=0x2A002)],
                 a0=0x11223344, a1=0x55667788, copy=0xEE00002),
    'half': dict(nodes=[dict(r0=0x11223344, r1=0x55667788, err=0x2A003)],
                 a0=0x11223344, a1=0x55667789, copy=0xEE00003),
    'hit2': dict(nodes=[dict(r0=0x11223344, r1=0x55667788, err=0x2A004),
                        dict(r0=0xAABBCCDD, r1=0xEEFF0011, err=0x2A005)],
                 a0=0xAABBCCDD, a1=0xEEFF0011, copy=0xEE00004),
}
