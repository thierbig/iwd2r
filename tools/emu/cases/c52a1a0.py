"""0x52A1A0 CProjectile::DeliverEffects() -- deliver held effects to the target.

Exe (docs/evidence/52A1A0.md): GetShare 0x599A50 loop (retry while SHARED 4 /
DENIED 5, early return on any other non-SUCCESS result), then by object type
([pobj+4] through the vtable slot-1 call [eax+4], both sides a symmetric
stub hook -- the exe's real slot-1 target is not recoverable from the
evidence and a mis-pin there executes a deleting-dtor `ret 4` through the
no-arg virtual call and skews esp past the epilogue):
type 49 (TYPE_SPRITE, byte at 0x84C507) takes the sprite arm -- OnList
0x4E7120 on the projectile-immunity bit array at pobj+0xAA8, else the spell
level gate [pobj+0xAFC+4*level] with level < 9 -- immune path deletes each
m_effectList node's effect through its vtable deleting dtor, real
CObList_RemoveAll 0x7FB278, static FeedBackImmuneToResource 0x4C4330 (cdecl,
caller pops 8), ReleaseShare 0x599E70 and returns; non-sprite types take the
delete path (same dtor walk + RemoveAll + ReleaseShare, no feedback).
Otherwise the message arm: local std::list (ctor 0x55BB90 eagerly news the
0xC sentinel), per effect new CMessageAddEffect (0x10) + push_back 0x5371C0
(0xC node), RemoveAll, new CMessageGroup 0x5152C0 (0x18 object, ctor copies
the list by const& -> sentinel + one node per element), handler AddMessage
0x4F7500 (msg, FALSE), local list teardown through node helper 0x44AD80
(unlink + operator delete 0x7FC984), ReleaseShare.

Ours (src/CProjectile.cpp:2922) matches arm for arm.  The getter chain is
the only shape difference: the exe folds g_pBaldurChitin -> GetObjectGame
-> GetObjectArray -> GetMessageHandler into loads/leas ([0x8CF6DC], then
[chitin+0x1C54], lea [game+0x372C], lea [chitin+0x4980]), while ours calls
them out-of-line -- GetObjectGame/GetMessageHandler are single-side
inline_ok stubs returning the same folded values (game, chitin+0x4980);
GetObjectArray/GetDerivedStats/OnList run REAL on both sides and the type
byte arrives through the same slot-1 stub hook on both sides.
Ours' derived-stats arm addresses the same fixture bytes as the exe:
m_derivedStats sits at pobj+0x920 and CDerivedStats asserts pin the
immunities at +0x188/+0x1DC, i.e. exe's pobj+0xAA8 / pobj+0xAFC literals.

Symmetric plumbing stubs:
- operator new 0x7FC95B / ??2@YAPAXI@Z strict and compared, scripted
  returns carved 0x20-strided from one pool block, in exe allocation order
  (message sets: [sentinel, msg, node]*effects + [group, copy-sentinel,
  copy-node]*; sizes compared).
- operator delete (exe 0x7FC984 cdecl / ours sized ??3@YAXPAXI@Z cdecl +
  unsized ??3@YAXPAX@Z cdecl, both caller-balanced) inline_ok: the exe's
  RemoveAll frees nothing (blocks=0) while ours' compat RemoveAll deletes
  its nodes (push 0xC sized delete), and the teardown node counts differ.
- CGameObject::GetObjectType behind vtable slot 1 strict and compared on
  both sides (same scripted type byte; the call records prove both sides
  dispatch the slot at 0x52A21C / 0x52A28B).
- deleting dtor (exe nop-pad trampoline 0x52A47E, 4 bytes of magic spill
  into the never-executed next function at 0x52A480 / ours' real
  ??_ECGameEffect@@UAEPAXI@Z) strict and compared -- proves the delete
  walks fire in the same order and count on both sides.
- GetShare/ReleaseShare/AddMessage/FeedBackImmuneToResource strict and
  compared; GetShare scripts its result sequence and writes the object
  pointer into the out-slot (rets_writes).

Sets cover: DENIED early return (no ReleaseShare), SHARED retry x2 then the
immune arm, sprite message arm with one effect, sprite immune arm via the
spell-level table, and the full two-effect message arm.

Second read (task 259), whole listing 0x52A1A0-0x52A480 against the source
(src/CProjectile.cpp:2950): same, no src change.  Ticked: GetShare loop
(SHARED/DENIED retry at 0x52A1BD, SUCCESS gate 0x52A205, unsigned word
compares), TYPE_AIBASE gate 0x52A21F, both delete walks (NULL data skipped),
TYPE_SPRITE gate 0x52A28E, OnList, unsigned level < 9 at 0x52A2C4, level
cell [pobj+0xAFC+4*level] != 0, FeedBackImmuneToResource(pSprite,
&m_sourceRes), the message arm (inlined CMessageAddEffect: source +4, target
+8, effect +0xC; CMessageGroup 0x5152C0; AddMessage(msg, FALSE);
ReleaseShare with THREAD_ASYNCH, INFINITE in both exits).  CASE GAPS closed:
every set had the TYPE_AIBASE bit, so the first delete path
(0x52A227-0x52A24E: dtor per effect, RemoveAll, ReleaseShare, no message)
never ran -> sets noai (two effects) and noai-0 (none).  NOT run, said
here: operator new answering NULL for an effect message (0x52A39D) or for
the group (0x52A3F4) -- out-of-memory arms only; the exe's NULL checks are
the inlined ctor guard, ours calls its real ctor on the NULL.
"""

