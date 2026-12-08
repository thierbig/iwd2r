"""0x475DC0 CGameArea::OnActionButtonUp -- the mouse-up select/move
handler: GetWorldCoordinates(pt) into a local, read
m_pGame->GetState(), and if m_selectSquare.left is still -1 (the down
handler never armed a selection square) exit immediately without
touching anything -- that early exit is the arm this case measures.

exe listing /tmp/t97e/475dc0.asm (entry 0x475DC0, thiscall, one stack
arg = const CPoint& pt, void return); ours compiled at 0x530950
(iwd2r.map), same shape: gwc call, state read, left == -1 compare,
exit.  Deltas the fixture carries:

1. GetWorldCoordinates is an sret thiscall on both sides (caller
   pushes [ptref, sret], callee ret 8 -- exe 0x5CDFC0 prologue
   `mov eax,[esp+8]` derefs the ptref / tail `ret 8`; ours' caller
   pushes ptref at 0x53095b and the sret local at 0x530964): twin
   stub 'gwc' (exe 0x5CDFC0 vs ours' map), no writes, rets 0,
   arg_masks [0, 0, 0] -- the raw this/sret pointers differ by
   construction (exe m_cInfinity at this+0x4CC, ours at this+0x4D0)
   and are not part of the contract.  The sret value is never read
   before the exit (both sides compare m_selectSquare directly), so
   leaving the buffer untouched is faithful.
2. exe reads the game state DIRECTLY ([this+0x234] -> word
   [game+0x1B96], 0x475de7/0x475ded) while ours calls the real
   CInfGame::GetState (0x63c200: `mov ax,[ecx+0x1b7c]` -- a plain
   member read, safe unrecorded over the planted blob).  Both planted:
   exe word [game+0x1B96], ours [game+game_pad+m_nState].
3. m_selectSquare.left == -1 is the same offset both sides (0x3DC,
   exe 0x475dde / ours layout-confirmed); m_pGame likewise (0x234).
   m_cInfinity is NOT planted: its slots sit at different offsets
   (0x4CC / 0x4D0) and this_init must stay byte-identical; the value
   is never dereferenced before the exit (gwc is stubbed).

Undriven arms (fixture waivers, not stepping around any code delta):
 1. Everything past the left == -1 check (exe 0x475e08 onward) is not
    driven:
    - the -1-reset tail ends in ours' real CInfGame::SetTempCursor
      (ours 0x40c315 ILT -> 0x64a360: SEH frame + helper calls) where
      the exe inlines a single `mov byte [game+0x1BA1],4` (0x47565a8).
      Driving the tail natively would run SEH setup over planted
      memory, and stubbing ours' side alone would break calls_eq (the
      exe has no call site to stub) -- waived, not a code-delta claim.
    - every path past the width/height/ptWorld/visibility gates ends
      in that tail or in deep machinery: the state==3
      GroupProtectPoint/camera arm calls 0x407280 (PARKED row -- a
      previous worker spent its budget there without a commit), the
      picked-object arm needs GetShare + the OnActionButton virtual,
      the state-else arm is the sprite-loop select machinery, and the
      plain-select arm is OnActionButtonClickTravel/Ground.
Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::OnActionButtonUp',
    'short': 'CGameArea::OnActionButtonUp',
    'exe': 0x475DC0,
    'ours': 'CGameArea::OnActionButtonUp',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gwc_orig': 0x5CDFC0,   # CInfinity::GetWorldCoordinates (sret)
        'gwc_ours': ('map', '?GetWorldCoordinates@CInfinity@@QAE?AVCPoint@@ABV2@@Z'),
        'chitin_orig': 0x8CF6DC,  # g_pBaldurChitin (g2 seam)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

# exe literals (listing /tmp/t97e/475dc0.asm):
EXE_OFF_PGAME = 0x234       # [this+0x234] (0x475de7)
EXE_OFF_SELECT = 0x3DC      # m_selectSquare.left (0x475dde)
EXE_OFF_MCI = 0x4CC         # m_cInfinity (0x475dd3; planted nowhere)
EXE_OFF_STATE = 0x1B96      # CInfGame state word (0x475ded)

THIS_SIZE = 0x800


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2
    import layout

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    pdb = Path(ctx['pdb'])
    ao = layout.our_offsets(pdb, 'CGameArea')
    ours_pgame = ao['m_pGame'][0]
    ours_select = ao['m_selectSquare'][0]
    ours_mci = ao['m_cInfinity'][0]
    ours_state = layout.our_offsets(pdb, 'CInfGame')['m_nState'][0]
    assert ours_pgame + 4 <= THIS_SIZE, hex(ours_pgame)
    assert ours_select + 4 <= THIS_SIZE, hex(ours_select)
    assert ours_mci + 4 <= THIS_SIZE, hex(ours_mci)

    g2offs = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    this_addr = blk_alloc(THIS_SIZE)
    pt_addr = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, THIS_SIZE,
                [('pt', pt_addr, 8, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin,
                                    {'tstop': 0, 'tcast': 0}, offs=g2offs)

    w = m.uc.mem_write
    # game state: exe word [game+0x1B96]; ours via the real GetState
    # member read (m_nState).
    w(game + EXE_OFF_STATE, struct.pack('<H', inp['state'] & 0xFFFF))
    w(game + game_pad + ours_state, struct.pack('<H', inp['state'] & 0xFFFF))

    # this-window: zero, then plant the two same-offset fields both
    # sides, then symmetric re-snapshot.  m_cInfinity stays zero (the
    # slots differ 0x4CC/0x4D0; the value is never dereferenced).
    w(this_addr, bytes(THIS_SIZE))
    w(this_addr + EXE_OFF_SELECT, struct.pack('<i', -1))
    w(this_addr + ours_select, struct.pack('<i', -1))
    w(this_addr + EXE_OFF_PGAME, struct.pack('<I', game))
    w(this_addr + ours_pgame, struct.pack('<I', game))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # GetWorldCoordinates twin (sret thiscall: caller pushes [ptref,
    # sret], callee ret 8); no writes, rets 0, all raw pointer args
    # masked out of the call record.
    m.add_stub({'name': 'gwc', 'kind': 'code',
                'addr': addrs['gwc_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                'default': {'ret': 0}})
    return m


W = dict(state=0)

SETS = {
    # m_selectSquare.left == -1: both sides exit without a single write
    # (exe 0x475de4 cmp / 0x475e02 je 0x4765af; ours je 0x5311b0).
    'left-minus-one': dict(W),
}
