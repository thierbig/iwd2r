"""0x5C9300 CGameObjectArray::AnySpriteIsDiseased (differential emu).

Rest gate: walks the object array under its critical section and answers
whether any live sprite carries Mold Touch (spellStates bit 46) or Shroud
of Flame (bit 47) -- the caller (CInfGame::CanRestParty 0x5C20B0) turns a
TRUE into "bResult = FALSE" with string 10309.  Ours
(src/CGameObjectArray.cpp) matches the exe scan for scan: oid == -1 and
objectIntPtr == -1 skips, GetObjectType() != TYPE_SPRITE skip, then the
disease-bit tests on the sprite's m_derivedStats.m_spellStates dword.

Compared call (same label both sides): CGameObject::GetObjectType via
vtable slot 1 -- the only game call whose count and return the two sides
must agree on (0 on skip sets, 1 per reached sprite, ret = the planted
type byte).

Lock-path shape asymmetry, stubbed inline_ok so they execute but are
dropped from comparison:
- exe (VC6) builds a stack CSingleLock around &m_cs and calls the three
  CSingleLock members DIRECTLY (ctor 0x7E6CBB, Lock 0x7E6CE2 with -1,
  Unlock 0x7E6CF7 -- Unlock runs TWICE per exit: the explicit
  lock.Unlock() plus the inlined dtor's second call).
- ours (MSVC2022) inlines the CSingleLock shim and calls Lock/Unlock
  through the embedded m_cs object's VTABLE (m_cs lives at this+0, so
  the body does `mov eax,[this]; call [eax+4]` / `[eax+8]`); a fake
  m_cs vtable (LOCKV/UNLOCKV) is planted at this+0 on both sides --
  identical bytes, and the exe never derefs this+0, so the plants are
  inert there and the `this` block stays byte-equal.
- eax at the byte-return tails: every exit path's last call is an
  Unlock stub on both sides, so Unlock rets 0 on both sides and the
  `mov al,X` / `xor al,al` tails converge (al overrides the low byte of
  a 0 base).  ours' shim Lock rets 1 so its acquired-flag is set and
  the exits unlock exactly like the exe.

Entry and state layout is identical in both binaries (verified against
the build PDB, not assumed): m_pArray +0x20, m_nMaxArrayIndex +0x28
(WORD), entries stride 0xC with m_objectId WORD +6 / m_objectPtr +8,
and the spellStates dword at sprite +0x920 (m_derivedStats) +0xEC
(m_spellStates) +4 = +0xA10 -- bit 46 = 0x40, bit 47 = 0x80 in the
second byte, tested by BOTH sides (exe `test ah,0x40/0x80`; ours
`and ecx,0x4000 / and edx,0x8000`).  The type constant compare differs
only in addressing (exe `cmp al,0x31`; ours `cmp al,[TYPE_SPRITE]`),
which is each image's own initialized data -- no plant.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameObjectArray::AnySpriteIsDiseased',
    'short': 'ObjArray::AnyDiseased',
    'exe': 0x5C9300,
    'ours': 'CGameObjectArray::AnySpriteIsDiseased',
    'convention': 'thiscall',
    'this_class': 'CGameObjectArray',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,      # offsets resolved per side inside build()
    'returns': 'u32',
    'extra': {
        # exe-only direct CSingleLock calls (stack lock object)
        'slctor_orig': 0x7E6CBB,    # CSingleLock::CSingleLock(&cs, FALSE)
        'sllock_orig': 0x7E6CE2,    # CSingleLock::Lock(INFINITE)
        'slunlock_orig': 0x7E6CF7,  # CSingleLock::Unlock (explicit + dtor)
    },
}

# exe-side frozen offsets (ours' resolved live from the build PDB)
ARR_ORIG = 0x20           # CGameObjectArray::m_pArray
ARR_SIZE_ORIG = 0x24      # CGameObjectArray::m_nArraySize (unread; realism)
MAX_ORIG = 0x28           # CGameObjectArray::m_nMaxArrayIndex (WORD)
EOID_ORIG = 6             # CGameObjectArrayEntry::m_objectId (WORD)
EPTR_ORIG = 8             # CGameObjectArrayEntry::m_objectPtr
DERIVED_ORIG = 0x920      # CGameSprite::m_derivedStats
SPELLSTATES_ORIG = 0xEC   # CDerivedStats::m_spellStates (bitset dword 1)

# shared vtable-slot stubs (planted as data values -- c405f60 precedent;
# resolved from STUB_PAGE inside build() so no raw page literal lives here)
GOTV_OFF = 0x100     # CGameObject::GetObjectType (compared, both sides)
LOCKV_OFF = 0x180    # CCriticalSection::Lock shim (ours-only, inline_ok)
UNLOCKV_OFF = 0x190  # CCriticalSection::Unlock shim (ours-only, inline_ok)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    exe_side = side == 'orig'
    BLK_PTR[0] = BLK_LO

    if exe_side:
        arr_off = ARR_ORIG
        arrsize_off = ARR_SIZE_ORIG
        max_off = MAX_ORIG
        eoid_off = EOID_ORIG
        eptr_off = EPTR_ORIG
        state_off = DERIVED_ORIG + SPELLSTATES_ORIG + 4
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CGameObjectArray')
        ce = layout.our_offsets(pdb, 'CGameObjectArrayEntry')
        derived = layout.our_offsets(pdb, 'CGameSprite')['m_derivedStats'][0]
        spellstates = layout.our_offsets(pdb, 'CDerivedStats')['m_spellStates'][0]
        arr_off = co['m_pArray'][0]
        arrsize_off = co['m_nArraySize'][0]
        max_off = co['m_nMaxArrayIndex'][0]
        eoid_off = ce['m_objectId'][0]
        eptr_off = ce['m_objectPtr'][0]
        state_off = derived + spellstates + 4

    gotv = STUB_PAGE + GOTV_OFF
    lockv = STUB_PAGE + LOCKV_OFF
    unlockv = STUB_PAGE + UNLOCKV_OFF

    this = blk_alloc(0x40)
    nmax = inp['nmax']
    entries = blk_alloc(max(4, 12 * nmax))
    sprvt = blk_alloc(0x10)
    mcsvt = blk_alloc(0x10)
    sprites = [blk_alloc(0xA20) for _ in range(nmax)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40, [])

    # m_cs shim at this+0: ours dispatches Lock/Unlock through its vtable;
    # the exe only passes &m_cs to the (stubbed) CSingleLock ctor and never
    # reads this+0.  Identical plants on both sides keep `this` byte-equal.
    m.uc.mem_write(this + 0, struct.pack('<I', mcsvt))
    m.uc.mem_write(mcsvt + 4, struct.pack('<I', lockv))
    m.uc.mem_write(mcsvt + 8, struct.pack('<I', unlockv))

    m.uc.mem_write(this + arr_off, struct.pack('<I', entries))
    m.uc.mem_write(this + max_off, struct.pack('<H', nmax))
    m.uc.mem_write(this + arrsize_off, struct.pack('<H', nmax))

    # shared sprite vtable: slot 1 = GetObjectType (exe reads [edx+4],
    # ours reads [eax+4] -- same slot)
    m.uc.mem_write(sprvt + 0, struct.pack('<I', sprvt))
    m.uc.mem_write(sprvt + 4, struct.pack('<I', gotv))

    for i, (oid, has_sprite, state) in enumerate(inp['entries']):
        ent = entries + 12 * i
        m.uc.mem_write(ent + eoid_off, struct.pack('<H', oid & 0xFFFF))
        ptr = sprites[i] if has_sprite else 0xFFFFFFFF
        m.uc.mem_write(ent + eptr_off, struct.pack('<I', ptr))
        if has_sprite:
            m.uc.mem_write(sprites[i] + 0, struct.pack('<I', sprvt))
            m.uc.mem_write(sprites[i] + state_off, struct.pack('<I', state))

    # ---- compared pair ----
    m.add_stub({
        'name': 'CGameObject::GetObjectType',
        'kind': 'code', 'addr': gotv,
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': inp['objType']},
    })

    # ---- lock-path helpers (inline_ok: executed, dropped from compare) --
    m.add_stub({
        'name': 'CSingleLock::CSingleLock',
        'kind': 'code', 'addr': addrs['slctor_orig'],
        'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    m.add_stub({
        'name': 'CSingleLock::Lock',
        'kind': 'code', 'addr': addrs['sllock_orig'],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 0}, 'inline_ok': True,   # exe ignores the result
    })
    m.add_stub({
        'name': 'CSingleLock::Unlock',
        'kind': 'code', 'addr': addrs['slunlock_orig'],
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    m.add_stub({
        'name': 'CCriticalSection::Lock (shim vtable)',
        'kind': 'code', 'addr': lockv,
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'default': {'ret': 1}, 'inline_ok': True,   # acquired: ours' exits unlock
    })
    m.add_stub({
        'name': 'CCriticalSection::Unlock (shim vtable)',
        'kind': 'code', 'addr': unlockv,
        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
        'default': {'ret': 0}, 'inline_ok': True,
    })

    return m


SETS = {
    # zero entries: the loop body never runs, straight TRUE.
    'set1-empty': {
        'nmax': 0, 'entries': [], 'objType': 0x31,
    },
    # entry.m_objectId == -1: skipped before the sprite is touched --
    # GetObjectType must NOT appear in either call list.
    'set2-freeslot': {
        'nmax': 1, 'entries': [(-1, True, 0)], 'objType': 0x31,
    },
    # entry.m_objectPtr == -1 (deleted slot): same skip, 0 type calls.
    'set3-deleted': {
        'nmax': 1, 'entries': [(7, False, 0)], 'objType': 0x31,
    },
    # non-sprite object: GetObjectType fires once, misses TYPE_SPRITE.
    'set4-nonsprite': {
        'nmax': 1, 'entries': [(7, True, 0)], 'objType': 0x30,
    },
    # healthy sprite (no disease bits in the spellStates dword): TRUE.
    'set5-healthy': {
        'nmax': 1, 'entries': [(7, True, 0)], 'objType': 0x31,
    },
    # Mold Touch (bit 46 = 0x40 in the dword's second byte): FALSE at
    # the first test.
    'set6-mold-touch': {
        'nmax': 1, 'entries': [(7, True, 0x00004000)], 'objType': 0x31,
    },
    # Shroud of Flame (bit 47 = 0x80): FALSE at the second test.
    'set7-shroud': {
        'nmax': 1, 'entries': [(7, True, 0x00008000)], 'objType': 0x31,
    },
    # three entries: free slot, healthy sprite, diseased sprite -- skip,
    # check (2 GetObjectType calls), find at index 2.
    'set8-mix3': {
        'nmax': 3,
        'entries': [(-1, True, 0), (7, True, 0), (9, True, 0x00004000)],
        'objType': 0x31,
    },
}
