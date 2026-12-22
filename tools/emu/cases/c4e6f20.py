"""emu case 0x4E6F20 CImmunitiesAIType::operator=(const...&).

exe (listing /tmp/t199/d_4E6F20.txt, 57 instrs): SEH frame (fs:[0]
install/restore -- excluded from the compared state, ours has none);
esi = [arg+4] = other's list head; per node with ebx = [node+8] (the
source CAIObjectType*): `push 0x3c / call 0x7FC95B` (operator new, 60
bytes), then push 10 args (9x edi=0, one -1) `mov ecx, eax /
call 0x40AE80` (CAIObjectType default ctor, 11 pushed dwords -- `ret
0x2c` pops all 44 bytes), `push ebx /
mov ecx, edi / call 0x40B6E0` (copy-from), `push edi / mov ecx, ebp /
call 0x7FBE4E` (CPtrList::AddTail with the fresh object); returns this,
`ret 4`.  Per-node call shape: [opnew, defctor, copyfrom, AddTail].

ours (src/CImmunities.cpp:78): `// FIXME: Missing ClearAll` (the exe
omits it too -- compared 1:1) + `AddTail(new CAIObjectType(*pBonus))`:
shape [opnew, copyctor, AddTail].  The ctor-group divergence (defctor+
copyfrom vs copyctor) is normalized by inline_ok on all three -- the
compared stream is [opnew, AddTail] per node on both sides.

operator new is stubbed with action bump_new on both sides (identical
allocation sequence -> same arena addresses); arg_masks [None] compares
the SIZE argument -- exe 0x3C vs ours sizeof(CAIObjectType) is a free
invariant.  The ctor-group stubs use action 'copy_ecx' with n 0: no
copies, but the stub RETURNS the receiver -- the fresh object pointer
flows on as the real bodies' `mov edi, eax` does, so AddTail's
arg_masks [None] compares the new object's real arena address and
proves allocation parity.  Copy-from/cctor do not write the source
records, so both source lists stay read-only.
"""

import struct

CASE = {
    'name': 'CImmunitiesAIType::operator=',
    'short': 'AIType-op=',
    'exe': 0x4E6F20,
    'ours': ('map', '??4CImmunitiesAIType@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {
        'atl': 0x7FBE4E,
        'atl_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'opn': 0x7FC95B,
        'opn_ours': ('map', '??2@YAPAXI@Z'),
        'ctor': 0x40AE80,
        'cpf': 0x40B6E0,
        'cctor_ours': ('map', '??0CAIObjectType@@QAE@ABV0@@Z'),
    },
}

REC = 0x3C  # sizeof CAIObjectType in the exe


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    other = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', other, 0x10, 'ref')])

    chain = [blk_alloc(0xC) for _ in inp['vals']]
    recs = [blk_alloc(REC) for _ in inp['vals']]
    for rec, v in zip(recs, inp['vals']):
        m.uc.mem_write(rec, struct.pack('<III', v, 0, 0) + b'\x77' * (REC - 0xC))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    m.uc.mem_write(other, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                      chain[-1] if chain else 0, len(chain)))

    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('opn'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    if side == 'orig':
        m.add_stub({'name': 'CAIObjectType::ctor10', 'kind': 'code',
                    'addr': a('ctor'), 'conv': 'thiscall', 'nargs': 11,
                    'pop': 44, 'action': 'copy_ecx', 'n': 0,
                    'inline_ok': True})
        m.add_stub({'name': 'CAIObjectType::CopyFrom', 'kind': 'code',
                    'addr': a('cpf'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 0}, 'inline_ok': True})
    else:
        m.add_stub({'name': 'CAIObjectType::ctor-copy', 'kind': 'code',
                    'addr': addrs['cctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'copy_ecx', 'n': 0,
                    'inline_ok': True})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': a('atl'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'default': {'ret': 0}})
    return m


SETS = {
    'one': dict(vals=[0x41]),
    'two': dict(vals=[0x71, 0x72]),
    'empty': dict(vals=[]),
}
