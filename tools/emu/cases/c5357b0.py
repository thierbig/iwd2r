"""0x5357b0 CProjectile84E940::AIUpdate -- animated-door projectile tick.

Shape: reads g_pBaldurChitin -> m_pObjectGame, returns early while a time
stop is running and this projectile is not the caster (m_id), then
dispatches on m_nState (0..5, jump table): state 0 reloads "<m_sAnimation>1"
and parks at frame 0 when the sequence is over, states 1-3 FrameSet(0) and
advance, state 4 reloads "<m_sAnimation>2" and parks on
GetSequenceLength(current)-1, state 5 walks the frame counter backwards and
calls the OnArrival virtual at frame 0 (early return -- no tail).  Every
non-early path ends in m_sound.SetCoordinates(m_pos.x, m_pos.y, m_posZ).

Stubs: every callee is stubbed per side under the same name so the call
lists compare by name -- CVidCell::IsEndOfSequence/SequenceSet/FrameSet/
GetSequenceLength, CSound::SetCoordinates, the CString op+ /
CResRef(const CString&)/~CString temp dance, the SetResRef pair (exe calls
the two inline CResHelper COMDATs 0x4428A0/0x442990 where ours calls
CVidCell::SetResRef once -- all inline_ok, like row 2 of this task), ours'
CBaldurChitin::GetObjectGame accessor (exe reads the pointer directly --
inline_ok), plus fake-vtable pockets for CVidCell::FrameAdvance (cell
slot 0) and CProjectile::OnArrival (this slot 0x70).  Because op+ and the
CResRef ctor are stubbed, no VC6 allocator/IAT support is needed -- nothing
native dereferences the temp CString, so its blob is planted once and never
executed against.

Layout seam: field_mapped True — write comparison normalized by layout.field_map;
exe-side offsets for PLANTING come from the headers (EXE_OFF),
ours offsets read live from the build PDB via moff().  Known drift planted
per side: m_animation 0x192 vs 0x1AC, m_sound 0xEE vs 0x104, m_sAnimation
0x32C vs 0x348, m_nState 0x330 vs 0x34C, CInfGame::m_nTimeStop 0x4B40 vs
0x4B20; the gate members match (m_id 0x5C, m_pos 0x6, m_posZ 0xE) and
CBaldurChitin::m_pObjectGame is 0x1C54 on both sides.  CVidCell sub-offsets
inside the embedded cell are identical on both sides (PDB-probed 0xA8/0xC4/
0xC6/0xD6); field_map normalizes the whole m_animation range, so writes to
m_nCurrentFrame/m_bDoubleSize compare correctly.

Sets drive: both state-0 arms (reload / FrameAdvance), the shared 1-2-3 arm
both ways, state 4 reload with the GetSequenceLength park, state 5 both arms
(decrement / OnArrival early return with no SetCoordinates tail), both
time-stop gate arms (other caster -> bare epilogue with an empty call list,
self caster -> dispatch proceeds), and the switch default (m_nState 6 ->
SetCoordinates tail only).

The reload's inlined SetResRef tail (pRes->m_bCacheHeader = m_header.GetResRef() == "", exe 0x53586F-0x535892 / 0x535951-0x535974; ours runs its out-of-line CVidCell::SetResRef body over the two stubbed COMDATs) is driven by the *-c1 / *-c0 sets: a planted CRes at cell+0xA8 and CResRef::operator==(const char*) scripted (0 / 1). The two CResHelper::SetResRef calls (exe COMDATs 0x4428A0 / 0x442990) are inline_ok and inlined by ours -- not compared; the CResRef they receive is a stub-built temp (op+ and the CResRef(CString) ctor are stubbed, the ctor record inline_ok), so the text "<m_sAnimation>1" / "2" is compared only by the literal pushed to op+ (masked) -- read, not measured.
FrameSet takes a SHORT: its argument is masked at 16 bits because the exe parks with the full dword -1 on the stack (0x5359AB dec eax) where ours pushes the zero-extended word; the callee reads the word (state4-park-neg / state4-park-256).
IsEndOfSequence's native internals are stubbed away, so nothing else reads
the cell's CRes.
"""
import struct
from pathlib import Path


THIS_ALLOC = 0x380  # ours' live end is 0x350 (m_nState 0x34C+1)

# exe-side offsets; ours are read live from the build PDB in build().
EXE_OFF = {
    'm_id': 0x5C,          # CGameObject, same both sides
    'm_animation': 0x192,  # ours 0x1AC
    'm_sound': 0xEE,       # ours 0x104
    'm_sAnimation': 0x32C, # ours 0x348
    'm_nState': 0x330,     # ours 0x34C
}

