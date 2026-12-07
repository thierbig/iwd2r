"""0x51EAB0 CProjectile::AddEffect2(CGameEffect*) -- network-gated AddTail.

exe body (0x51EAB0..0x51EAE5, disassembled for this case;
/tmp/task97/exe51eab0.txt):
    edx = [0x8cf6d8] (g_pChitin)
    al = [edx+0x1032] (cNetwork.m_bConnectionEstablished)
    cmp al, 1; jne -> test arm
    cmp [edx+0x1033] (m_bIsHost), al; je -> add arm
    test arm: test al, al; jne 0x51eae5  -- b>=2 skip, (1, c!=1) skip
    add arm: eax = [esp+4] (pEffect); xor edx,edx; mov dx, [ecx+0x6e]
    (this->m_projectileType); push eax; add ecx, 0x7e
    (this->m_effectList); mov [eax+0x9c], edx (pEffect->m_projectileType);
    call 0x7FBE4E (CTypedPtrList::AddTail, thiscall ret 4)

ours (src/CProjectile.cpp 0x51EAB0 port; compiled 0x6C0A00,
/tmp/task97/ours6c0a00.txt): the same gate in a different branch ORDER --
test dl,dl / je add (b==0), cmp dl,1 / jne skip (b>=2), cmp
[eax+0x1033], dl / jne skip ((1, c!=1)) -- semantically identical:
add iff (b==0) or (b==1 and c==1); then movzx from this->m_projectileType
(ours 0x78), the SAME pEffect+0x9c dword store, and
lea ecx,[this+0x88] (ours m_effectList) + call 0x414222 (ILT thunk ->
jmp 0x55DF70, ours' CTypedPtrList::AddTail).

Layout reconciliation (NOT a finding -- the seed offsets differ, the
compared stores do not): exe this->m_projectileType @0x6e /
m_effectList @0x7e vs ours 0x78 / 0x88 (CGameObject base size differs)
-- handled by per-side N() (exe literals in _EXE_NEST vs
layout.our_offsets on ours' PDB, no hard-coded ours offsets).  The two
things the FUNCTION writes are identical on both sides: the
pEffect+0x9c dword store (compiled literal in both binaries) and the
cNetwork flags at chitin+0x1032/+0x1033 (ours CChitin.cNetwork @0x952 +
CNetwork flags @0x6E0/0x6E1 = 0x1032/0x1033, confirmed in ours'
compiled code).

Stub plan:
  CTypedPtrList::AddTail -- BOTH sides, kind 'code' (exe 0x7FBE4E
    directly; ours on the map-resolved 0x55DF70 body -- the ILT thunk
    0x414222 jmps there, hooking the body catches every path), thiscall
    nargs 1 pop 4, action 'plain' ret 0, arg_masks [0, None]: the list
    subobject sits at drifted embed offsets (exe this+0x7e / ours
    this+0x88, the CGameObject base delta) -- an interior this that
    cannot be seeded equal, masked per the c57c510 / c57ead0 precedent;
    arg 1 (pEffect) still compares.  COMPARED (the [AddTail] event pins
    the gate outcome: present exactly on the add arms, with the same
    effect pointer).
    Rationale for stubbing rather than running: ours' AddTail does
    operator new(0xC) (0x408733 -> CRT heap, unsafe on fixture memory),
    and the exe's NewNode 0x7FB2C1 has a free-list path that would
    diverge from ours' node layout.  The list stays empty/zeroed on both
    sides; the gate decision is fully pinned by the [AddTail] stream
    event plus the pEffect store in final state.

Fixture: this = blk of max(0xB0, our_end) (exe list ends 0x7e+0x14 =
0x92; ours 0x88+0x14 = 0x9C); pEffect arg blk 0x100 zeroed ('ref', so
[esp+4] points at it and the +0x9c store is observable in final state);
chitin blk 0x2000 planted through the REAL global slots (exe literal
0x8CF6D8, ours ?g_pChitin@@3PAVCChitin@@A).  this->m_projectileType
seeded 0x1234 per side through N(); chitin flags seeded per set through
the exe literals 0x1032/0x1033 vs layout.nested_offset on ours' PDB.
Build-time writes -- not part of the compared baseline.

Sets drive the gate truth table: no session (b=0 -> add), host
(b=1,c=1 -> add), client (b=1,c=0 -> SKIP -- no store, no AddTail),
garbage flag byte (b=2 -> skip; exe reaches it via `test al,al`,
ours via `cmp dl,1`), and b=0 with c=1 (host bit irrelevant when
b==0 -> add).  Adds expect EQUAL with 0x1234 at pEffect+0x9c in final
state + one [AddTail] event; skips expect EQUAL with the arg blk still
zero and no events.

Undriven arms, by design: none -- the two-branch gate is fully covered
by the five sets (b=0 add is driven twice with both c values, proving
c is unread on that arm).
"""

