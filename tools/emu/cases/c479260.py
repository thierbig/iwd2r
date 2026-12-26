"""0x479260 CGameArea::SetSoundEnvironment() -> void.

Reverb remap (exe listing 0x479260-0x479474): eax = [ecx+0xac]
m_headerSound.m_reverb; >0x19 -> plain ret 0x479474 (no call); else
jmp [eax*4+0x479478] over 26 arms, each arm mov reg,[0x8cf6dc];
push <preset>; lea ecx,[reg+0x4f0]; call CSoundProperties::
SetEnvironmentPreset 0x7c2310; ret.  ours (src/CGameArea.cpp:6494)
is the same switch with no default; its receiver computes as
&chitin->cSoundMixer (CChitin+0x3c8) . m_cSoundProperties
(CSoundMixer+0x128) = chitin+0x4f0 -- the exe folds both hops into
the lea, same address.  Both hops and m_reverb are ours-live via
layout, fold-asserted to the exe literals (all static_assert'ed in
src).  The preset argument rides the compared stub call stream, so
each set proves one remap entry; the out-of-range set proves the
no-call path.
"""

import struct
from pathlib import Path

EXE_BALDUR = 0x8CF6DC          # g_pBaldurChitin
EXE_SEP = 0x7C2310             # CSoundProperties::SetEnvironmentPreset
EXE_REV_OFF = 0xAC             # CGameArea m_headerSound.m_reverb

CASE = {
    'name': 'CGameArea::SetSoundEnvironment',
    'short': 'reverb 0..25 -> SetEnvironmentPreset remap, >25 no call',
    'exe': 0x479260,
    'ours': 'CGameArea::SetSoundEnvironment',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': (),
    'field_mapped': False,
    'extra': {
        'baldur_orig': EXE_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'sep_orig': EXE_SEP,
        'sep_ours': ('map', '?SetEnvironmentPreset@CSoundProperties@@QAEHH@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    rev_off = EXE_REV_OFF
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rev_off = (layout.our_offsets(pdb, 'CGameArea')['m_headerSound'][0]
                   + layout.nested_offset(pdb, 'CAreaSoundsAndMusic',
                                          ('m_reverb',)))
        assert rev_off == EXE_REV_OFF, hex(rev_off)

    # receiver chitin+0x4f0 both sides (exe folds cSoundMixer 0x3c8 +
    # m_cSoundProperties 0x128 into one lea; ours-live sum fold-asserted
    # at 0x4f0 in the probe above) -- full-width compared
    m.add_stub({'name': 'CSoundProperties::SetEnvironmentPreset',
                'kind': 'code', 'addr': addrs['sep_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': inp['sep_ret']}})

    baldur = blk_alloc(0x600)
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', baldur))
    m.set_this(rev_off, struct.pack('<I', inp['rev'] & 0xFFFFFFFF))
    return m


SETS = {
    'rev-0': dict(rev=0, sep_ret=1),
    'rev-1': dict(rev=1, sep_ret=1),
    'rev-12': dict(rev=12, sep_ret=1),
    'rev-25': dict(rev=25, sep_ret=1),
    'rev-26-oob': dict(rev=26, sep_ret=1),
    'rev-99-oob': dict(rev=99, sep_ret=1),
}