CASE = {
    'name': 'CProjectile84E940::AIUpdate',
    'short': 'AIUpdate 0x5357b0',
    'exe': 0x5357b0,
    'ours': 'CProjectile84E940::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E940',
    'this_size': 0x334,
    'members': ('m_id', 'm_pos', 'm_posZ', 'm_sound', 'm_animation',
                'm_sAnimation', 'm_nState'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'eis_orig': 0x7AE010,
        'eis_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'seqs_orig': 0x7AE290,
        'seqs_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frms_orig': 0x7ADFF0,
        'frms_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'gsl_orig': 0x7ADAE0,
        'gsl_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'sc_orig': 0x7AA5E0,
        'sc_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'cat_orig': 0x7FCE63,
        'cat_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'crctor_orig': 0x78A970,
        'crctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'cset1_orig': 0x4428A0,   # CResHelper<CResCell>::SetResRef (cell)
        'cset2_orig': 0x442990,   # CResHelper<CResCellHeader>::SetResRef
        'cset1_ours': ('map', '?SetResRef@?$CResHelper@VCResCell@@$0DOI@@@QAEXABVCResRef@@HH@Z'),
        'cset2_ours': ('map', '?SetResRef@?$CResHelper@VCResCellHeader@@$0EEM@@@QAEXABVCResRef@@HH@Z'),
        'eqc_orig': 0x78ABB0,
        'eqc_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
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

    def moff(name):
        oo = layout.our_offsets(pdb, 'CProjectile84E940')
        if name in oo:
            return oo[name][0]
        return layout.our_offsets(pdb, 'CProjectile')[name][0]

    off = {n: (EXE_OFF[n] if side == 'orig' else moff(n)) for n in EXE_OFF}
    off['m_pos'] = 0x6 if side == 'orig' else moff('m_pos')
    off['m_posZ'] = 0xE if side == 'orig' else moff('m_posZ')
    if side == 'orig':
        voff = {'m_nCurrentFrame': 0xC4, 'm_nCurrentSequence': 0xC6,
                'm_bDoubleSize': 0xD6}
        ts_off, tc_off = 0x4B40, 0x4B44  # CInfGame m_nTimeStop/Caster
        pgame_off = 0x1C54               # CBaldurChitin::m_pObjectGame
    else:
        v = layout.our_offsets(pdb, 'CVidCell')
        voff = {k: v[k][0] for k in ('m_nCurrentFrame', 'm_nCurrentSequence',
                                     'm_bDoubleSize')}
        ig = layout.our_offsets(pdb, 'CInfGame')
        ts_off = ig['m_nTimeStop'][0]
        tc_off = ig['m_nTimeStopCaster'][0]
        cg = layout.our_offsets(pdb, 'CBaldurChitin')
        pgame_off = cg['m_pObjectGame'][0]

    this = blk_alloc(THIS_ALLOC)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    blob = blk_alloc(0x40)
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
    if 'pres' in inp:
        # the cell's CRes: the inlined SetResRef stores m_bCacheHeader at +0x7E
        # (exe 0x53588F / 0x535971; ours CResCell.h static_assert)
        if side != 'orig':
            assert layout.our_offsets(pdb, 'CResCell')['m_bCacheHeader'][0] == 0x7E
            assert layout.our_offsets(pdb, 'CVidCell')['pRes'][0] == 0xA8
        rescell = blk_alloc(0x100)
        m.uc.mem_write(rescell + 0x70, b'\x5a' * 0x20)
        m.uc.mem_write(cell + 0xA8, struct.pack('<I', rescell))

    fa = STUB_PAGE + 0x100

    m.uc.mem_write(addrs['gpb_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + pgame_off, struct.pack('<I', game))
    m.uc.mem_write(game + ts_off, struct.pack('<i', inp.get('tstop', 0)))
    m.uc.mem_write(game + tc_off, struct.pack('<I', inp.get('caster', 0)))

    m.uc.mem_write(this + off['m_id'], struct.pack('<I', 0x777))
    m.uc.mem_write(this + off['m_pos'], struct.pack('<ii', 11, 22))
    m.uc.mem_write(this + off['m_posZ'], struct.pack('<i', 33))
    m.uc.mem_write(this + off['m_nState'], struct.pack('<B', inp['state']))
    # m_sAnimation as a real refcount-1 VC6 CString; nothing native reads it
    # (op+ is stubbed), it only keeps the pointer lane honest.
    text = b'DOOR01'
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(text), 0x40) + text + b'\0')
    m.uc.mem_write(this + off['m_sAnimation'], struct.pack('<I', blob + 12))
    m.uc.mem_write(cell + voff['m_nCurrentSequence'], struct.pack('<H', 1))
    m.uc.mem_write(cell + voff['m_nCurrentFrame'],
                   struct.pack('<H', inp.get('frame', 3)))

    m.add_stub({'name': 'CVidCell::IsEndOfSequence(BYTE)',
            'kind': 'code', 'addr': addrs['eis_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
            'default': {'ret': inp.get('eis', 0)}})
    m.add_stub({'name': 'CVidCell::SequenceSet(SHORT)',
            'kind': 'code', 'addr': addrs['seqs_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
            'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet(SHORT)',
            'kind': 'code', 'addr': addrs['frms_' + side], 'conv': 'thiscall',
            # SHORT parameter: the exe parks with the full dword -1 on the
            # stack (0x5359AB dec eax), ours with the zero-extended word
            'nargs': 1, 'pop': 4, 'arg_masks': [0, 0xFFFF],
            'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetSequenceLength(BYTE,BOOL)',
            'kind': 'code', 'addr': addrs['gsl_' + side], 'conv': 'thiscall',
            'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
            'default': {'ret': inp.get('gsl', 0)}})
    m.add_stub({'name': 'CSound::SetCoordinates(int,int,int)',
            'kind': 'code', 'addr': addrs['sc_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
            'default': {'ret': 0}})
    m.add_stub({'name': "CString::operator+(CString const&,char const*)",
            'kind': 'code', 'addr': addrs['cat_' + side], 'conv': 'cdecl',
            'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, 0],
            'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef(CString const&)',
            'kind': 'code', 'addr': addrs['crctor_' + side],
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'arg_masks': [0, 0],
            # hands back the receiver (ours reads eax: the CResRef temp)
            'action': lambda mm, raw: (raw[0], None)})
    m.add_stub({'name': 'CString::~CString()',
            'kind': 'code', 'addr': addrs['cdtor_' + side],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'arg_masks': [0], 'default': {'ret': 0}})
    # the two CResHelper::SetResRef COMDATs: out-of-line in both builds, so
    # ours' CVidCell::SetResRef runs its real body (the exe inlines it)
    # ours inlines both COMDAT bodies (each a no-op here: the helper's res
    # ref and the stub-built temp are both empty), so the records are inline_ok
    for nm, key, io in (('SetResRef cell [inline]', 'cset1_', True),
                        ('SetResRef header [inline]', 'cset2_', True)):
        m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, 0, 0], 'inline_ok': io,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::operator==(char const*)',
            'kind': 'code', 'addr': addrs['eqc_' + side], 'conv': 'thiscall',
            'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
            'default': {'ret': inp.get('eqc', 1)}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame()',
                'kind': 'code', 'addr': addrs['og_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': game}})
    m.add_stub({'name': 'CVidCell::FrameAdvance()',
            'kind': 'code', 'addr': fa, 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'arg_masks': [0],
            'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile84E940::OnArrival()',
            'kind': 'code', 'addr': oa, 'conv': 'thiscall',
            'nargs': 0, 'pop': 0, 'arg_masks': [0],
            'default': {'ret': 0}})
    return m


SETS = {
    # state 0: sequence over -> reload "<m_sAnimation>1", seq/frame 0
    'state0-reload': dict(state=0, eis=1),
    # state 0: mid-sequence -> FrameAdvance only
    'state0-mid': dict(state=0, eis=0),
    # shared 1/2/3 arm: sequence over -> FrameSet(0), state++, advance
    'state1-end': dict(state=1, eis=1),
    'state1-mid': dict(state=1, eis=0),
    # state 4: reload "<m_sAnimation>2", park on GetSequenceLength()-1
    'state4-reload': dict(state=4, eis=1, gsl=2, frame=7),
    'state4-mid': dict(state=4, eis=0),
    # state 5: frame 0 -> OnArrival, early return (no SetCoordinates tail)
    'state5-arrive': dict(state=5, frame=0),
    # state 5: frame > 0 -> decrement
    'state5-dec': dict(state=5, frame=3),
    # time stop held by someone else -> bare epilogue, empty call list
    'timestop-other': dict(state=1, tstop=1, caster=0x999),
    # time stop held by this projectile (m_id 0x777) -> state 1 runs
    'timestop-self': dict(state=1, eis=0, tstop=1, caster=0x777),
    # m_nState 6 -> switch default, SetCoordinates tail only
    'state-default': dict(state=6),
    # reload with a CRes present: m_bCacheHeader <- (header resref == "") both ways
    'state0-reload-c1': dict(state=0, eis=1, pres=1, eqc=1),
    'state0-reload-c0': dict(state=0, eis=1, pres=1, eqc=0),
    'state4-reload-c1': dict(state=4, eis=1, gsl=2, frame=7, pres=1, eqc=1),
    'state4-reload-c0': dict(state=4, eis=1, gsl=3, frame=7, pres=1, eqc=0),
    # state 4 park: GetSequenceLength answers BYTE 0 -> FrameSet(-1); 0x100 truncates to 0
    'state4-park-neg': dict(state=4, eis=1, gsl=0, frame=7),
    'state4-park-256': dict(state=4, eis=1, gsl=0x100, frame=7),
    'state4-park-255': dict(state=4, eis=1, gsl=255, frame=7),
    # states 2 and 3 share the arm of 1 (jump table 0x535A1C: 1/2/3 -> 0x5358BD)
    'state2-end': dict(state=2, eis=1),
    'state3-end': dict(state=3, eis=1),
    'state3-mid': dict(state=3, eis=0),
    'state5-dec-1': dict(state=5, frame=1),
    'state5-dec-wide': dict(state=5, frame=0x1FF),
    # negative time stop counter, own caster -> dispatch proceeds
    'timestop-neg-self': dict(state=1, eis=1, tstop=-1, caster=0x777),
    'timestop-neg-other': dict(state=0, tstop=-1, caster=0x778),
}
