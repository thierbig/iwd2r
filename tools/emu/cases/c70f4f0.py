"""CGameChunk::CGameChunk (0x70F4F0) vs ours' CGameChunk::CGameChunk.

Success arm, empty sSound: ctor base-inits (CGameObject ctor native), copies
the 16-dword terrain table from the colorRangeValues arg, CGameAnimation
ctor (exe inline vptr+zeros / ours native), CSound ctor (native on both
sides; the exe keeps m_pSoundMixer as a static at 0x9060EC fed from
[g_pChitin]+0x3C8, ours' static via map name -- absolute writes stay out of
final_state, so only the values must match), Add (stub: writes the fake id
0x1234 through the &m_id arg), AddToArea (stub), SetAnimationType (stub
returns an ANIMV block pointer stored into the m_animation ptr member),
SetChannel (native; mixer-not-initialized -> early FALSE on both sides).

The empty sSound takes the exe's resref early-out at 0x70f596; ours has no
early-out and runs the temp CResRef ctor + operator= unconditionally,
writing zeros over zeros -- final state equal, write-seq differs, so the
expected verdict is EQUAL(state,layout).  The fail arm (virtual delete) is
undriven by design.  vptr_norm zaps the vtable stores; field_map bridges
the nested m_animation/m_sound layout drift.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameChunk::CGameChunk',
    'short': 'ctor: terrain-table copy from colorRangeValues, CGameAnimation '
             '+ CSound sub-ctors, array Add (fake id via &m_id), AddToArea '
             '(LIST_FRONT/posZ/pos/area), SetAnimationType stub stores the '
             'anim ptr, SetChannel early-FALSE on the uninitialized mixer; '
             'empty sSound -> exe resref early-out vs ours unconditional '
             'zero copy',
    'exe': 0x70F4F0,
    'ours': ('map', '??0CGameChunk@@QAE@GPAEABVCString@@PAVCGameArea@@'
             'ABVCPoint@@3HHEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameChunk',
    'this_size': 0x120,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'sat_orig': 0x6A1800,   # CGameAnimationType::SetAnimationType
        'sat_ours': ('map', '?SetAnimationType@CGameAnimationType@@SAPAV1@GPAEG@Z'),
        'add_orig': 0x59A0F0,   # CGameObjectArray::Add
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,   # CGameObject::AddToArea
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        # chitin seam: exe g_pBaldurChitin (game lookup) and g_pChitin
        # (CSound ctor's mixer lookup) are two globals over one blob.
        'cbaldur_orig': 0x8CF6DC,
        'cbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'suc_orig': 0x85186C,   # CGameObjectArray::SUCCESS
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'lf_orig': 0x84C50C,    # CGameObject::LIST_FRONT
        'lf_ours': ('map', '?LIST_FRONT@CGameObject@@2EB'),
        # base ctor, stubbed paired: the exe ctor's real body drags in a
        # sub-ctor chain (0x40AE80 seeded from [0x8C17A8] -> .data dispatch
        # 0x84713C -> live engine singletons the emulator cannot plant) --
        # stubbing leaves the CGameObject base fields zero on BOTH sides.
        'gctor_orig': 0x4C7B30,
        'gctor_ours': ('map', '??0CGameObject@@QAE@XZ'),
    },
}

EXE_GAME_IN_CHITIN = 0x1C54
EXE_ARRAY_OFF = 0x372C     # CInfGame::m_cObjectArray
EXE_MIXER_OFF = 0x3C8      # CChitin::cSoundMixer (exe CSound ctor lea)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        array_off = (layout.our_offsets(pdb, 'CInfGame')
                     ['m_cObjectArray'][0])
        mixer_off = layout.our_offsets(pdb, 'CChitin')['cSoundMixer'][0]
        game_pad = EXE_ARRAY_OFF - array_off
    else:
        game_in_chitin = EXE_GAME_IN_CHITIN
        mixer_off = None
        game_pad = 0

    this = blk_alloc(0x120)
    crv = blk_alloc(0x80)
    ssnd = blk_alloc(0x40)
    blkb = blk_alloc(0x40)
    area = blk_alloc(0x40)
    pos = blk_alloc(8)
    vel = blk_alloc(8)
    game = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    scal = [blk_alloc(4) for _ in range(5)]

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120, [
        ('facing', scal[0], 4, 'val'),
        ('crv', crv, 0x80, 'ref'),
        ('ssound', ssnd, 0x20, 'ref'),
        ('area', area, 0x40, 'ref'),
        ('pos', pos, 8, 'ref'),
        ('vel', vel, 8, 'ref'),
        ('posz', scal[1], 4, 'val'),
        ('h2', scal[2], 4, 'val'),
        ('e1', scal[3], 4, 'val'),
        ('e2', scal[4], 4, 'val'),
    ])

    # Empty sSound, both sides header-based (ours' compiled CResRef(const
    # CString&) at 0x6edca0 reads m_pData at object+0 then nDataLength at
    # m_pData-8, same as exe VC6 CString): CStringData header
    # {nRefs=1, nDataLength=0, nAllocLength=0x40} 12 bytes, chars at +12.
    m.uc.mem_write(blkb, struct.pack('<iii', 1, 0, 0x40) + b'\0' * 20)
    m.uc.mem_write(ssnd, struct.pack('<IIII', blkb + 12, 0, 0, 0))

    m.uc.mem_write(pos, struct.pack('<ii', 100, 80))

    # Chitin seam (c405f60 game_pad trick): the exe's inline game lookup
    # ([chitin]+0x1C54, array at +0x372C) and ours' accessor chain land on
    # the same absolute array address; the two chitin globals sit over one
    # blob so the CSound ctor's mixer value matches too (exe [g_pChitin]
    # +0x3C8 vs ours [g_pChitin]+cSoundMixer).
    m.uc.mem_write(addrs['cbaldur_' + side], struct.pack('<I', chitin))
    chitin_val = chitin if side == 'orig' \
        else chitin + (EXE_MIXER_OFF - mixer_off)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin_val))
    m.uc.mem_write(chitin + game_in_chitin, struct.pack('<I', game + game_pad))

    m.uc.mem_write(addrs['suc_' + side], b'\x00')
    m.uc.mem_write(addrs['lf_' + side], b'\x00')

    for blk, v in zip(scal, (inp['facing'], inp['posz'], inp['h2'],
                             inp['e1'], inp['e2'])):
        m.uc.mem_write(blk, struct.pack('<I', v & 0xFFFFFFFF))

    ANIMV = blk_alloc(4)
    IDV = 0x1234

    m.add_stub({'name': 'CGameAnimationType::SetAnimationType',
                'kind': 'code', 'addr': addrs['sat_' + side],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [0xFFFF, None, 0xFFFF],
                'default': {'ret': ANIMV}})
    m.add_stub({'name': 'CGameObjectArray::Add',
                'kind': 'code', 'addr': addrs['add_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, 0],
                'default': {'writes': [(1, [IDV])], 'ret': 0}})
    m.add_stub({'name': 'CGameObject::AddToArea',
                'kind': 'code', 'addr': addrs['ata_' + side],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, None, 0xFFFF, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::CGameObject',
                'kind': 'code', 'addr': addrs['gctor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    return m


W = dict(facing=1, posz=0, h2=0, e1=1, e2=1)

SETS = {
    'empty-sound': dict(W),
}
