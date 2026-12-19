"""CGameArea::SetSong (exe 0x479CC0) vs ours -- song-slot store switch.

exe decode (0x479CC0..0x479D7C, no calls, BOOL return):
- 0x479cc0 movsx eax, word ptr [esp+4] (SHORT slot, sign-extended);
  0x479cc5 cmp eax,9 / 0x479cc8 ja 0x479d78 -> xor eax,eax / ret 8
  (FALSE; unsigned ja so a negative slot -1 movsx'es to 0xFFFFFFFF and
  exits FALSE with slots 10+).
- 0x479cce jmp dword ptr [eax*4 + 0x479d80]: ten-arm jump table to
  0x479cd5 + 0x10*k.
- Each arm k: movsx eax, byte ptr [esp+8] (the song byte is SIGNED --
  0x479cd5/0x479ce5/... movsx, so 0x80..0xFF land as negative dwords),
  mov dword ptr [ecx+0x5c+4*k], eax, mov eax,1, ret 8 (TRUE).  The ten
  dwords are the CAreaSoundsAndMusic music fields flattened at
  this+0x5c..0x80 (m_headerSound at +0x5c, DWORD fields +0/+4/+8...).

Ours (src/CGameArea.cpp CGameArea::SetSong) has the identical switch
over m_headerSound's ten DWORD fields (src/CGameArea.h CAreaSoundsAndMusic,
m_headerSound at +0x5C).  The known deviation is the song byte's
promotion: ours takes BYTE (uint8_t, compat/win_types.h) so MSVC2022
zero-extends, the exe's char param sign-extends (0x479cd5 movsx) -- the
song-neg set pins 0xFFFFFF80 vs 0x80 on the stored dword and drives the
fix (in-function static_cast<signed char> chain, the 0x479E80 PlaySong
4c8320f04 precedent).

No callees on either side: the case compares the kept this-window
writes and the BOOL return only.  Ours-side field offsets come from the
build PDB via layout.nested_offset, asserted against the exe literals.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::SetSong',
    'short': 'c479cc0',
    'exe': 0x479CC0,
    'ours': 'CGameArea::SetSong',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,    # covers the last store this+0x80..0x84
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
    'vptr_norm': True,
}

_SONG_FIELDS = (
    'm_dayMusic', 'm_nightMusic', 'm_battleWinningMusic',
    'm_battleStandOffMusic', 'm_battleLosingMusic', 'm_alt1Music0',
    'm_alt1Music1', 'm_alt1Music2', 'm_alt1Music3', 'm_alt1Music4',
)

_OFFS = {}

# exe listing literals: slot k stores at this + 0x5c + 4*k.
_EXE_OFFS = {f: 0x5C + 4 * k for k, f in enumerate(_SONG_FIELDS)}

# sets: slot (SHORT, sign-extended by the callee), song (BYTE cell; the
# exe reads the low byte and movsx'es it).
_SETS_BASE = {'song': 0x2A}

SETS = {
    # first arm, positive song
    'slot0': {**_SETS_BASE, 'slot': 0},
    # middle arm (m_battleLosingMusic, +0x70)
    'slot5': {**_SETS_BASE, 'slot': 5, 'song': 0x7F},
    # last arm (m_alt1Music4, +0x80) -- the topmost store
    'slot9': {**_SETS_BASE, 'slot': 9, 'song': 1},
    # slot 10: default -> FALSE, no stores
    'default': {**_SETS_BASE, 'slot': 10},
    # slot -1: movsx -> 0xFFFFFFFF, unsigned ja -> FALSE
    'neg-slot': {**_SETS_BASE, 'slot': -1},
    # slot 0x7FFF: movsx keeps it positive-but->9 -> FALSE
    'big-slot': {**_SETS_BASE, 'slot': 0x7FFF},
    # THE finding set: song 0x80 sign-extends (exe 0x476... movsx
    # 0x479cd5) to 0xFFFFFF80 on the stored dword; ours' BYTE param
    # zero-extends.
    'song-neg': {**_SETS_BASE, 'slot': 2, 'song': 0x80},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            f: layout.nested_offset(pdb, 'CGameArea',
                                    ('m_headerSound', f))
            for f in _SONG_FIELDS
        }
        # Live layout-parity pins: each music field must sit exactly
        # where the exe's switch table stores (0x5c + 4*k) or the
        # fixture plants/compares the wrong dwords.
        for k, f in enumerate(_SONG_FIELDS):
            assert off[f] == _EXE_OFFS[f], (f, hex(off[f]))
    else:
        off = dict(_EXE_OFFS)
    for k, f in enumerate(_SONG_FIELDS):
        assert off[f] + 4 <= CASE['this_size'], (f, hex(off[f]))
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    s_cell = blk_alloc(4)   # SHORT slot -- 'val' cell, low word read
    g_cell = blk_alloc(4)   # BYTE song -- 'val' cell, low byte read
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('slot', s_cell, 4, 'val'), ('song', g_cell, 4, 'val')])
    m.uc.mem_write(s_cell, pack('<i', inp['slot']))
    m.uc.mem_write(g_cell, pack('<B', inp['song'] & 0xff))
    return m
