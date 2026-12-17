"""0x536380 CProjectile84E9C0::AIUpdate -- minimal projectile tick.

Shape (clone of 0x5357b0's gate, minus the whole state machine -- this
subclass has no m_nState dispatch): reads g_pBaldurChitin -> m_pObjectGame,
returns early while a time stop is running and this projectile is not the
caster (m_id), then IsEndOfSequence on m_animation: nonzero -> OnArrival
virtual at this+0x70 and a bare return; zero -> CVidCell::FrameAdvance via
the cell's slot 0, then the CSound::SetCoordinates(m_pos.x, m_pos.y,
m_posZ) tail.  No CString/CResRef reload dance, no SequenceSet/FrameSet.

Stubs: CVidCell::IsEndOfSequence and CSound::SetCoordinates per side under
the same names; fake-vtable pockets for CVidCell::FrameAdvance (cell slot
0) and CProjectile::OnArrival (this slot 0x70 -- 84E9C0 does not override
it).  Ours' CBaldurChitin::GetObjectGame accessor is inline_ok (exe reads
the pointer directly), same as row 3 of this task.

Layout seam: field_mapped True -- write comparison normalized by
layout.field_map.  exe m_animation 0x192 / ours 0x1AC, m_sound 0xEE /
0x104 (the CSound +0x16 drift from the row-4 precedent); gate members
match (m_id 0x5C, m_pos 0x6, m_posZ 0xE), CBaldurChitin::m_pObjectGame
0x1C54 on both sides, CInfGame::m_nTimeStop 0x4B40 / 0x4B20.  CVidCell
sub-offsets 0xC4/0xC6 identical on both sides (PDB-probed) and nothing
native reads them here anyway (IsEndOfSequence is stubbed).

Sets drive: the OnArrival early return (empty but for the pocket call),
the FrameAdvance + SetCoordinates path, and both time-stop gate arms
(other caster -> bare epilogue with an empty call list, self caster ->
dispatch proceeds).
"""
import struct
from pathlib import Path


THIS_ALLOC = 0x400  # exe live end 0x346

# exe-side offsets; ours are read live from the build PDB in build().
EXE_OFF = {
    'm_id': 0x5C,          # CGameObject, same both sides
    'm_animation': 0x192,  # ours 0x1AC
    'm_sound': 0xEE,       # ours 0x104
}

CASE = {
    'name': 'CProjectile84E9C0::AIUpdate',
    'short': 'AIUpdate 0x536380',
    'exe': 0x536380,
    'ours': '?AIUpdate@CProjectile84E9C0@@UAEXXZ',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E9C0',
    'this_size': 0x346,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_sound', 'm_animation'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'eis_orig': 0x7AE010,
        'eis_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'sc_orig': 0x7AA5E0,
        'sc_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gpb_orig': 0x8CF6DC,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, STUB_PAGE, blk_alloc
    BLK_PTR[0] = BLK_LO
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')

    def moff(cls, name):
        oo = layout.our_offsets(pdb, cls)
        if name in oo:
            return oo[name][0]
        return layout.our_offsets(pdb, 'CProjectile')[name][0]

    off = {n: (EXE_OFF[n] if side == 'orig' else moff('CProjectile84E9C0', n))
           for n in EXE_OFF}
    off['m_pos'] = 0x6 if side == 'orig' else moff('CProjectile', 'm_pos')
    off['m_posZ'] = 0xE if side == 'orig' else moff('CProjectile', 'm_posZ')
    if side == 'orig':
        ts_off, tc_off = 0x4B40, 0x4B44  # CInfGame m_nTimeStop/Caster
        pgame_off = 0x1C54               # CBaldurChitin::m_pObjectGame
    else:
        ig = layout.our_offsets(pdb, 'CInfGame')
        ts_off = ig['m_nTimeStop'][0]
        tc_off = ig['m_nTimeStopCaster'][0]
        cg = layout.our_offsets(pdb, 'CBaldurChitin')
        pgame_off = cg['m_pObjectGame'][0]

    this = blk_alloc(THIS_ALLOC)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    cvt = blk_alloc(0x80)   # fake CVidCell vtable (slot 0 FrameAdvance)
    tvt = blk_alloc(0x80)   # fake this vtable (slot 0x70 OnArrival)

    fa = STUB_PAGE + 0x100
    oa = STUB_PAGE + 0x120

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_ALLOC, [])

    cell = this + off['m_animation']
    m.uc.mem_write(this, struct.pack('<I', tvt))
    m.uc.mem_write(cell, struct.pack('<I', cvt))
    m.uc.mem_write(cvt, struct.pack('<I', fa))
    m.uc.mem_write(tvt + 0x70, struct.pack('<I', oa))

    m.uc.mem_write(addrs['gpb_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + pgame_off, struct.pack('<I', game))
    m.uc.mem_write(game + ts_off, struct.pack('<i', inp.get('tstop', 0)))
    m.uc.mem_write(game + tc_off, struct.pack('<I', inp.get('caster', 0)))

    m.uc.mem_write(this + off['m_id'], struct.pack('<I', 0x777))
    m.uc.mem_write(this + off['m_pos'], struct.pack('<ii', 11, 22))
    m.uc.mem_write(this + off['m_posZ'], struct.pack('<i', 33))

    m.add_stub({'name': 'CVidCell::IsEndOfSequence(BYTE)',
            'kind': 'code', 'addr': addrs['eis_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
            'default': {'ret': inp.get('eis', 0)}})
    m.add_stub({'name': 'CSound::SetCoordinates(int,int,int)',
            'kind': 'code', 'addr': addrs['sc_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
            'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame()',
                'kind': 'code', 'addr': addrs['og_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': game}})
    m.add_stub({'name': 'CVidCell::FrameAdvance()',
            'kind': 'code', 'addr': fa, 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'arg_masks': [0],
            'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::OnArrival()',
            'kind': 'code', 'addr': oa, 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'arg_masks': [0],
            'default': {'ret': 0}})
    return m


SETS = {
    # sequence over -> OnArrival virtual, bare return (no SetCoordinates)
    'arrive': dict(eis=1),
    # mid-sequence -> FrameAdvance + SetCoordinates(m_pos, m_posZ)
    'advance': dict(eis=0),
    # time stop held by someone else -> bare epilogue, empty call list
    'timestop-other': dict(tstop=1, caster=0x999),
    # time stop held by this projectile (m_id 0x777) -> dispatch proceeds
    'timestop-self': dict(eis=0, tstop=1, caster=0x777),
}