import struct

_EXE_NEST = {
    ('m_projectileType',): 0x6E,
    ('m_effectList',): 0x7E,
    ('cNetwork', 'm_bConnectionEstablished'): 0x1032,
    ('cNetwork', 'm_bIsHost'): 0x1033,
}

CASE = {
    'name': 'CProjectile::AddEffect2',
    'short': 'CProjectile::AddEffect2',
    'exe': 0x51EAB0,
    'ours': ('map', '?AddEffect2@CProjectile@@QAEXPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0xB0,
    'members': ('m_projectileType', 'm_effectList'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # CPtrList::AddTail is out of line (compat/mfc_list.cpp, like the
        # exe's 0x7FBE4E); the CTypedPtrList wrapper inlines down to it.
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}

SETS = {
    's01-no-session-add': dict(b=0, c=0),
    's02-host-add': dict(b=1, c=1),
    # client: session up, not host -> skip
    's03-client-skip': dict(b=1, c=0),
    # garbage flag byte -> skip (exe `test al,al`, ours `cmp dl,1`)
    's04-garbage-skip': dict(b=2, c=1),
    # host bit irrelevant when b==0 -> add
    's05-off-host-irrelevant': dict(b=0, c=1),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx['our_end'])
    this = blk_alloc(size)

    # fixed-order block allocation -> identical addresses on both sides
    pEff = blk_alloc(0x100)                  # the pEffect arg blk ('ref')
    chitin = blk_alloc(0x2000)               # exe flags reach +0x1033

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pEffect', pEff, 0x100, 'ref')])

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')

        def N(*path):
            # live offsets from the build PDB -- never hard-code ours
            if len(path) == 1 and path == ('m_projectileType',):
                return layout.our_offsets(
                    pdb, CASE['this_class'])['m_projectileType'][0]
            return layout.nested_offset(pdb, 'CChitin', path)
    else:
        def N(*path):
            return _EXE_NEST[path]

    # g_pChitin -> chitin blk (build-time plant, not a compared write)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    # this->m_projectileType = 0x1234 (observable through the +0x9c store)
    m.set_this(N('m_projectileType'), struct.pack('<H', 0x1234))
    # cNetwork gate flags (single bytes)
    m.uc.mem_write(chitin + N('cNetwork', 'm_bConnectionEstablished'),
                   bytes([inp['b']]))
    m.uc.mem_write(chitin + N('cNetwork', 'm_bIsHost'), bytes([inp['c']]))

    # CTypedPtrList::AddTail stubbed both sides, same stream name -- the
    # event pins the gate outcome (see docstring for why not executed)
    if side == 'orig':
        addr = 0x7FBE4E
    else:
        addr = addrs['addtail_ours']
    m.add_stub({'name': 'CTypedPtrList::AddTail', 'kind': 'code',
                'addr': addr, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'action': 'plain', 'ret': 0,
                # the list subobject sits at drifted embed offsets (exe
                # this+0x7e / ours this+0x88) -- an interior this that
                # cannot be seeded equal; arg 1 (pEffect) still compares
                # (c57c510 / c57ead0 precedent)
                'arg_masks': [0, None]})
    return m
