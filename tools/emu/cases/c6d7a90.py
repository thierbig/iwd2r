"""0x6D7A90 CGameAnimationTypeCharacterOld::EquipShield.

Fixture via tools/emu/equip_fixture.py (CharacterOld shift -4).  ClearColorEffects
0x25/0x24/0x20, m_shieldResRef assignment, empty-resRef cancel arm (five base
and five extend shield cells gated by MIRROR_BAM), or the equipped arm:
w2-vs-g1 shield family from m_currentVidCellBase, weaponCode bit/SA/SX/A1
arms on base+extend cells, palette SetRange 0..6, the MIRROR_BAM sequence
formulas (g1+seq==0 and w2 special case), SequenceSet/FrameSet, and the
colorRangeValues NULL assert.

WeaponCode has exactly FOUR arms in the exe: test 0x4 (0x6D7E94, a1
"A1"/"A1E"), test 0x8 (0x6D7FED, a2 "A3"/"A3E"), test 0x10 (0x6D8146,
a3 "A5"/"A5E"), cmp ==3 (0x6D8364, a1 "A1"/"A1E"); the ==3 arm's jne
0x6D863F is the palette loop, so NOTHING follows it.  wc 0x20/0x40/
0x80/1/2 arm NOTHING in the exe (suffix strings A2/A4/A6/SA/SX do not
exist in the .rdata pool); ours' pre-fix &0x20/&0x40/&0x80/==1/==2 arms
were extra invented code and got deleted.

bdouble_live sets make an invented arm visible to the state compare:
all SetResRef machinery is inline_ok stubs on both sides (exe '#cell'/
'#hdr' have no action; ours' 4-arg stub action _cv_setresref_ours still
writes), so an extra arm's CALL is absorbed -- only its WRITE can show.
Machine.this_init is captured at construction, BEFORE build()'s plants,
so a plain prestate plant is invisible to final_state (which replays
the write log onto this_init).  The bdouble sets therefore re-take
this_init after planting m_bDoubleSize = 0x33 on the six a1/a2/a3
tails.  m_bDoubleSize is at cell+0xD6 on BOTH sides (exe arm tail
0x6D7F20 mov [esi+0x1b7e],ebp = a1Base 0x1AA8+0xD6 -- NOT +0x32:
0x6D7C87's mov [esi+0x1816],ebp is g1Base 0x1740+0xD6, another cell).
run_case maps exe writes exe->ours via ctx['field_map'] and replays
them onto the RAW exe snapshot -- the compare lives in ours-offset
space -- so the exe snapshot carries the plant at fm(exe tail), the
ours snapshot at the raw ours tail; fm(7038)=7042 etc. make the two
coincide.  An arm firing zeroes the tail on one side only -> state
DIFF at the tail; no arm -> 0x33 survives both sides -> EQUAL.
'bdouble-probe' (wc=4, a real exe arm) is the alignment control: both
sides zero the a1 tails -> EQUAL proves the plant positions line up;
if it ever DIFFs the plants are misaligned and the five bdouble sets
are void.
"""

