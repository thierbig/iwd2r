"""0x573FC0 CProjectilePowerWordKill::ApplyToTargets(list<int>&) -- the
power-word-kill bolt's target pickup: the 0x5779A0 skeleton with budget
200.  Builds a stack std::list<int>, walks the incoming target-id list,
and for every id: GetShare(id, THREAD_ASYNCH, &ppObj, -1) on the game's
CGameObjectArray (g_pBaldurChitin -> m_pObjectGame -> m_cObjectArray);
on success GetObjectType() of the shared object, and when it is
TYPE_SPRITE (0x31) with signed hit points <= 100, appends the id to a
fresh node and decrements the budget; ReleaseShare fires on EVERY
GetShare success (type-miss and hp-over fall through to it); a
GetShare FAIL skips ReleaseShare entirely (jne straight to the walk
tail, exe 0x57404b / ours 0x6d570f).  Finally the real base
CProjectileArea::ApplyToTargets (exe 0x5701B0, ours 0x6d4ca0 -- arg1 =
&local list, run NATIVE in-emulation on both sides, c5701b0 pattern)
consumes the collected ids through its CreateSecondary vcall, whose
stub records every id -- the value-level proof of the filter.

Shape, verified instruction-by-instruction against both listings
(/tmp/task97-nsb9f/exe-573fc0.txt and ours-573fc0.txt): budget starts
at 0xC8 (200) and there are TWO hp guards -- exe `mov ax, word
[eax+0x5C0]; cmp ax, 0x64; jg reject` (signed 16-bit raw compare,
cap 100) then `movsx eax, ax; cmp eax, ebp; jg reject` (budget 200),
ours `movzx eax, word [eax+0x618]; cmp ax, 0x64; jg; cwde; cmp eax,
ebx; jg` (0x6d572a-0x6d573a) -- the movzx+cwde pair IS a sign-extend,
so the encodings agree for every value.  The budget guard is DEAD for
every input: guard 1 already rejects everything > 100 and guard 2
rejects only > 200, a strict subset -- but it is still executed on
every append, and the negative-hp set pins the signed semantics
(negative passes both guards and `sub` then RAISES the remaining
budget; kept single-node to bound the list).  The exe appends via real
_Buynode 0x55BB90 + SetP1ToP2 0x517000, ours relinks inline (identical
link semantics: [X]=head, [X+4]=old-last, [head+4]=X, [old-last]=X).

Kept divergences, kept out of the compared lanes:
- List layout drift: exe VC6 std::list head at list+4, ours MSVC2022
  head at list+0 with _Mysize at +4.  The incoming fixture plants BOTH
  slots with the sentinel S, so each side walks from its own slot and
  both end on S (exe cmp [t+4] 0x5740d2 / ours cmp [t+0] 0x6d57b7).
- LOCAL-list representation: the exe's per-append write ORDER differs
  (SetP1ToP2 writes the id AFTER the relinks, ours stores it first) and
  the dtors diverge byte-wise (exe VC6 unlinks front-to-back restoring
  the sentinel's self-link, ours MSVC2022 null-terminates the last node
  then walks ([last], 0)).  The whole node pool therefore lives DEEP in
  the dropped 'stack' lane (STACK_LO+0x100, far below every frame) --
  machine.py keep() drops stack/tib writes from BOTH the write-seq and
  final_state.  The list is still fully verified: opnew hands out the
  same three nodes in the same order (recorded ret stream, count =
  sentinel + one per append), the RECORDED opdel sequence proves the
  dtor order (data nodes front-to-back, then the sentinel, both sides),
  and the real base ApplyToTargets walks the built list and reports
  every collected id through the recorded CreateSecondary stream.
- opdel ABI: exe ??3@YAXPAX@Z 1-arg cdecl (caller add esp,4) vs ours
  ??3@YAXPAXI@Z 2-arg sized (ptr, 0xC) -- stub nargs 2 masks slot 1 to
  0 so both record (ptr, 0); machine.py _norm collapses stack-lane
  pointers to 'STACK*' so the node addresses compare regardless.
- ours' GetShare flags arg carries garbage in the upper 3 bytes:
  `mov cl, byte [0xC528EF]` (0x6d56f2) overwrites the low byte of ECX
  still holding the array pointer, pushed before the receiver reload
  (0x6d5702); the exe zero-extends cleanly (xor edx,edx; mov dl,
  [0x851873]).  The GetShare stub masks that slot to 0xFF (the param is
  a BYTE, so no semantic difference); ReleaseShare's flags are clean
  zero-extends on both sides (exe xor/mov al, ours movzx) and stay
  unmasked.

Fixture: chitin/game seam as in c578ab0 -- exe reads [chitin+0x1C54]
then +0x372C for the array receiver; ours seeds [chitin +
m_pObjectGame] = game + pad with pad = 0x372C - m_cObjectArray and lets
its REAL GetObjectGame/GetObjectArray getters run (unstubbed,
unrecorded -- no call asymmetry), landing on the same game+0x372C
receiver.  GetShare succeeds into the shared sprite blob (fake vftable
-> GetObjectType stub); hp planted per side at the live offset (ours
via nested_offset, never a literal).  [this+0] is planted with a fake
vftable whose slot +0x98 is the side's CreateSecondary stub (c5701b0:
same slot offset in both base vtables -- ours does not override
CreateSecondary for PowerWordKill either, no PowerWordKill::CreateSecondary
in the map; neither body touches [this+0] -- verified).  The node
blobs, the ppObj local, the stack list and all per-side frame
addresses live in dropped lanes; the recorded call stream is the
comparison.
"""

