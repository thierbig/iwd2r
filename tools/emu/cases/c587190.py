"""0x587190 Icewind586B70::sub_587190 -- re-arm the summon table (inverse of sub_586FC0).

    void Icewind586B70::sub_587190()
    for index 0..5:
        if (mEntries[index].field_0) {
            rc = game->GetObjectArray()->GetShare(field_0, THREAD_ASYNCH,
                                                  &sprite, INFINITE);
            if (rc != SUCCESS) return;
            sprite->GetBaseStats()->field_2E9 = index + 1;
            sprite->GetBaseStats()->field_2F7 = mEntries[index].field_8;
            ReleaseShare(field_0, THREAD_ASYNCH, INFINITE);
        }
        if (mEntries[index].field_4) {
            rc = GetShare(field_4, ...); if (rc != SUCCESS) return;
            sprite->GetBaseStats()->field_2EA[index] = 1;
            ReleaseShare(field_4, ...);
        }

Exe (list_0x587190): entry walk `edi += 0xa` to 0x3c with ebx = index
(0x587284..0x58728b) over the 10-byte packed table at [this+4].  Half A:
`mov dl,bl / inc dl / mov [eax+0x88d],dl` (0x5871dd..0x5871e1 -- field_2E9
= index + 1), `mov dl,[ecx+edi+8] / mov [eax+0x89b],dl` (0x5871ea..0x5871f2
-- field_2F7 = entry.field_8).  Half B: `mov byte [edx+ebx+0x88e],1`
(0x58725a -- field_2EA[index] = 1).  Both halves: GetShare 0x599a50 with
thread byte [0x851873] and wait -1, `cmp al,[0x85186c] / jne 0x587291`
early return, then ReleaseShare 0x599e70 (id, thread, -1).  The constants
are read from the image: [0x851873] = 0 = THREAD_ASYNCH and [0x85186c] = 0
= SUCCESS -- ours compiles the same 0/0 (src/CGameObjectArray.cpp:11/32),
so the compared stub arg lanes pin them.  The game-array offset matches
too: exe `add ecx,0x372c` (0x5871c2/0x587210/0x587277), ours static_assert
offsetof(CInfGame, m_cObjectArray) == 0x372C (src/CInfGame.h:607,
GetObjectArray 0x453030) -- all three stub ecx values compare equal.

The exe's &sprite out-local is the SAVED-ECX prologue slot: `lea edx,
[esp+0x14]` after one push (0x5871bb) points at the push ecx slot from
0x587190, read back as [esp+0x10] once GetShare pops its 16 bytes
(0x5871d9/0x5871ee).  Ours takes &sprite of its own local -- different
stack offsets, but stack writes are excluded from the default diff and
both sides then deref the SAME materialized sprite pointer, so the
compared sprite-region writes (0x88d/0x89b/0x88e+k) line up.

Stub contract:
  * CGameObjectArray::GetShare (exe 0x599A50, ours named): thiscall, 4
    stack args (id, thread, &out, wait), pop 16, COMPARED (not inline_ok)
    -- the lane pins the constants and the game+0x372C array address.
    'rets_writes' slot 2 materializes the sprite pointer through the
    out-param on every call (up to 12: six entries x two halves).
  * CGameObjectArray::ReleaseShare (exe 0x599E70, ours named): thiscall,
    3 stack args, pop 12, COMPARED, ret 0 ('returns': 'void' drops EAX).
  * g_pBaldurChitin -> chitin blk, m_pObjectGame at chitin+0x1C54 (same
    offset both sides, per c586fc0's PDB check): ours' GetObjectGame()
    and GetObjectArray() accessors run real intra-image.

Layout: the same singleton shape as c586ca0/c586fc0 -- exe table pointer
at this+4, ours std::vector<Entry> header at this+0/4/8 with _Myfirst at
this+0x10, planted per side over one blk (entries at equal per-side
addresses, so the compared stub arg VALUES -- the ids -- match).  The
function never writes the table, so no field_map is needed; the compared
state is the sprite-region byte writes at identical offsets both sides.

Sets: empty table (no calls, no writes); entry0 with both halves (the
index+1 store, the flag copy, the first field_2EA); slot 2 flag 0; a
tail-only entry 5 (0x88e+5 = 0x893); entries 1 and 4 together (the
second half-A overwrites 0x88d/0x89b -- final_state replays in order);
and a GetShare FAILURE on the first call (rc 1 != SUCCESS 0): both sides
return early, entry 3's flags stay unreached, zero stats writes.

Undriven arms, by design: none (the early return drives set6; every
store drives in set2).

Precedents: c586ca0/c586fc0 (the family fixture), fc0's AddCharacterToAllies
compared-lane stub for the chitin-chain shape.

Expected verdict: EQUAL on all six sets ('returns': 'void'; call lanes
are the GetShare/ReleaseShare pairs with identical ecx/args; writes are
the sprite bytes + the excluded stack out-slots).
"""

CASE = {
    'name': 'Icewind586B70::sub_587190',
    'short': 'Icewind586B70::sub_587190',
    'exe': 0x587190, 'ours': 'Icewind586B70::sub_587190',
    'convention': 'thiscall', 'this_class': None, 'this_size': 0x60,
    'members': (), 'field_mapped': False,
    'extra': {
        'gshare_orig': 0x599A50,
        'gshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rshare_orig': 0x599E70,
        'rshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gbaldur_orig': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

STORAGE = 0x10          # ours' mEntries data; the exe's table base


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    spr = blk_alloc(0x1000)     # spans stats +0x88d..+0x893
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # chitin chain: g_pBaldurChitin -> chitin, m_pObjectGame at +0x1C54
    m.uc.mem_write(addrs['gbaldur_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))

    # table: exe pointer at this+4; ours vector header at this+0
    if side == 'orig':
        m.set_this(4, struct.pack('<I', this + STORAGE))
    else:
        m.set_this(0, struct.pack('<I', this + STORAGE))
        m.set_this(4, struct.pack('<I', this + STORAGE + 12 * 6))
        m.set_this(8, struct.pack('<I', this + STORAGE + 12 * 6))
    stride = 10 if side == 'orig' else 12
    for j, (obj, flag, tail) in sorted(inp.get('ents', {}).items()):
        m.set_this(STORAGE + stride * j,
                   struct.pack('<ii', obj, tail) + bytes([flag]))

    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': inp['rc']},
                'rets_writes': [[(2, [spr])]] * 12})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-empty-table': dict(rc=0, ents={}),
    'set2-both-entry0': dict(rc=0, ents={0: (0x111, 1, 0x222)}),
    'set3-slot2-flag0': dict(rc=0, ents={2: (0x333, 0, 0)}),
    'set4-tail-entry5': dict(rc=0, ents={5: (0, 0, 0x444)}),
    'set5-multi-entries-1-and-4': dict(
        rc=0, ents={1: (0x555, 1, 0x666), 4: (0x777, 0, 0x888)}),
    'set6-getshare-fail-early-out': dict(
        rc=1, ents={0: (0x111, 1, 0x222), 3: (0x999, 1, 0)}),
}
