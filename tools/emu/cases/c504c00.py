"""0x504C00 CMessageReputationChange::Run() -- void, no args.

    g_pBaldurChitin->GetBaldurMessage()->m_bInReputationChange = TRUE;
    g_pBaldurChitin->GetObjectGame()->ReputationAdjustment(m_deltaRep, FALSE);
    g_pBaldurChitin->GetBaldurMessage()->m_bInReputationChange = FALSE;

The exe inlines everything: two byte stores at [chitin+0x497D]
(exe m_cBaldurMessage @0x4888 + m_bInReputationChange @0xF5), a WORD
read of m_deltaRep at this+0xC, and the game pointer at
[chitin+0x1C54]; the only real call is
CInfGame::ReputationAdjustment(SHORT, int) at 0x5BDC00.

KNOWN LAYOUT DIVERGENCE (benign, normalized here -- no src change):
ours' CBaldurChitin embeds CBaldurMessage at 0x48B0, not the exe's
0x4888 (m_pObjectGame 0x1C54 and m_pEngineWorld 0x1C88 do match; the
0x28 drift is in between, ours' object is self-consistent and
CBaldurChitin is never exchanged with the exe, so this is not a wire
format).  Left uncorrected the flag stores would land at different
absolute addresses (chitin+0x497D vs +0x49A5) and DIFF on address
alone.  The fixture therefore plants OURS' chitin global 0x28 lower
than the exe's, inside one tracked heap block: ours' accesses
(base+0x1C54 read, +0x48B0 CBaldurMessage ptr, +0xF5 flag store) shift
back onto the exe's absolute addresses, so the TRUE->FALSE store pair
IS compared byte-for-byte at heap+0x497D (0xAB poison -> 1 -> 0 on
both sides).  The one side effect is the m_pObjectGame read: exe reads
heap+0x1C54, ours heap+0x1C2C -- both offsets are planted with the
same game pointer on BOTH sides, so the inert duplicate is equal input
and the compared behavior is unaffected.

The exe loads m_deltaRep with `mov cx, word ptr [ecx+0xC]` and pushes
the whole ECX, so the high word is dead garbage (Task 165 pattern) --
the stub masks that argument at its declared SHORT width (0xFFFF).
GetBaldurMessage/GetObjectGame live out of line in ours (CBaldurChitin.cpp,
called across the TU) while the exe inlined them, so they get one-sided
ours-side stubs returning the shifted CBaldurMessage / game addresses.

Differentiation across sets is the masked SHORT argument: m_deltaRep
sweeps +5 / -3 / 0 / SHRT_MIN / SHRT_MAX and the ReputationAdjustment
arg flips with it (visible with --verbose); the stub is void, so no
stub writes happen (kept-writes 0/0).
"""

import struct
from pathlib import Path

# exe side: frozen-binary offsets (ours build() asserts the live ones).
CHITIN_MSG_EXE = 0x4888    # CBaldurChitin::m_cBaldurMessage (exe embedding)
MSG_FLAG_EXE = 0xF5        # CBaldurMessage::m_bInReputationChange
CHITIN_GAME_EXE = 0x1C54   # CBaldurChitin::m_pObjectGame (matches ours)

CASE = {
    'name': 'CMessageReputationChange::Run',
    'short': 'MsgReputationChange::Run',
    'exe': 0x504C00,
    'ours': ('map', '?Run@CMessageReputationChange@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageReputationChange',
    'this_size': 0x10,        # 0xC CMessage head + SHORT m_deltaRep (+pad)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'reputadj_orig': 0x5BDC00,
              'reputadj_ours': ('map',
                                '?ReputationAdjustment@CInfGame@@QAEXFH@Z'),
              'getmsg_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@'
                                     'QAEPAVCBaldurMessage@@XZ'),
              'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@'
                                      'QAEPAVCInfGame@@XZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CBaldurChitin')
        chitin_msg = oc['m_cBaldurMessage'][0]
        chitin_game = oc['m_pObjectGame'][0]
        msg_flag = layout.our_offsets(
            pdb, 'CBaldurMessage')['m_bInReputationChange'][0]
        msg = layout.our_offsets(pdb, 'CMessageReputationChange')
        assert msg['m_deltaRep'][0] == 0xC, 'm_deltaRep moved'
        assert chitin_game == CHITIN_GAME_EXE, 'm_pObjectGame moved'
        assert msg_flag == MSG_FLAG_EXE, 'm_bInReputationChange moved'
    else:
        chitin_msg, chitin_game, msg_flag = (
            CHITIN_MSG_EXE, CHITIN_GAME_EXE, MSG_FLAG_EXE)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    game = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(4, struct.pack('<I', 0xDEADBEEF))                # m_targetId
    m.uc.mem_write(this + 0xC, struct.pack('<h', inp['delta']))  # m_deltaRep
    # the chitin object lives in one tracked heap block; ours' base sits
    # SHIFT bytes lower so every ours-side access lands on the exe's
    # absolute address (see module docstring)
    shift = chitin_msg - CHITIN_MSG_EXE
    hc = m.preseed_heap(0x4C00, b'', 0)     # tracked 'heap' region
    chitin = hc - shift                     # exe: hc, ours: hc - 0x28
    m.uc.mem_write(this + 0, struct.pack('<I', 0))   # keep this snapshot 0
    # m_pObjectGame: exe reads chitin+0x1C54, ours reads
    # (hc-0x28)+0x1C54 = hc+0x1C2C -- plant both offsets, both sides
    m.uc.mem_write(chitin + CHITIN_GAME_EXE, struct.pack('<I', game))
    m.uc.mem_write(hc - shift + chitin_game, struct.pack('<I', game))
    # poison the one live flag address both sides store to
    m.uc.mem_write(hc + CHITIN_MSG_EXE + MSG_FLAG_EXE, b'\xAB')
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'ours':
        # exe inlined both accessors; ours calls them out of line
        # inline_ok: executed for their return value, dropped from the
        # compared call list (the exe has no counterpart calls)
        m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage',
                    'kind': 'code', 'addr': addrs['getmsg_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': chitin + chitin_msg}})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'kind': 'code', 'addr': addrs['getgame_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': game}})
    m.add_stub({'name': 'CInfGame::ReputationAdjustment', 'kind': 'code',
                'addr': addrs['reputadj_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'arg_masks': [None, 0xFFFF, None]})
    return m


SETS = {
    'set1-pos':    dict(delta=5),
    'set2-neg':    dict(delta=-3),
    'set3-zero':   dict(delta=0),
    'set4-min':    dict(delta=-0x8000),
    'set5-max':    dict(delta=0x7FFF),
}