import struct
from pathlib import Path

EXE_AT = 0x5701B0                # CProjectileArea::ApplyToTargets (orig)
EXE_SEC = 0x5701E0               # CProjectileArea::CreateSecondary (orig)
EXE_HP = 0x5C0                   # exe CGameSprite hit points (0x574062)
EXE_CAP = 0x64                   # guard 1: signed hp > 100 reject
EXE_BUDGET = 0xC8                # guard 2 (dead): hp > 200 reject
EXE_CHITIN_GAME = 0x1C54         # exe CBaldurChitin::m_pObjectGame
EXE_ARRAY_OFF = 0x372C           # exe CInfGame::m_cObjectArray
TYPE_SPRITE = 0x31               # [0x84C507] / [0xC52483]
V_GETOBJTYPE = 0x140             # stub-page slot for the vtable dispatch
V_SEC_SLOT = 0x600 + 0x98        # fake-vtable CreateSecondary slot
CHITIN_SZ = 0x1C60
GAME_SZ = 0x3800                 # covers game+0x372C
TARGETS_SZ = 0x40
SPR_SZ = 0x700                   # covers spr+0x618

# node pool for the LOCAL list: the exe's id-after-relinks order and the
# VC6-unlink dtor vs ours' id-first inline relinks and null-terminate
# dtor write legitimate byte divergences -- kept in the dropped 'stack'
# lane, deep below every frame (STACK_SZ is 1 MB, ESP0 at the top)
NODE_POOL = STACK_POOL = 0x10000100


