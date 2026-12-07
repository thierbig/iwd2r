"""0x5306F0 CProjectile84DFA4::AIUpdate (SPBOOM: plays once, removes itself).

Shape (exe 0x5306F0-0x53078B frameless, /tmp/task97-nsb10c; Ghidra
docs/evidence/5306F0.md; ours 0x6d33c0, objdump):

    timestop gate: [chitin 0x8CF6DC]+0x1C54 game; [game+0x4B40] != 0 AND
        [game+0x4B44] != this->m_id (exe +0x5C) => exit (0x53078A pop
        esi/ret) with NOTHING recorded.  g2.plant_g2 dual-plants BOTH
        timestop dwords per side (exe +0x4B40/+0x4B44, ours
        game_pad+{ts,tsc} = +0x4B00/+0x4B04) -- the CInfGame drift is
        the g2 seam's job, not a waiver.
    m_animation->FrameAdvance()  -- VIRTUAL slot 0 of the animation's
        vtable (exe 0x53070f `call [edx]`, ours 0x6d33f2).  exe anchors
        slot 0 at its real CVidCell::FrameAdvance 0x7ADFE0 (found via
        docs/evidence/576BA0.md:93 -- CVidCell::FrameAdvance @ 0x7ADFE0,
        virtual slot 0 through m_animation +0x192); ours its real
        ?FrameAdvance@CVidCell@@UAEHXZ (0x820e00).  Receiver = the
        animation blob, same address both sides.  No stack args.
    rc = m_animation->IsEndOfSequence(FALSE) 0x7AE010 -- DIRECT call
        BOTH sides (exe 0x53071b `call 0x7AE010`; ours ILT 0x407eaa ->
        ?IsEndOfSequence@CVidCell@@QAEHE@Z 0x821900): receiver = anim
        blob, one BYTE arg pushed as 0 -- clean both sides.  Scripted
        ret drives the branch.
    rc == 0 (not ended, 0x530723 je 0x530773): m_sound.SetCoordinates(
        x, y, z) 0x7AA5E0 -- receiver &this->m_sound (exe +0xEE / ours
        +0x10C, the CProjectile drift family), args x/y/z read from
        m_pos (exe +6/+0xA / ours +8/+0xC) and m_posZ (exe +0xE / ours
        +0x10).  Receiver DRIFT is masked (raw index 0); args clean
        (same planted values).  Documented, NOT waived -- field_map
        only bridges 'this'-region STORES, and this is a stub ARG.
    rc != 0 (sequence ended): this->RemoveFromArea() through this's
        fake vtable slot +0x48 (exe 0x530729 `call [eax+0x48]`; ours
        identical shape) -- exe anchors its real CGameObject::
        RemoveFromArea 0x4C7F60, ours ?RemoveFromArea@CGameObject@
        @UAEXXZ (0x599810).
        rc2 = game_array->Delete(m_id, THREAD_ASYNCH, NULL, INFINITE)
        0x59A530 via chitin->game->+0x372C array (outlined trivial
        accessors 0x40CA18/0x409336 on ours run REAL unstubbed).  Args
        (id, flags, ppObject, INFINITE): exe xor-clears the flags edx
        (0x530743); ours (0x6d3417) loads the THREAD_ASYNCH static
        [0xC5683F] into cl of ECX still holding the array pointer ->
        compare BYTE width 0xFF (c574aa0 dirty-flags rule).  ppObject
        NULL and INFINITE -1 are clean immediates both sides.
        rc2 != SUCCESS (cmp al,[0x85186C] / [0xC56838], byte-equal
        statics 00): falls to SetCoordinates like a frame in flight --
        the sound moves even though the projectile is still shared.
        rc2 == SUCCESS: this->~CProjectile84DFA4(1) through vtable
        slot 0 (exe 0x53077f `call [edx]`, push 1 delete flag; ours
        same).  The exe guards the dtor with `test esi,esi / je`
        (0x530779) -- DEAD (esi = this was dereferenced all along);
        ours has no guard, same calls either way (c529950 precedent).
    ret -- exe `pop esi; ret`, ours `pop edi; pop esi; ret`.  'void'.

LAYOUT DRIFT (real findings, reconciled by field_map + per-side
plants -- NOT waived): m_id 0x5C -> 0x64, m_pos 6 -> 8, m_posZ 0xE ->
0x10 (CGameObject base family), m_animation 0x192 -> 0x1B4 and
m_sound 0xEE -> 0x10C (CProjectile family, c5749a0/c574aa0).  m_id is
bridged by field_map; m_pos/m_posZ/m_animation are READ-ONLY here, so
they are planted per side (pre-run plants never compare), and the
m_sound receiver mask is documented above.

Seams: g2.plant_g2 (chitin -> game -> array + per-side timestop); fake
vtable on this (slots 0 dtor + 0x48 RemoveFromArea, rest 0xDEADBEEF)
and on the animation blob (slot 0 FrameAdvance); ours' anchors are its
real mapped callees, so ours' plant equals its true vtable content.
Returns 'void'.

SETS cover:
  basic       not in timestop, sequence NOT ended: FrameAdvance +
              IsEndOfSequence(0) + SetCoordinates only.
  eos         ended + Delete SUCCESS(0): + RemoveFromArea + Delete +
              dtor(1), NO SetCoordinates.
  del-fail    ended + Delete DELETED(2): through Delete, then
              SetCoordinates, NO dtor.
  tstop       another caster's time stop (tcast != m_id): NOTHING
              recorded -- not even FrameAdvance.
  tstop-self  timestop held by this projectile's own id (tcast ==
              m_id): proceeds like basic (the gate is `== own id`).
  edges       extreme m_pos/m_posZ/id, Delete ret 0x100: pins the BYTE
              compare -- al==0 == SUCCESS even though the dword ret
              is nonzero, so the dtor runs (a dword compare anywhere
              would flip this set to the SetCoordinates arm and DIFF).
"""