import struct

CASE = {
    'name': 'CProjectile::DeliverEffects()',
    'short': 'CProjectile::DeliverEffects',
    'exe': 0x52A1A0,
    'ours': ('map', '?DeliverEffects@CProjectile@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x192,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'feedback_orig': 0x4C4330,
        'feedback_ours': ('map', '?FeedBackImmuneToResource@CGameEffect@@SAXPAVCGameSprite@@ABVCResRef@@@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'opdel_orig': 0x7FC984,
        'opdel1_ours': ('map', '??3@YAXPAXI@Z'),
        'opdel2_ours': ('map', '??3@YAXPAX@Z'),
        'gdtor_orig': 0x52A47E,
        'gdtor_ours': ('map', '??_ECGameEffect@@UAEPAXI@Z'),
        'getobjgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gethandler_ours': ('map', '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
    },
    'returns': 'void',
}

# exe's folded getter constants (docs/evidence/52A1A0.md)
EXE_GAME_LOAD = 0x1C54     # mov ecx,[chitin+0x1C54]
EXE_ARRAY_LEA = 0x372C     # lea edx,[game+0x372C]  (== ours' m_cObjectArray)
EXE_HANDLER_LEA = 0x4980   # lea eax,[chitin+0x4980]
EXE_GLOBAL_CHITIN = 0x8CF6DC
EXE_ONLIST_THIS = 0xAA8    # lea ecx,[pobj+0xAA8]
EXE_LEVELS = 0xAFC         # [pobj+0xAFC + 4*level]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    # only [chitin+0x1C54] is ever LOADED (game ptr); the +0x372C array and
    # +0x4980 handler sites are lea'd (address arithmetic, never dereferenced
    # -- GetShare/ReleaseShare/AddMessage are stubs), so the blocks can be
    # small as long as the folded VALUES stay equal on both sides
    chitin = blk_alloc(0x1C80)
    game = blk_alloc(0x20)       # CInfGame fixture (exe leas +0x372C inside)
    pobj = blk_alloc(0xB40)      # CGameSprite fixture (arm reads at +0xAA8/0xAFC)
    eff = blk_alloc(0x20)        # one CGameEffect fixture shared by all nodes
    vt = blk_alloc(0x10)         # shared vtable: slot 0 deleting dtor, slot 1 GetObjectType
    pool = blk_alloc(0x300)      # scripted operator-new returns
    handler = chitin + EXE_HANDLER_LEA

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    gdtor = addrs['gdtor_orig'] if side == 'orig' else addrs['gdtor_ours']
    # Slot 1 GetObjectType: a stub hook on BOTH sides (c431140 waiver-6 /
    # c4525cc precedent).  The exe's slot-1 target is not recoverable from
    # the evidence and a mis-pin there (a scalar-deleting dtor ends `ret 4`)
    # runs through the no-arg virtual call and skews esp past the epilogue.
    # Both sides get the same scripted type byte; the strict call records
    # prove both sides actually dispatch the slot.
    gotype = STUB_PAGE + 0x60
    m.uc.mem_write(vt, struct.pack('<II', gdtor, gotype))

    # effect vtable pointer + zeroed effect body
    m.uc.mem_write(eff, struct.pack('<I', vt))

    # this: ids, spell level, source resref, effect list header
    m.uc.mem_write(this + 0x6E, struct.pack('<H', 3))
    m.uc.mem_write(this + 0x72, struct.pack('<H', inp['tid']))
    m.uc.mem_write(this + 0x76, struct.pack('<H', inp['tid'] + 1))
    m.uc.mem_write(this + 0x186, struct.pack('<I', inp['level']))
    m.uc.mem_write(this + 0x18A, b'SHAME\x00\x00\x00')
    nodes = [blk_alloc(12) for _ in range(inp['effects'])]
    for i, node in enumerate(nodes):
        nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
        prv = nodes[i - 1] if i > 0 else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, prv, eff))
    head = nodes[0] if nodes else 0
    tail = nodes[-1] if nodes else 0
    m.uc.mem_write(this + 0x7E, struct.pack('<7I', 0, head, tail,
                                            len(nodes), 0, 0, 10))

    # sprite fixture: type byte, immunity bit array zeros, spell-level cell
    m.uc.mem_write(pobj, struct.pack('<I', vt))
    m.uc.mem_write(pobj + 4, struct.pack('<B', inp['type']))
    m.uc.mem_write(pobj + EXE_LEVELS + 4 * inp['level'],
                   struct.pack('<I', inp['lvlval']))

    # chitin fixture: the exe loads the game pointer from +0x1C54
    m.uc.mem_write(chitin + EXE_GAME_LOAD, struct.pack('<I', game))
    if side == 'orig':
        # exe reads g_pBaldurChitin from its image data
        m.uc.mem_write(EXE_GLOBAL_CHITIN, struct.pack('<I', chitin))

    # re-snapshot: the planted list/types are the INITIAL state
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # strict, compared: GetShare with scripted result sequence
    rets = inp['rets']
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                      'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                      'nargs': 4, 'pop': 16,
                      'arg_masks': [0xFFFFFFFF, 0xFF, 0, 0],
                      'rets': list(rets),
                      'rets_writes': [[(2, [pobj])] for _ in rets]})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                      'addr': gotype, 'conv': 'thiscall',
                      'nargs': 0, 'pop': 0,
                      'default': {'ret': inp['type']}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                      'addr': addrs['release_' + side], 'conv': 'thiscall',
                      'nargs': 3, 'pop': 12,
                      'arg_masks': [0xFFFFFFFF, 0xFF, 0],
                      'default': {'ret': 0}})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                      'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                      'nargs': 2, 'pop': 8,
                      'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                      'default': {'ret': 0}})
    m.add_stub({'name': 'CGameEffect::FeedBackImmuneToResource',
                      'kind': 'code', 'addr': addrs['feedback_' + side],
                      'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                      'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                      'default': {'ret': 0}})
    m.add_stub({'name': 'CGameEffect::~CGameEffect (deleting)',
                      'kind': 'code',
                      'addr': addrs['gdtor_' + side], 'conv': 'thiscall',
                      'nargs': 1, 'pop': 4, 'arg_masks': [0xFFFFFFFF],
                      'default': {'ret': 0}})

    # strict, compared: operator new with scripted returns in exe order.
    # message arm per effect: [0xC list sentinel, 0x10 CMessageAddEffect,
    # 0xC push_back node]; then [0x18 CMessageGroup object, 0xC copy
    # sentinel, 0xC copy node per effect].  Delete/immune/denied sets
    # allocate nothing.
    ne = inp['effects']
    seq = []
    if ne:
        seq.append(0xC)
        for _ in range(ne):
            seq += [0x10, 0xC]
        seq.append(0x18)
        seq.append(0xC)
        for _ in range(ne):
            seq.append(0xC)
    rets_new = [pool + 0x20 * k for k in range(len(seq))]
    m.add_stub({'name': 'operator new', 'kind': 'code',
                      'addr': addrs['opnew_' + side], 'conv': 'cdecl',
                      'nargs': 1, 'pop': 0, 'arg_masks': [0xFFFFFFFF],
                      'rets': rets_new})

    # inline_ok plumbing: operator delete (counts differ by design) and
    # ours-only folded getters (the exe inlines them to loads/leas)
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['opdel_orig'],
                      'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                      'arg_masks': [0], 'action': 'free', 'inline_ok': True}
                     if side == 'orig' else
                     {'name': 'operator delete', 'kind': 'code',
                      'addr': addrs['opdel1_ours'], 'conv': 'cdecl',
                      'nargs': 2, 'pop': 0, 'arg_masks': [0, 0xFF],
                      'action': 'free', 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator delete (unsized)', 'kind': 'code',
                          'addr': addrs['opdel2_ours'], 'conv': 'cdecl',
                          'nargs': 1, 'pop': 0, 'arg_masks': [0],
                          'action': 'free', 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                          'kind': 'code', 'addr': addrs['getobjgame_ours'],
                          'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                          'arg_masks': [0],
                          'default': {'ret': game}, 'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetMessageHandler',
                          'kind': 'code', 'addr': addrs['gethandler_ours'],
                          'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                          'arg_masks': [0],
                          'default': {'ret': handler}, 'inline_ok': True})
    return m


