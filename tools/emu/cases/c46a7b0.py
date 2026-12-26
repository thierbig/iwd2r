"""Emulation case for exe CGameArea::ApplyWindToAmbients 0x46A7B0.

Scales the two ambient sound volumes by the wind percent.  Listing
(tmp/t122/46A7B0.txt):

- `mov eax,[esp+4]` 0x46a7b0 reads the volume argument; the low byte is
  stored to this+0x984 `mov byte [esi+0x984],al` 0x46a7c0 and kept as
  wind via `and eax,0xff` 0x46a7c6 (the upper 24 bits of the arg never
  matter).
- Day: `mov cx,word [esi+0x986]` 0x46a7b9 (count zero-extended),
  `imul ecx,eax` 0x46a7cb, signed /100 magic (imul 0x51eb851f
  0x46a7ce/0x46a7d3, `sar edx,5` 0x46a7d5, sign fixup
  `shr eax,0x1f; add edx,eax` 0x46a7da-0x46a7df), `push edx`
  0x46a7df, receiver `lea ecx,[esi+0x8bc]` 0x46a7e0, call
  CSound::SetVolume 0x7AA730 at 0x46a7e6.
- Night: wind reloaded from the stored byte 0x46a7ed, count
  `mov cx,word [esi+0x988]` 0x46a7f5, same /100 0x46a801-0x46a810,
  `push edx` 0x46a810, receiver `lea ecx,[esi+0x920]` 0x46a811, call
  0x7AA730 at 0x46a817; `pop esi; ret 4` 0x46a81c/0x46a81d.

Conventions:
1.  Fields: exe literals wind 0x984 / day count 0x986 / night count
    0x988; ours' live PDB offsets asserted equal to them
    (CGameArea m_sndAmbientVolume, m_sndAmbientDayVolume,
    m_sndAmbientNightVolume -- src/CGameArea.h 0984/0986/0988).
2.  SetVolume seam: stubbed code-patched at each side's own address
    (exe 0x7AA730, ours' map ?SetVolume@CSound@@QAEHH@Z) with this and
    the volume arg compared unmasked -- the pushed product pins
    count * wind / 100 per side, and the day-then-night call order plus
    the this+0x8BC / this+0x920 receivers are pinned by the compared
    this.  The exe's early-out on its sound-engine global ([0x9060ec]
    deref at 0x7aa730) never runs under the stub; ours' SetVolume body
    is likewise not exercised.
3.  The /100 is the signed magic division; products here are always
    non-negative (WORD count x BYTE wind fits 24 bits), so truncation
    is what the compared args observe (166 vs 166.5 in wind50-mixed).
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (tmp/t122/46A7B0.txt)
EXE_WIND = 0x984   # m_sndAmbientVolume (BYTE)
EXE_DAYV = 0x986   # m_sndAmbientDayVolume (WORD)
EXE_NGT = 0x988    # m_sndAmbientNightVolume (WORD)

CASE = {
    'name': 'CGameArea::ApplyWindToAmbients',
    'short': 'ApplyWindToAmbients scales ambient volumes by wind percent',
    'exe': 0x46A7B0,
    'ours': 'CGameArea::ApplyWindToAmbients',
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'sv_orig': 0x7AA730,
        'sv_ours': ('map', '?SetVolume@CSound@@QAEHH@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    b1 = blk_alloc(4)           # nPercentVolume (val)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('vol', b1, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameArea')
        wind_rel = oo['m_sndAmbientVolume'][0]
        day_rel = oo['m_sndAmbientDayVolume'][0]
        ngt_rel = oo['m_sndAmbientNightVolume'][0]
        assert (wind_rel, day_rel, ngt_rel) == (EXE_WIND, EXE_DAYV, EXE_NGT), \
            (wind_rel, day_rel, ngt_rel)
    else:
        wind_rel, day_rel, ngt_rel = EXE_WIND, EXE_DAYV, EXE_NGT

    m.uc.mem_write(this + wind_rel, pack('<B', inp['wind0']))
    m.uc.mem_write(this + day_rel, pack('<H', inp['day']))
    m.uc.mem_write(this + ngt_rel, pack('<H', inp['night']))
    m.uc.mem_write(b1, pack('<I', inp['arg'] & 0xFFFFFFFF))

    m.add_stub({'name': 'CSound::SetVolume', 'kind': 'code',
                'addr': addrs['sv_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


W = dict(wind0=0, day=0, night=0, arg=0)

SETS = {
    # everything zero: both SetVolume(0), day receiver first
    'all-zero': dict(W),
    # plain full volume: day 300 -> 300, night 177 -> 177
    'wind100': dict(W, arg=100, day=300, night=177),
    # truncation toward zero: 333*50/100=166 (166.5), 41*50/100=20 (20.5)
    'wind50-mixed': dict(W, arg=50, day=333, night=41),
    # arg low byte only: 0x7F5 -> stored/used wind 245; day 65535 -> 160560
    'byte-trunc': dict(W, arg=0x7F5, day=0xFFFF, night=1234),
    # WORD zero-extension: both counts 0xFFFF at wind 255 -> 167042
    'max-count': dict(W, arg=255, day=0xFFFF, night=0xFFFF),
    # small-div truncation: day 99 -> 0, night 199 -> 1
    'wind1-odd': dict(W, arg=1, day=99, night=199),
}
