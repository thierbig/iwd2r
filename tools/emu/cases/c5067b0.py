"""0x5067B0 CMessageSetDrawPoly::Run emu case.

c506530 shape (SetDirection::Run) plus the CBaldurMessage flag and a
three-way type gate:

    GetDeny dance (retry SHARED(4)/DENIED(5)) -- 0x599C70
    rc == SUCCESS:
      [chitin+0x497E] = 1            (m_bInMessageSetDrawPoly BYTE)
      vtbl slot+4 GetObjectType:
        '!' = 0x21 = TYPE_DOOR(33)      -> CGameDoor::SetDrawPoly(time)
        else 'A' = 0x41 = TYPE_TRIGGER(65) -> CGameTrigger::SetDrawPoly
        else 0x11 = TYPE_CONTAINER(17)  -> CGameContainer::SetDrawPoly
      [chitin+0x497E] = 0
      ReleaseDeny -- 0x59A010         (NOT run on deny-fail)

The flag: ours' CBaldurChitin embeds m_cBaldurMessage at 0x4888 and
GetBaldurMessage() returns &m_cBaldurMessage, so ours' flag is
chitin+0x4888+0xF6 = chitin+0x497E -- the SAME byte the exe writes
(DAT_008cf6dc+0x497e).  The chitin blob is sized 0x5000 so that byte
lives inside it; seeded 0xCC and compared as final state (deny-fail
keeps the poison, success sets show 1 -> 0 net zero).  ours'
GetBaldurMessage is stubbed inline_ok -> chitin+0x4888 (inert if the
build inlined the lea).

SetDrawPoly overloads are NON-virtual in the exe (direct calls
0x48B350/0x4D0230/0x481780 with (short)this[3] = m_time) and in ours
(src/CGameDoor.h:35 etc); stubbed both sides with DISTINCT rets
(11/22/33) so the eax proves WHICH overload ran; the SHORT arg is
masked 0xFFFF (VC6 pushes sub-dword params with a dead high word).
Sprite blob is vptr-only; game blob 0x100 pointer-only.  this_size
0xE (pack(2) message), m_time at +0xC.  Returns 'void'.

Sets: door / trigger / container (each gate arm), no-match (sprite
0x31: no SetDrawPoly, flag still toggles, ReleaseDeny runs), retry
(SHARED 4 -> DENIED 5 -> SUCCESS -- the --verbose flip), deny-fail
(DELETED 2: flag poison survives, NO ReleaseDeny), edges (id -1,
SHORT-floor time).
"""

import struct
from pathlib import Path

from layout import our_offsets

CHITIN_GAME_ORIG = 0x1C54      # exe [chitin+0x1c54] = CInfGame*
GETDENY_ORIG = 0x599C70
RELEASEDENY_ORIG = 0x59A010
SETDRAWPOLY_DOOR_ORIG = 0x48B350
SETDRAWPOLY_TRIGGER_ORIG = 0x4D0230
SETDRAWPOLY_CONTAINER_ORIG = 0x481780

FLAG_CHITIN = 0x497E           # m_bInMessageSetDrawPoly, both sides
BMSG_CHITIN = 0x4888           # ours' embedded CBaldurMessage base

CASE = {
    'name': 'CMessageSetDrawPoly::Run',
    'short': 'SetDrawPoly::Run',
    'exe': 0x5067B0,
    'ours': 'CMessageSetDrawPoly::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDrawPoly',
    'this_size': 0xE,
    'members': ('m_targetId', 'm_time'),
    'field_mapped': False,   # offsets asserted/read per side below
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': GETDENY_ORIG,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGame'
                               'Object@@I@Z'),
              'releasedeny_orig': RELEASEDENY_ORIG,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@'
                                   'Z'),
              'objtype_orig': 0x599A50,   # mapped-never-run anchor (c509b80)
              'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              'getbmsg_ours': ('map',
                               '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBald'
                               'urMessage@@XZ'),
              'sdp_door_orig': SETDRAWPOLY_DOOR_ORIG,
              'sdp_door_ours': ('map', '?SetDrawPoly@CGameDoor@@QAEXF@Z'),
              'sdp_trigger_orig': SETDRAWPOLY_TRIGGER_ORIG,
              'sdp_trigger_ours': ('map',
                                   '?SetDrawPoly@CGameTrigger@@QAEXF@Z'),
              'sdp_container_orig': SETDRAWPOLY_CONTAINER_ORIG,
              'sdp_container_ours': ('map',
                                     '?SetDrawPoly@CGameContainer@@QAEXF@Z')},
    'returns': 'void',
}

SETS = {
    'door': dict(id=0x1234, time=7, obj_type=0x21, share=()),
    'trigger': dict(id=0x1234, time=-2, obj_type=0x41, share=()),
    'container': dict(id=0x1234, time=0x7FFF, obj_type=0x11, share=()),
    # sprite type matches no gate arm: no SetDrawPoly, flag toggles,
    # ReleaseDeny still runs
    'no-match': dict(id=0x1234, time=5, obj_type=0x31, share=()),
    # SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny calls, one arm
    'retry': dict(id=0x1234, time=9, obj_type=0x21, share=(4, 5)),
    # DELETED(2): epilogue only -- flag poison survives, NO ReleaseDeny
    'deny-fail': dict(id=0x1234, time=1, obj_type=0x21, share=(2,)),
    # boundaries: id -1, SHORT-floor time
    'edges': dict(id=-1, time=-0x8000, obj_type=0x21, share=()),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        o_time = our_offsets(pdb, 'CMessageSetDrawPoly')['m_time'][0]
        o_target = our_offsets(pdb, 'CMessageSetDrawPoly')['m_targetId'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        o_target, o_time = 0x4, 0xC
        assert (o_target, o_time) == (0x4, 0xC)
        assert FLAG_CHITIN == BMSG_CHITIN + 0xF6   # exe == ours' embedded
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xE)
    sprite = blk_alloc(0x10)          # vptr only: SetDrawPoly stubbed
    vtbl = blk_alloc(0x10)            # slot +4 only
    # 0x5000: must cover chitin+0x497E (the m_bInMessageSetDrawPoly byte)
    chitin = blk_alloc(0x5000)
    game = blk_alloc(0x100)           # pointer-only: GetDeny stubbed
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xE, [])
    m.set_this(o_target, struct.pack('<i', inp['id']))
    m.set_this(o_time, struct.pack('<h', inp['time']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # flag poison: the success sets must overwrite it (1 then 0)
    m.uc.mem_write(chitin + FLAG_CHITIN, b'\xCC')
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage',
                    'kind': 'code', 'addr': addrs['getbmsg_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': chitin + BMSG_CHITIN}})

    hit = {'writes': [(2, [sprite])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit}
    if inp['share']:
        gs['rets'] = list(inp['share'])
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['objtype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['obj_type']}})
    # three direct overloads, DISTINCT rets prove which arm ran; SHORT
    # arg masked at declared width (dead high word in the push)
    for tag, ret in (('door', 11), ('trigger', 22), ('container', 33)):
        m.add_stub({'name': 'CGame*::SetDrawPoly ' + tag, 'kind': 'code',
                    'addr': addrs['sdp_' + tag + '_' + side],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [None, 0xFFFF],
                    'default': {'ret': ret}})
    return m
