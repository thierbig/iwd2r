"""0x45E2E0 CGameAIGame::CGameAIGame() -> this.

The register-with-object-array ctor: SEH-framed body, CGameAIBase base
ctor 0x44c4b0, the derived vtable store ([esi] = 0x848aa4, exe
0x45e302), then chitin -> m_pObjectGame (+0x1c54) -> &m_cObjectArray
(+0x372c) and CGameObjectArray::Add(&m_id, this, INFINITE) 0x59a0f0
(exe 0x45e328).  The BYTE return is compared against the static
CGameObjectArray::SUCCESS byte (ds:0x85186c, exe 0x45e32d -- a real
.data byte, 0, on both images): only when Add FAILED does the deleting
dtor run -- `push 1; call dword ptr [edx]` slot 0 (exe 0x45e33f) --
and the ctor still returns this.

exe vs ours (map): same shape, ours through ILT thunks -- base ctor
0x4BDC49 -> 0x4BD4F0, vtable store 0x4BDC4E (0xc4e648), g_pBaldurChitin
0x4BDC54 (0xecc284), then ours calls the two accessors OUT-OF-LINE
(GetObjectGame 0x4BDC61, GetObjectArray 0x4BDC68) where the exe
inlines both loads; Add via ILT 0x4BDC76; the same `cmp al, byte
[SUCCESS]` 0x4BDC7B; the same slot-0 deleting dispatch 0x4BDC89.  The
accessors are stubbed ours-side (inline_ok, exe inlines them) and
route to one shared chitin/game fixture through each side's live
offsets (CBaldurChitin.h:163 m_pObjectGame exe 0x1c54; CInfGame.h:607
pins m_cObjectArray at 0x372c), so the Add stub records the same
array `this` on both sides.  The base ctor is stubbed on BOTH sides
(paired -- its body is the whole 0x598-byte CGameAIBase init, covered
by the class's own layout pins; the ctor under test only observes
Add's return).  The vtable slot 0 is poisoned on both sides (exe
0x848aa4 / ours ??_7CGameAIGame@@6B@) so `delete this` lands on a
recorded stub; vptr_norm normalizes each side's own vptr store at 0.
"""

import struct

VT_DTOR = 0xB00

CASE = {
    'name': 'CGameAIGame::CGameAIGame',
    'short': 'AIGame::ctor',
    'exe': 0x45E2E0,
    'ours': '??0CGameAIGame@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CGameAIGame',
    'this_size': 0x5A0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'base_orig': 0x44C4B0,
              'base_ours': ('map', '??0CGameAIBase@@QAE@XZ'),
              'add_orig': 0x59A0F0,
              'add_ours': ('map',
                           '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
              'vtable_orig': 0x848AA4,
              'vtable_ours': ('map', '??_7CGameAIGame@@6B@'),
              'getgame_ours': ('map',
                               '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarray_ours': ('map',
                                '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'ptr',
}

_GEO = {}  # side -> {'game': chitin m_pObjectGame offset,
           #           'array': CInfGame m_cObjectArray offset}


def _geo(side, pe):
    """Per-side offsets to one shared chitin/game fixture: exe from the
    src /* XXXX */ comments (vanilla literals, never rot); ours live
    from the build PDB."""
    if side not in _GEO:
        from pathlib import Path
        import layout
        src = Path(__file__).resolve().parents[3] / 'src'
        if side == 'orig':
            _GEO[side] = {'game': layout.exe_offsets_dir(
                'CBaldurChitin', src)['m_pObjectGame'],
                'array': layout.exe_offsets_dir(
                    'CInfGame', src)['m_cObjectArray']}
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            _GEO[side] = {'game': layout.our_offsets(
                pdb, 'CBaldurChitin')['m_pObjectGame'][0],
                'array': layout.our_offsets(
                    pdb, 'CInfGame')['m_cObjectArray'][0]}
    return _GEO[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    geo = _geo(side, pe)
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + geo['game'], struct.pack('<I', game))
    # poison vtable slot 0 (scalar deleting dtor): the ctor itself
    # stores its own vtable address into [this], so overwriting the
    # vtable CONTENTS routes `delete this` to a recorded stub on both
    # sides.
    m.uc.mem_write(addrs['vtable_' + side],
                   struct.pack('<I', STUB_PAGE + VT_DTOR))
    # paired: the whole CGameAIBase init runs behind this stub on both
    # sides; only Add's BYTE return is observable here.
    m.add_stub({'name': 'CGameAIBase::CGameAIBase', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': inp['add_rc']}})
    m.add_stub({'name': 'CGameAIGame::`scalar deleting dtor`', 'kind': 'code',
                'addr': STUB_PAGE + VT_DTOR, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines both loads; ours calls the real accessors
        # (inline_ok keeps the call lists comparable) -- route them to
        # the shared fixture.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarray_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + geo['array']}})
    return m


SETS = {
    # 1. Add returns SUCCESS (0 == ds:0x85186c) -> no delete, eax = this
    's01-add-success-no-delete': dict(add_rc=0),
    # 2. Add fails -> slot-0 deleting dtor fires, eax still this
    's02-add-fail-delete-this': dict(add_rc=1),
    # 3. a third return value -- the arm is `!= SUCCESS`, not `!= 0`
    's03-add-fail-rc3': dict(add_rc=3),
}