import struct
import equip_fixture as ef

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::EquipShield',
    'short': 'CharacterOld::EquipShield',
    'exe': 0x6D7A90,
    'size': 3312,
    'ours': ('map',
             '?EquipShield@CGameAnimationTypeCharacterOld@@UAEXABVCString@@PAE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34B6,
    'members': (
        'm_resRef', 'm_shadowResRef', 'm_heightCode', 'm_shieldResRef',
        'm_weaponCode', 'm_currentVidCell', 'm_currentVidCellBase',
        'm_currentVidCellShield', 'm_currentVidCellShieldBase',
        'm_currentVidCellShieldExtend',
        'm_g1VidCellBase', 'm_w2VidCellBase',
        'm_g1VidCellShieldBase', 'm_g1VidCellShieldExtend',
        'm_w2VidCellShieldBase', 'm_w2VidCellShieldExtend',
        'm_a1VidCellShieldBase', 'm_a1VidCellShieldExtend',
        'm_a2VidCellShieldBase', 'm_a2VidCellShieldExtend',
        'm_a3VidCellShieldBase', 'm_a3VidCellShieldExtend',
        'm_shieldPalette', 'm_currentBamSequence', 'm_currentBamDirection',
        'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': ef.common_extra(),
    'returns': 'void',
}

_NAMES = ('g1', 'w2', 'a1', 'a2', 'a3')
_CELLS = tuple('m_%sVidCellShield%s' % (n, sfx) for n in _NAMES
               for sfx in ('Base', 'Extend'))
# only the a1/a2/a3 tails get the 0x33 m_bDoubleSize plant (g1/w2 stay
# untouched so non-bdouble sets behave byte-identical to the committed run)
_BD_CELLS = tuple('m_%sVidCellShield%s' % (n, sfx) for n in ('a1', 'a2', 'a3')
                  for sfx in ('Base', 'Extend'))
_SHIFT_MEMBERS = (
    'm_weaponCode', 'm_currentVidCell', 'm_currentVidCellBase',
    'm_currentVidCellShield', 'm_currentVidCellShieldBase',
    'm_currentVidCellShieldExtend', 'm_g1VidCellBase', 'm_w2VidCellBase',
    'm_shieldPalette', 'm_currentBamSequence', 'm_currentBamDirection',
    'm_extendDirectionTest') + _CELLS


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine
    BLK_PTR[0] = BLK_LO
    this, a, shift, span = ef.new_this(
        side, ctx, 'm_currentVidCell', CASE['this_size'])
    ef.check_shift(ctx, shift, _SHIFT_MEMBERS)
    args = ef.make_args_blocks([('resRef', 4, 'val'),
                                ('colorRangeValues', 4, 'val')])
    m = Machine(side, pe, addrs[side], 'thiscall', this, span, args)
    ef.plant_env(m, side, addrs, ctx, inp)
    off = ctx['off'][side]
    fake_cell = ef.aux(m, 0x100)
    cancel_obj = ef.aux(m, 0x100)
    crbuf = ef.aux(m, 0x10)
    ef.set_member_cstr(m, off['m_resRef'], ef.cstr_data(m, b"CA01"))
    ef.set_member_cstr(m, off['m_shadowResRef'],
                       ef.cstr_data(m, b"SHAD"))
    ef.set_member_cstr(m, off['m_heightCode'], ef.cstr_data(m, b"WQL"))
    ef.set_member_cstr(m, off['m_shieldResRef'], ef.cstr_data(m, b"OLD"))
    robj, _ = ef.cstr_obj(m, inp['resref'])
    cr = 0 if inp.get('cr_null') else crbuf
    if cr:
        m.uc.mem_write(cr, bytes([(0x70 + i * 4) & 0xFF for i in range(8)]))
    m.set_arg('resRef', 0, struct.pack('<I', robj))
    m.set_arg('colorRangeValues', 0, struct.pack('<I', cr))
    ptrs = {}
    base = inp.get('base', 'g1')
    if base in ('g1', 'w2'):
        ptrs['m_currentVidCellBase'] = 'm_%sVidCellBase' % base
    else:
        ptrs['m_currentVidCellBase'] = 0
    pin = dict(inp)
    pin['ptrs'] = ptrs
    pin['u16s'] = {'m_currentBamSequence': inp.get('seq', 0),
                   'm_currentBamDirection': inp.get('dir', 0)}
    pin['u8s'] = {'m_extendDirectionTest': inp.get('ext', 0),
                  'm_weaponCode': inp.get('wc', 0)}
    ef.plant_cells(m, side, ctx, pin, a, fake_cell, _CELLS, cancel_obj)
    if inp.get('bdouble_live'):
        # live-memory plant (set_this does not record a write, so this is
        # prestate only -- keeps the run-time cells consistent)
        for name in _BD_CELLS:
            m.set_this(off[name] + 0xD6, struct.pack('<I', 0x33))
        # Machine.this_init is captured in Machine.__init__, BEFORE build()'s
        # plants, and final_state replays the (filtered) write log onto that
        # snapshot -- a plain plant is invisible to the state compare.
        # Re-take this_init with 0x33 baked into the six a1/a2/a3 tails.
        # m_bDoubleSize sits at cell+0xD6 on BOTH sides (exe arm tail
        # 0x6D7F20 mov [esi+0x1b7e],ebp = a1Base 0x1AA8+0xD6, and 0x6D7FCC
        # mov [esi+0x1c58],ebp = a1Extend 0x1B82+0xD6; ours 6828+0xD6 /
        # 7046+0xD6 -- NOT +0x32: 0x6D7C87's mov [esi+0x1816],ebp is
        # g1Base 0x1740+0xD6, a different cell).  run_case maps exe writes
        # exe->ours via field_map and replays them onto the RAW exe
        # snapshot, i.e. the whole compare lives in ours-offset space: the
        # exe snapshot must carry the plant at fm(exe tail); the ours
        # snapshot at the raw ours tail (fm maps exe 7038->7042, 7256->7260
        # etc., so the two positions coincide).
        fm = ctx['field_map'] or {}
        off_o = ctx['off']['orig']
        off_u = ctx['off']['ours']
        buf = bytearray(m.this_init)
        for name in _BD_CELLS:
            p = (fm.get(off_o[name] + 0xD6, off_o[name] + 0xD6)
                 if side == 'orig' else off_u[name] + 0xD6)
            buf[p:p + 4] = struct.pack('<I', 0x33)
        m.this_init = bytes(buf)
    ef.add_common_stubs(m, side, addrs, inp)
    return m


_W = dict(resref=b'SH01', wc=0, base='g1', seq=3, dir=2, ext=15, frame=7,
          mirror=0)
SETS = {
    'basic': dict(_W),
    'base-w2': dict(_W, base='w2'),
    'base-other': dict(_W, base='other'),
    'extend-nomirror': dict(_W, dir=16, ext=15, seq=5, frame=9),
    'dir-eq': dict(_W, dir=15, ext=15, seq=2, frame=0),
    'mirror-extend-fake': dict(_W, mirror=1, dir=16, ext=15, seq=3,
                               frame=11),
    'mirror-extend-g1-seq0': dict(_W, mirror=1, dir=16, ext=15, seq=0,
                                  base='g1', frame=11),
    'mirror-extend-g1-seq2': dict(_W, mirror=1, dir=16, ext=15, seq=2,
                                  base='g1'),
    'mirror-extend-w2': dict(_W, mirror=1, dir=16, ext=15, seq=4,
                             base='w2'),
    'mirror-noextend': dict(_W, mirror=1, dir=2, ext=15, seq=1, base='g1'),
    'wc-bit4': dict(_W, wc=0x4),
    'wc-bit8': dict(_W, wc=0x8),
    'wc-bit10': dict(_W, wc=0x10),
    # alignment control: wc=4 is a REAL exe arm (both sides zero the a1
    # tails) -> EQUAL proves the field_map translation lines the plants up;
    # if this ever DIFFs the plant positions misalign and the five bdouble
    # sets are void
    'bdouble-probe': dict(_W, wc=4, bdouble_live=1),
    'wc-bit20': dict(_W, wc=0x20, bdouble_live=1),
    'wc-bit40': dict(_W, wc=0x40, bdouble_live=1),
    'wc-bit80': dict(_W, wc=0x80, bdouble_live=1),
    'wc-all-bits': dict(_W, wc=0xFC),
    'wc-all-bits-mirror': dict(_W, wc=0x42, mirror=1),
    'wc-1': dict(_W, wc=1, bdouble_live=1),
    'wc-2': dict(_W, wc=2, bdouble_live=1),
    'wc-3': dict(_W, wc=3),
    'empty-cancel': dict(_W, resref=b'', cancel_live=1),
    'empty-cancel-mirror': dict(_W, resref=b'', cancel_live=1, mirror=1),
    'empty-idle': dict(_W, resref=b''),
    'assert-null-colors': dict(_W, cr_null=1),
}
