"""emu case 0x4E7340 CSelectiveBonusList::operator=(const CSelectiveBonusList&).

exe (listing /tmp/task202/4E7340.txt, 0x4E7340..0x4E73D0): EH frame
(fs-only, dropped by keep()), arg `other` reloaded from the stack,
walks the source CPtrList from [other+4] (m_pNodeHead), node
{pNext@0, pPrev@4, data@8} with data = CSelectiveBonus* (0x40 bytes,
m_type CAIObjectType @0, m_bonus LONG @0x3C).  Per node: `push 0x40;
call 0x7FC95B` (operator new import, 0x4E736D..0x4E736F, caller cleans
`add esp,4` @0x4E7374), NULL-guard `test esi,esi; je 0x4E73A6`;
0x4E7389: `mov ecx,[0x8C1758]; mov [esi],ecx` (VC6 empty-CString init
of the new node's m_type.m_str -- an exe-image pointer, zapped by
vptr_norm), then `push ebp; mov ecx,esi; call 0x40B6E0`
(CAIObjectType::Set(recv=new m_type, arg=&src m_type) @0x4E7399 --
the exe INLINES the CSelectiveBonus copy ctor down to Set + the m_bonus
store), `mov edx,[ebp+0x3C]; mov [esi+0x3C],edx` (m_bonus, 0x4E739E).
Then `push esi; mov ecx,ebx; call 0x7FBE4E` (CPtrList::AddTail,
recv=this @0x4E73B3).  Loop on the node pointer; `mov eax,ebx; ret 4`
(returns this).

ours (src/CImmunities.cpp:321): same walk, `AddTail(new
CSelectiveBonus(*pBonus))` -- ours CALLS the real copy ctor
??0CSelectiveBonus@@QAE@ABV0@@Z (the source NOTE "Inlined." documents
that the exe inlines it), whose internals are the same contracts
(CAIObjectType default ctor -> CString ctor, CAIObjectType::Set,
m_bonus store).

Fixture doctrine (c403fb0): the copy's callees and the list/new
contracts are out-of-scope contracts stubbed under shared names on BOTH
sides -- operator new (__cdecl, caller cleans), CPtrList::AddTail
(thiscall pop 4), CAIObjectType::Set (thiscall pop 4), plus ours-only
inline_ok construction stubs (CAIObjectType/CString default ctors
inside the real ours copy ctor).  operator new hands back scripted
per-call block pairs (rets [nb1, nb2]) so each iteration copies into a
fresh 0x40-byte block; blocks are pre-zeroed so the exe's
empty-CString init at new+0 is only a vptr_norm-zapped event, and ours'
inline_ok ctor stubs write nothing -- final states match.

Planted per side: the 0x10-byte this (vptr 0, head@+4, tail@+8,
count@+0xC), the source chain (0..2 nodes), one 0x40-byte source
CSelectiveBonus per node with a distinctive m_bonus at +0x3C (m_type
content is never read: Set is stubbed).  Heap addresses land at
identical pool offsets on both sides (same alloc order), so the
returned `this` compares too ('returns': 'u32').

Sets: two-node plain copy; empty source (loop skipped, this untouched,
still returns this); two-node extreme/negative m_bonus values.
"""

import struct

CASE = {
    'name': 'CSelectiveBonusList::operator=',
    'short': 'CSelectiveBonusList-op=',
    'exe': 0x4E7340,
    'ours': ('map', '??4CSelectiveBonusList@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,   # exe [0x8C1758] empty-CString init at new+0
    'returns': 'u32',
    'extra': {
        'new_orig': 0x7FC95B,    # exe operator new import thunk
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'set_orig': 0x40B6E0,    # exe CAIObjectType::Set (field copy)
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),
    },
}

THIS_SIZE = 0x10
BONUS_SIZE = 0x40
BONUS_OFF = 0x3C          # exe m_bonus store 0x4E739E..0x4E73A1


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    nb1 = blk_alloc(BONUS_SIZE)          # operator::new rets[0]
    nb2 = blk_alloc(BONUS_SIZE)          # operator::new rets[1]
    src = blk_alloc(THIS_SIZE)           # arg: const CSelectiveBonusList&
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    s1 = blk_alloc(BONUS_SIZE)
    s2 = blk_alloc(BONUS_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('other', src, THIS_SIZE, 'ref')])

    nodes = [(n1, s1, inp['b1']), (n2, s2, inp['b2'])][:inp['n']]
    for i, (node, sb, bonus) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, sb))
        # m_type content never read (Set stubbed); m_bonus distinctive
        m.uc.mem_write(sb + BONUS_OFF, struct.pack('<i', bonus))
    head = nodes[0][0] if nodes else 0
    m.uc.mem_write(src, struct.pack('<II', 0, head))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'operator::new',
                'addr': addrs['new_' + which], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': [nb1, nb2]})
    m.add_stub({'name': 'CPtrList::AddTail',
                'addr': addrs['addtail_' + which], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set',
                'addr': addrs['set_' + which], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side != 'orig':
        # ours-only construction calls inside the real copy ctor; the exe
        # inlines them (vptr_norm drops the [0x8C1758] store).  The default
        # ctor takes 11 constant pushes (44 bytes) in ours.
        m.add_stub({'name': 'CAIObjectType::ctor',
                    'addr': addrs['objctor_ours'], 'conv': 'thiscall',
                    'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::ctor',
                    'addr': addrs['cstrctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    'plain2': dict(n=2, b1=3, b2=0x2B),
    'empty0': dict(n=0, b1=0, b2=0),
    'extreme': dict(n=2, b1=-1, b2=0x7FFFFFFF),
}
