"""0x506D20 CMessageSetHappiness::Run() -- deny-guarded happiness store.

exe (docs/evidence/506D20.md, annotate 0x506D20):
    do { rc = GetDeny(this[1] m_targetId, THREAD_ASYNCH, &pSprite, -1)
    } while rc==4 (SHARED) || rc==5 (DENIED)
    if rc == 0 (SUCCESS):
        if pSprite->[vtbl+4] GetObjectType() == '1' (TYPE_SPRITE 0x31):
            *(SHORT*)(pSprite+0x5064) = (SHORT)this[3] m_happiness
            *(BYTE*)(pSprite+0x724D) = 1 (m_bHappinessChanged)
        ReleaseDeny(m_targetId, THREAD_ASYNCH, -1)   ; INSIDE rc-if only

ours (src/CMessage.cpp 17836): same nesting -- the ReleaseDeny sits inside
the SUCCESS if but OUTSIDE the sprite if, exactly like the exe.

NEEDS-STATE group: planted fake objects -- game/chitin/sprite/vtbl in the
same blk_alloc order on both sides so every recorded pointer compares;
[chitin + m_pObjectGame] = game per side (exe 0x1C54 listing literal vs
ours layout.our_offsets -- the no-hard-coded-offsets rule; the real tiny
GetObjectGame/GetObjectArray pair then runs UNSTUBBED and invisibly on
ours, c532ca0/c502eb0 precedent).  GetDeny/ReleaseDeny receivers are
masked (exe game+0x372C vs ours game+our m_cObjectArray -- same fake
game, drifted member offset); GetDeny's &out local (stack slot 2) is fed
by the stub's pointer-following write and masked as a per-side stack
address; the thread slot is masked at its declared BYTE width (VC6/MSVC
push dead high words, c502eb0 note).

The sprite type check is virtual at vtable slot +4 on BOTH sides (exe
`call [eax+4]` at 0x506d3f, ours src/CGameObject.h `/* 0004 */ virtual
BYTE GetObjectType()`), so a planted one-entry vtable routes both to a
shared STUB_PAGE vstub (c45c290 precedent -- the exe's GetObjectType is
vtable-dispatched and absent from functions.tsv).  The stub's retval is
the discriminator: the sprite-hit set returns 0x31, the miss set 0x2C --
which arm ran is proven by the recorded stores, and the compare itself
runs against each side's own image TYPE_SPRITE static (c4668b0's
compare-by-value rule, c502eb0 shape; no planting).

this_size 0x10 (m_targetId 4 / m_sourceId 8 / m_happiness 0xC SHORT --
the exe reads this[3] and casts (SHORT), the seed is a 4-byte sign-
extended value so the truncation is pinned by the stored halfword).
m_happiness/m_targetId are IN members (members are never written by the
body).  'returns': 'void'.

SETS sweep the sprite-hit store (negative happiness pins the (SHORT)
sign extension), the not-a-sprite miss (no stores, release still runs),
the deny-fail arm (BAD_INDEX -> no release at all), the SHARED/DENIED
retry state machine, and a zero happiness + INVALID_INDEX id boundary.
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_TARGET = 0x4        # CMessageSetHappiness::m_targetId (this[1])
EXE_HAPPINESS = 0xC     # CMessageSetHappiness::m_happiness (this[3])
EXE_G_GAME_MEMBER = 0x1C54   # CChitin -> CInfGame* (listing)
EXE_HAPPINESS_OFF = 0x5064       # CGameSprite::m_nHappiness (listing)
EXE_HAPPY_CHANGED_OFF = 0x724D   # CGameSprite::m_bHappinessChanged (listing)
GOT_VSTUB = 0x20     # STUB_PAGE slot for the GetObjectType vstub (c45c290)

CASE = {
    'name': 'CMessageSetHappiness::Run',
    'short': 'CMessageSetHappiness::Run',
    'exe': 0x506D20,
    'ours': 'CMessageSetHappiness::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetHappiness',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_happiness'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map', 'CGameObjectArray::GetDeny'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    # the sprite is body-WRITTEN (+0x5064/+0x724D stores) and too big for
    # the 0x8000 blk area, so it lives on the preseeded heap -- its
    # zeroed content becomes the compare baseline (heap_init snapshot)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    sprite = m.preseed_heap(0x7300, b'', 0)   # covers +0x724D
    vt = bytearray(8)
    vt[4:8] = struct.pack('<I', STUB_PAGE + GOT_VSTUB)
    vtbl = m.preseed_heap(8, bytes(vt), 0)
    off = ctx['off'][side]

    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET, \
            f'exe m_targetId drifted: {off["m_targetId"]:#x}'
        assert off['m_happiness'] == EXE_HAPPINESS, \
            f'exe m_happiness drifted: {off["m_happiness"]:#x}'
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
        happy_off = EXE_HAPPINESS_OFF
        happy_changed_off = EXE_HAPPY_CHANGED_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
        cs = layout.our_offsets(pdb, 'CGameSprite')
        happy_off = cs['m_nHappiness'][0]
        happy_changed_off = cs['m_bHappinessChanged'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # fake vtable: one entry at +4 = GetObjectType, virtual there on both
    got = STUB_PAGE + GOT_VSTUB
    m.uc.mem_write(sprite, struct.pack('<I', vtbl))

    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_happiness'], struct.pack('<i', inp['happiness']))

    # the deny state machine: scripted per-call returns + the pointer-
    # following write into the &out local (stack slot 2)
    deny = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
            'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            'arg_masks': [0, None, 0xFF, 0, None]}
    if inp.get('rets'):
        deny['rets'] = list(inp['rets'])
        obj = {'SPRITE': sprite}
        deny['rets_writes'] = [
            [(slot, [obj[n] for n in dws]) for (slot, dws) in call]
            for call in inp.get('rets_writes', [])]
    m.add_stub(deny)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType(obj)', 'kind': 'code',
                'addr': got, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp['ot']}})
    return m


SETS = {
    # sprite hit: both stores + ReleaseDeny; negative pins (SHORT) sign ext
    'set1-sprite-store': dict(target=7, happiness=-100, ot=0x31,
                              rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # not a sprite: NO stores, ReleaseDeny still runs (inside rc-if only)
    'set2-not-sprite': dict(target=7, happiness=25, ot=0x2C,
                            rets=[0], rets_writes=[[(2, ['SPRITE'])]]),
    # GetDeny fails (BAD_INDEX): no stores, NO release at all
    'set3-deny-fail': dict(target=7, happiness=-100, ot=0x31, rets=[3],
                           rets_writes=[[]]),
    # retry state machine: SHARED, DENIED, then SUCCESS -> store + release
    'set4-retry-loop': dict(target=3, happiness=40, ot=0x31,
                            rets=[4, 5, 0],
                            rets_writes=[[], [], [(2, ['SPRITE'])]]),
    # boundary: INVALID_INDEX id + zero happiness (0->0 store lane)
    'set5-invalid-id-zero-happy': dict(target=-1, happiness=0, ot=0x31,
                                       rets=[0],
                                       rets_writes=[[(2, ['SPRITE'])]]),
}