import struct
from pathlib import Path

THIS_SIZE = 0x1C0             # reads through ours m_animation +0x1B4
ANIM_SIZE = 0x40              # animation blob + its fake vtable

CASE = {
    'name': 'CProjectile84DFA4::AIUpdate',
    'short': '84DFA4::AIUpdate',
    'exe': 0x5306F0,
    'ours': 'CProjectile84DFA4::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectile84DFA4',
    'this_size': THIS_SIZE,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_animation'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (timestop + Delete)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'iseos_orig': 0x7AE010,
        'iseos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'rfa_orig': 0x4C7F60,
        'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'del_orig': 0x59A530,
        'del_ours': ('map',
                     '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'setcoords_orig': 0x7AA5E0,
        'setcoords_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        # vtable slot 0: the per-class scalar deleting dtor, flag 1.
        'dtor_orig': 0x5303D0,
        'dtor_ours': ('map', '??_ECProjectile84DFA4@@UAEPAXI@Z'),
    },
    'returns': 'void',
}

W = dict(id=0x1234, tstop=0, tcast=0, eos=0, delret=0,
         px=100, py=200, pz=30)

SETS = {
    # not timestopped, sequence not ended: FA + ISeos + SetCoordinates
    'basic': dict(W),
    # ended + Delete SUCCESS: + RFA + Delete + dtor(1), NO SetCoordinates
    'eos': dict(W, eos=1, delret=0),
    # ended + Delete DELETED(2): SetCoordinates instead of the dtor
    'del-fail': dict(W, eos=1, delret=2),
    # another caster's timestop: exit before any call
    'tstop': dict(W, tstop=1, tcast=0x9999),
    # own timestop: the gate passes (caster == m_id)
    'tstop-self': dict(W, tstop=1, tcast=0x1234),
    # extremes + Delete ret 0x100: BYTE cmp al == SUCCESS -> dtor runs
    'edges': dict(W, id=0x7FFFFFFF, tcast=0x7FFFFFFF, eos=1, delret=0x100,
                  px=0x7FFFFFFF, py=0x80000000, pz=0xFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        g2offs = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    vtbl = blk_alloc(0x100)                # this: slot 0 dtor, +0x48 rfa
    anim = blk_alloc(ANIM_SIZE)            # m_animation + fake vtable
    avtbl = blk_alloc(0x100)               # anim: slot 0 FrameAdvance

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen exe offsets (disasm 0x53070b/12/19/2a and CGameObject)
        assert off['m_id'] == 0x5C
        assert off['m_pos'] == 0x6
        assert off['m_posZ'] == 0xE
        assert off['m_animation'] == 0x192
    else:
        # live pdb offsets; field_map bridges m_id (real drift), the
        # read-only trio is planted per side below
        assert off['m_id'] == 0x64
        assert off['m_pos'] == 0x8
        assert off['m_posZ'] == 0x10
        assert off['m_animation'] == 0x1B4

    # chitin -> CInfGame -> array + per-side timestop dwords
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # fake vtable on this: slot 0 deleting dtor, slot +0x48
    # RemoveFromArea, rest a loud sentinel
    slots = {0: addrs['dtor_' + side], 0x48: addrs['rfa_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.set_this(0, struct.pack('<I', vtbl))
    m.uc.mem_write(this, struct.pack('<I', vtbl))

    # fields: m_id (compared + Delete arg), m_pos x/y and m_posZ
    # (SetCoordinates args), m_animation pointer (receiver of FA/ISeos)
    m.set_this(off['m_id'], struct.pack('<I', inp['id']))
    m.set_this(off['m_pos'], struct.pack('<II', inp['px'], inp['py']))
    m.set_this(off['m_posZ'], struct.pack('<I', inp['pz']))
    m.set_this(off['m_animation'], struct.pack('<I', anim))

    # animation blob: fake vtable slot 0 FrameAdvance, rest sentinel
    for s in range(0, 0x100, 4):
        m.uc.mem_write(avtbl + s,
                       struct.pack('<I', addrs['fa_' + side]
                                   if s == 0 else 0xDEADBEEF))
    m.uc.mem_write(anim, struct.pack('<I', avtbl))

    # FrameAdvance(): receiver = animation blob, no stack args
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # IsEndOfSequence(BYTE): direct-called, receiver = anim, arg 0 clean
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': addrs['iseos_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['eos']}})
    # RemoveFromArea(): receiver = this, no stack args
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # Delete(id, flags, ppObject, INFINITE): flags BYTE width (ours
    # pushes cl of ECX holding the array pointer, exe xor-clears); the
    # rest clean (id field-mapped, ppObject NULL, INFINITE -1)
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None, None]})
    # SetCoordinates(x, y, z): receiver &m_sound drifted (exe +0xEE /
    # ours +0x10C) -> mask; x/y/z clean (same planted values)
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['setcoords_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [0, None, None, None]})
    # scalar deleting dtor(delete flag 1): receiver = this
    m.add_stub({'name': '~CProjectile84DFA4', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
