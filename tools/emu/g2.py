"""Shared G2-seam + big-blob fixtures for emu cases (c580b30/c578ab0 rule).

The G2 seam plants a self-consistent chitin -> CInfGame ->
CGameObjectArray chain on BOTH sides so the array accessors run NATIVE
in-emulation and still yield byte-identical addresses:

  exe:   g_pBaldurChitin (0x8CF6DC) -> chitin; [chitin+0x1C54] = game;
         array = game + 0x372C (inline lea in every caller).
  ours:  g_pBaldurChitin (map symbol) -> chitin;
         [chitin + CBaldurChitin::m_pObjectGame] = game + game_pad with
         game_pad = 0x372C - ours CInfGame::m_cObjectArray, so the real
         GetObjectGame/GetObjectArray code computes game + 0x372C too.

Time-stop (m_nTimeStop / m_nTimeStopCaster) is dual-planted per side:
exe at game+0x4B40/+0x4B44, ours at game+game_pad+<live offsets>.  The
VALUES are equal, only the locations differ, which is safe because
game/chitin live in the aux region ('other' per machine.py _region() --
never replayed or compared).

The aux region exists because machine.py's bump area is 32 KB and
CInfGame (>= 0x4B48) + CBaldurChitin (>= 0x1C58) alone overflow it.
Reset AUX_PTR in build() exactly like BLK_PTR, then aux_alloc() the
big blobs inp-independently so both sides land at identical addresses.
"""

import struct

# exe-side seams, frozen listing literals (evidence 578AB0.md et al.)
EXE_G_GAME_MEMBER = 0x1C54        # `mov eax,[ecx+0x1C54]` CBaldurChitin
EXE_ARRAY_OFF = 0x372C            # `lea ecx,[eax+0x372C]` CInfGame
EXE_TIMESTOP = 0x4B40             # `cmp dword ptr [game+0x4B40],edi`
EXE_TIMESTOP_CASTER = 0x4B44      # `cmp [game+0x4B44],m_id`

# exe-mandated blob minimums (covers the reads above with slack)
GAME_SZ = 0x4B60
CHITIN_SZ = 0x1C60

# Big-blob arena (see module docstring).  'other'-region writes are
# exempt from the state compare, so per-side plants at different
# offsets are safe; mem_map inside build() has precedent (c44ba90).
AUX_LO, AUX_SZ = 0x13000000, 0x20000
AUX_PTR = [AUX_LO]


def aux_alloc(size):
    size = (size + 0xF) & ~0xF
    assert AUX_PTR[0] + size <= AUX_LO + AUX_SZ, hex(AUX_PTR[0])
    out = AUX_PTR[0]
    AUX_PTR[0] += size
    return out


def ours_g2_offsets(pdb):
    """Live ours-side offsets (never hard-code: layout drift is per-side)."""
    import layout
    ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    cg = layout.our_offsets(pdb, 'CInfGame')
    return {
        'ch': ch,
        'arr': cg['m_cObjectArray'][0],
        'ts': cg['m_nTimeStop'][0],
        'tsc': cg['m_nTimeStopCaster'][0],
    }


def plant_g2(m, side, addrs, game, chitin, inp, offs=None):
    """Plant the seam on `side`; returns (game_pad, arrobj).

    inp: tstop (int, signed dword), tcast (caster id).  offs is the
    ours_g2_offsets() dict, required for side == 'ours'.
    """
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, struct.pack('<I', game))
        m.uc.mem_write(game + EXE_TIMESTOP, struct.pack('<i', inp['tstop']))
        m.uc.mem_write(game + EXE_TIMESTOP_CASTER,
                       struct.pack('<I', inp['tcast'] & 0xFFFFFFFF))
        game_pad = 0
    else:
        assert offs is not None, 'plant_g2("ours") needs offs'
        assert offs['ch'] + 4 <= CHITIN_SZ, hex(offs['ch'])
        game_pad = EXE_ARRAY_OFF - offs['arr']
        assert game_pad + max(offs['ts'], offs['tsc']) + 4 <= GAME_SZ, \
            hex(game_pad)
        m.uc.mem_write(chitin + offs['ch'], struct.pack('<I', game + game_pad))
        m.uc.mem_write(game + game_pad + offs['ts'], struct.pack('<i', inp['tstop']))
        m.uc.mem_write(game + game_pad + offs['tsc'],
                       struct.pack('<I', inp['tcast'] & 0xFFFFFFFF))
    arrobj = game + EXE_ARRAY_OFF        # self-referential: load or lea agree
    m.uc.mem_write(arrobj, struct.pack('<I', arrobj))
    return game_pad, arrobj
