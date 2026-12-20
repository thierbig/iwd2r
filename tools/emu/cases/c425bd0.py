"""0x425BD0 CBaldurChitin::ClearChatMessages() -> void.

Chat teardown fan-out (ours src/CBaldurChitin.cpp ClearChatMessages).
Listing 0x425bd0..0x425c0c (exe, all boundaries verified) vs ours:

    m_cBaldurMessage.m_cChatBuffer.          exe this+0x4890 -> 0x442ca0 /
        ClearMessages()                      ours ?ClearMessages@CChatBuffer
    if (m_pEngineWorld [this+0x1C88])        exe -> 0x692690 / ours
        m_pEngineWorld->                     ?ClearChatMessages@
        ClearChatMessages()                  CScreenWorld
    if (m_pEngineMP [this+0x1C90])           EXE-ONLY arm -> FUN_0064d690
        -> ClearChatMessages()               = CScreenMultiPlayer::
                                             ClearChatMessages -- MP lobby
                                             screen member, deliberately
                                             ABSENT in ours (ADR 0002
                                             trimming; survey-159 DROP,
                                             docs/wso/probe-list.json:
                                             "our src has no
                                             CScreenMultiPlayer class nor
                                             0x64D690").  Stubbed exe-side
                                             inline_ok so the intentional
                                             divergence stays out of the
                                             compared stream (c43d590
                                             precedent).
    if (m_pEngineWorldMap [this+0x1C9C])     exe TAIL-JMP 0x6a01c0 /
        m_pEngineWorldMap->                  ours ?ClearChatMessages@
        ClearChatMessages()                  CScreenWorldMap

Comparison surface = stub stream (returns 'void'; no stores on either
side).  Screen pointers are planted with one shared screen blk (equal
both sides, so the world/worldmap receiver lanes compare) at EACH SIDE'S
OWN slot: exe 0x1C88/0x1C90/0x1C9C, ours m_pEngineWorld (asserted ==
0x1C88 here) and m_pEngineWorldMap live -- ours' world-map slot sits at
a different offset than the exe's 0x1C9C and ours has no MP-lobby
member at all (plants are pre-construction uc.mem_write, so final_state
never sees them; the per-side slots only steer each side's own loads).
The chat-buffer receiver DOES differ by that same accepted layout
divergence (exe this+0x4890 vs ours live, via layout.nested_offset
CBaldurChitin ('m_cBaldurMessage', 'm_cChatBuffer')), so the
ClearMessages stub masks the receiver arg (arg_masks [0] -- c405f60
precedent) and ours' receiver offset is asserted in build() against the
exe-side CB_REL the listing pins.

Stub table: CChatBuffer::ClearMessages + CScreenWorld::ClearChatMessages
+ CScreenWorldMap::ClearChatMessages real both sides (thiscall, 0 stack
args); FUN_0064d690 exe-only inline_ok stub.  The exe tail-jmp means the
WorldMap stub's ret returns straight to ClearChatMessages' caller, same
as ours' call shape -- one stub firing either way.

Sets walk the NULL arms: none / world only / worldmap only / both / the
exe-only MP arm alone / MP + both SP screens (full exe stream).

Expected verdicts: all six sets EQUAL.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
CB_REL = 0x4890          # CBaldurChitin::m_cBaldurMessage.cChatBuffer
WORLD_REL = 0x1C88       # CBaldurChitin::m_pEngineWorld
MP_REL = 0x1C90          # exe-only MP lobby screen pointer
WMAP_REL = 0x1C9C        # CBaldurChitin::m_pEngineWorldMap

CASE = {
    'name': 'CBaldurChitin::ClearChatMessages',
    'short': 'ClearChatMessages',
    'exe': 0x425BD0,
    'ours': ('map', '?ClearChatMessages@CBaldurChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'cb': 0x442CA0,
        'cb_ours': ('map', '?ClearMessages@CChatBuffer@@QAEXXZ'),
        'sw': 0x692690,
        'sw_ours': ('map', '?ClearChatMessages@CScreenWorld@@QAEXXZ'),
        # exe-only MP lobby screen member (see docstring)
        'mp': 0x64D690,
        'swm': 0x6A01C0,
        'swm_ours': ('map', '?ClearChatMessages@CScreenWorldMap@@QAEXXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        # ours' chat buffer: live offset (DIFFERS from exe CB_REL -- the
        # accepted CBaldurChitin layout divergence; both asserted below)
        ours_cb = layout.nested_offset(
            pdb, 'CBaldurChitin', ('m_cBaldurMessage', 'm_cChatBuffer'))
        off = layout.our_offsets(pdb, 'CBaldurChitin')
        assert off['m_pEngineWorld'][0] == WORLD_REL
        ours_wmap = off['m_pEngineWorldMap'][0]   # != exe WMAP_REL
    else:
        ours_cb = ours_wmap = None

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])

    screen = blk_alloc(0x400)

    # -- plants ------------------------------------------------------------
    # each side reads its own slots; plants are pre-construction, so
    # final_state never sees them
    for rel, on in ((WORLD_REL, inp['world']), (MP_REL, inp['mp']),
                    (WMAP_REL, inp['wmap'])):
        m.uc.mem_write(this + rel, struct.pack('<I', screen if on else 0))
    if side == 'ours':
        m.uc.mem_write(this + ours_wmap,
                       struct.pack('<I', screen if inp['wmap'] else 0))
        assert ours_cb != CB_REL     # the documented divergence, live

    # -- stubs -------------------------------------------------------------
    # receiver arg masked: exe calls on this+0x4890, ours on this+live
    # (same accepted layout divergence -- asserted on both sides above)
    m.add_stub({'name': 'CChatBuffer::ClearMessages', 'kind': 'code',
                'addr': a('cb'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::ClearChatMessages', 'kind': 'code',
                'addr': a('sw'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe-only: CScreenMultiPlayer::ClearChatMessages, MP lobby screen
        # member -- intentionally absent in ours (ADR 0002, survey-159 DROP)
        m.add_stub({'name': 'CScreenMultiPlayer::ClearChatMessages',
                    'kind': 'code', 'addr': a('mp'), 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CScreenWorldMap::ClearChatMessages', 'kind': 'code',
                'addr': a('swm'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m


W = dict(world=0, mp=0, wmap=0)

SETS = {
    # all three pointers NULL: chat buffer teardown only
    'none': dict(W),
    # m_pEngineWorld non-NULL only
    'world': dict(W, world=1),
    # m_pEngineWorldMap non-NULL only (exe tail-jmp path)
    'worldmap': dict(W, wmap=1),
    # both SP screens non-NULL
    'both': dict(W, world=1, wmap=1),
    # exe-only MP arm alone: exe fires the inline_ok stub, ours skips
    'mp': dict(W, mp=1),
    # full exe stream: chat buffer, world, MP arm, world map
    'mp-both': dict(W, world=1, mp=1, wmap=1),
}