SETS = {
    # Dispatch constants from the exe image: [0x851870]=4 and [0x851871]=5 are
    # the two RETRY share results, [0x85186c]=0 is the sprite-share result,
    # [0x84c507]=49 is the sprite object type (0x84c501=1 gates the compare).
    # DENIED: share result 3 (not 0/4/5) -> 0x52A46A early return
    'denied': dict(rets=[3], type=49, level=9, effects=0, tid=0x1234,
                   lvlval=0),
    # SHARED retry twice (result 5), then 0 -> sprite arm, immune via level 8
    'retry-del': dict(rets=[5, 5, 0], type=49, level=8, effects=1,
                      tid=0x1235, lvlval=0x111),
    # sprite (type 49), empty OnList + empty level cell -> message arm
    'msg-1': dict(rets=[0], type=49, level=9, effects=1, tid=0x1236,
                  lvlval=0),
    # sprite, spell level 8 with a nonzero level cell -> immune arm
    'immune': dict(rets=[0], type=49, level=8, effects=1, tid=0x1237,
                   lvlval=0x111),
    # odd non-sprite type (51 != 49) -> message arm, two effects
    'msg-2': dict(rets=[0], type=51, level=9, effects=2, tid=0x1238,
                  lvlval=0),
    # Second read: no TYPE_AIBASE bit (0x84C501 = 1) -> first delete path:
    # deleting dtor per effect, RemoveAll, ReleaseShare, no message
    'noai': dict(rets=[0], type=2, level=9, effects=2, tid=0x1239, lvlval=0),
    'noai-0': dict(rets=[0], type=0, level=9, effects=0, tid=0x123A,
                   lvlval=0),
}