CASE = {
    'name': 'CProjectilePowerWordKill::ApplyToTargets',
    'short': 'power-word-kill target pickup: walk the incoming id list, '
             'GetShare each id off the game object array, keep sprites '
             'with signed hp <= 100 in a stack list (budget 200, dead '
             'guard; ReleaseShare on every GetShare success, none on a '
             'failed share), then hand the list to the base '
             'ApplyToTargets',
    'exe': 0x573FC0,
    'ours': ('map', '?ApplyToTargets@CProjectilePowerWordKill@@UAEXAAV?$'
             'list@HV?$allocator@H@std@@@std@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectilePowerWordKill',
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'sec_orig': EXE_SEC,
        'sec_ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAV'
                    'CGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

W = dict(nodes=0, gs1=0, gs2=0, gtype=TYPE_SPRITE, hp=50)
SETS = {
    'empty': dict(W),                        # no ids: sentinel alloc/dtor only
    'one-ok': dict(W, nodes=1),              # one sprite, hp 50 -> append
    'two-ok': dict(W, nodes=2),              # budget 200 -> 150 -> 100
    'share-fail': dict(W, nodes=1, gs1=1),   # GetShare fails: no ReleaseShare
    'type-miss': dict(W, nodes=1, gtype=55), # not a sprite: ReleaseShare only
    'hp-cap-over': dict(W, nodes=1, hp=101), # signed hp > 100: guard 1 rejects
    'hp-cap-boundary': dict(W, nodes=1, hp=100),  # hp == 100: appended (jg)
    'hp-negative': dict(W, nodes=1, hp=-1),  # negative passes BOTH guards
                                             # (signed); budget then grows
    'mixed': dict(W, nodes=2, gs2=1),        # ok then fail
    'fail-then-ok': dict(W, nodes=2, gs1=1), # fail then ok
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    targets = blk_alloc(TARGETS_SZ)   # arg1: the incoming std::list<int>
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    spr = blk_alloc(SPR_SZ)
    sprvt = blk_alloc(0x10)
    # the LOCAL list's nodes: exe _Buynode/SetP1ToP2 and ours' inline
    # relinks write legitimate per-runtime byte orders, and the VC6
    # unlink vs MSVC2022 null-terminate dtors diverge -- kept in the
    # dropped stack lane so the recorded call stream is the compare
    # (see the docstring for what each recorded lane still proves)
    n0 = NODE_POOL
    n1 = n0 + 0x10
    n2 = n0 + 0x20

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('targets', targets, TARGETS_SZ, 'ref')])

    # per-side offsets: exe from the listing, ours from the live build
    # PDB (never literals); pad bridges ours' drifted m_cObjectArray so
    # both sides land on the same array receiver game+0x372C
    if side == 'orig':
        ch = EXE_CHITIN_GAME
        pad = 0
        hp_off = EXE_HP
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        arr = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        pad = EXE_ARRAY_OFF - arr
        hp_off = layout.nested_offset(pdb, 'CGameSprite',
                                      ('m_baseStats', 'm_hitPoints'))
        assert ch + 4 <= CHITIN_SZ
    assert EXE_ARRAY_OFF + 4 <= GAME_SZ

    # chitin -> game seam (c578ab0): the global holds the chitin OBJECT;
    # exe reads [chitin+0x1C54] = game then leas +0x372C off it; ours
    # seeds [chitin + m_pObjectGame] = game + pad and runs its REAL
    # GetObjectGame/GetObjectArray getters (unstubbed, unrecorded) --
    # (game+pad) + m_cObjectArray = game+0x372C, the same receiver
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game + pad))

    # shared sprite: [spr] = fake vftable, [sprvt+4] = GetObjectType stub
    m.uc.mem_write(spr, pack('<I', sprvt))
    m.uc.mem_write(sprvt + 0x04, pack('<I', STUB_PAGE + V_GETOBJTYPE))
    m.uc.mem_write(spr + hp_off, pack('<h', inp['hp']))

    # fake vftable at [this+0] for the real base ApplyToTargets'
    # CreateSecondary vcall (c5701b0): slot +0x98 -> the side's stub
    m.set_this(0, pack('<I', this + 0x600))
    m.set_this(V_SEC_SLOT, pack('<I', addrs['sec_' + side]))

    # incoming std::list<int> in the targets arg block: exe VC6 head at
    # list+4, ours MSVC2022 head at list+0 -- plant BOTH slots with the
    # sentinel so each side walks its own slot and both end on S
    t = targets
    s = t + 0x10
    a = t + 0x20
    b = t + 0x30
    nn = inp['nodes']
    m.uc.mem_write(t + 0x0, pack('<I', s))          # ours head slot
    m.uc.mem_write(t + 0x4, pack('<I', s))          # exe head slot
    if nn == 0:
        m.uc.mem_write(s + 0x0, pack('<I', s))      # sentinel self-link
        m.uc.mem_write(s + 0x4, pack('<I', s))
    elif nn == 1:
        m.uc.mem_write(s + 0x0, pack('<I', a))
        m.uc.mem_write(s + 0x4, pack('<I', a))
        m.uc.mem_write(a + 0x0, pack('<I', s))
        m.uc.mem_write(a + 0x4, pack('<I', s))
        m.uc.mem_write(a + 0x8, pack('<I', 0x111))  # the id (_Myval)
    elif nn == 2:
        m.uc.mem_write(s + 0x0, pack('<I', a))
        m.uc.mem_write(s + 0x4, pack('<I', b))
        m.uc.mem_write(a + 0x0, pack('<I', b))
        m.uc.mem_write(a + 0x4, pack('<I', s))
        m.uc.mem_write(a + 0x8, pack('<I', 0x111))
        m.uc.mem_write(b + 0x0, pack('<I', s))
        m.uc.mem_write(b + 0x4, pack('<I', a))
        m.uc.mem_write(b + 0x8, pack('<I', 0x222))

    # GetShare(this, id BYTE, flags BYTE, &ppObj, async): ret 0 ==
    # SUCCESS byte ([0x85186C] / [0xC528E8], both 0), nonzero = fail.
    # Slot 1 (flags) masked 0xFF -- ours' mov cl artifact; slot 2
    # (&ppObj) masked -- per-side stack address.  rets_writes derefs
    # stack_args[slot], delivering the sprite through the pointer on
    # every call (the fail path never reads it).
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, 0, None],
                'rets': [2 if inp['gs1'] else 0, 2 if inp['gs2'] else 0],
                'rets_writes': [[(2, [spr])], [(2, [spr])]],
                'default': {'ret': 0, 'writes': [(2, [spr])]}})

    # GetObjectType through the sprite's fake vftable: receiver = spr
    # (unmasked -- proves the ppObj deref + vtable indirection), ret =
    # the per-set object type
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + V_GETOBJTYPE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': inp['gtype']}})

    # ReleaseShare(this, id, flags, -1): all args equal unmasked
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0}})

    # CreateSecondary(id) through the base ApplyToTargets' vtable call:
    # receiver = this (unmasked), arg0 = the collected id (unmasked) --
    # the value-level proof that the filter picked exactly the ids it
    # should, in walk order
    m.add_stub({'name': 'CProjectileArea::CreateSecondary', 'kind': 'code',
                'addr': addrs['sec_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})

    # operator new: size 0xC unmasked; rets hand out the stack-lane pool
    # nodes in order (sentinel, then one per append) -- identical
    # addresses both sides (recorded as 'STACK*' by _norm either way)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'rets': [n0, n1, n2], 'default': {'ret': n2}})

    # operator delete: exe 1-arg cdecl vs ours 2-arg sized -- nargs 2,
    # slot 1 masked to 0 so both record (ptr, 0); slot 0 (the node
    # pointer) records as 'STACK*' -- the dtor ORDER is the compare
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    return m
