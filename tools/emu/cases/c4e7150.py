"""emu case 0x4E7150 CImmunitiesWeapon::operator=(const...&).

exe (listing /tmp/t199/d_4E7150.txt, 37 instrs): NO SEH; esi = [arg+4] =
other's list head; per node with edi = [node+8] (source
CWeaponIdentification*): `push 0xe / call 0x7FC95B` (operator new, 14
bytes), then an INLINE field copy of 3 dwords + 1 word into the new
block, `push eax / mov ecx, ebx / call 0x7FBE4E` (CPtrList::AddTail);
returns this, `ret 4`.  Per-node call shape: [opnew, AddTail].

ours (src/CImmunities.cpp): `// FIXME: Missing ClearAll` (the exe omits
it too) + `AddTail(new CWeaponIdentification(*pBonus))` -- shape [opnew,
(copyctor), AddTail].  ours' copy ctor is marked `// NOTE: Inlined.`; a
stub is registered ours-side anyway with inline_ok: if ours calls the
out-of-line ctor it is dropped from the compared stream, and if the call
was inlined the stub is simply never hit -- either way the compared
shape is [opnew, AddTail] on both sides.

operator new is stubbed with action bump_new on both sides (identical
allocation sequence -> same arena addresses); arg_masks [None] compares
the SIZE argument -- exe 0xE vs ours sizeof(CWeaponIdentification) = 14
(static_asserted, src/CImmunities.h:54).  ours' ctor stub uses action
'copy_ecx' with n 12: it blob-copies the source record's 12 field bytes
into the fresh bump block (the same values the exe's inline 3-dword +
word copy stores) and RETURNS the receiver, so the new-object pointer
flows on as in the exe -- AddTail's arg_masks [None] compares the real
arena address on both sides.  The copy-store record granularity differs
(exe: 3 dwords + 1 word; stub: one 12-byte blob), so the expected
verdict is EQUAL(state): the write sequences differ but the replayed
bump-block bytes are identical.
"""

import struct

CASE = {
    'name': 'CImmunitiesWeapon::operator=',
    'short': 'Weapon-op=',
    'exe': 0x4E7150,
    'ours': ('map', '??4CImmunitiesWeapon@@QAEAAV0@ABV0@@Z'),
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
        'cctor_ours': ('map', '??0CWeaponIdentification@@QAE@ABV0@@Z'),
    },
}

REC = 0xE  # sizeof CWeaponIdentification (static_asserted ours-side)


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
        m.uc.mem_write(rec, struct.pack('<IHHI', v, 0, 0, 0))
    for i, node in enumerate(chain):
        nxt = chain[i + 1] if i + 1 < len(chain) else 0
        prv = chain[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, recs[i]))
    m.uc.mem_write(other, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                      chain[-1] if chain else 0, len(chain)))

    m.add_stub({'name': 'operator new', 'kind': 'code', 'addr': a('opn'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    if side == 'ours':
        m.add_stub({'name': 'CWeaponIdentification::ctor-copy', 'kind': 'code',
                    'addr': addrs['cctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'copy_ecx', 'n': 12,
                    'inline_ok': True})
    m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                'addr': a('atl'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None], 'default': {'ret': 0}})
    return m


SETS = {
    'one': dict(vals=[0x31]),
    'two': dict(vals=[0x61, 0x62]),
    'empty': dict(vals=[]),
}
