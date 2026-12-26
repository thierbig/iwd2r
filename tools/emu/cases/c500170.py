"""0x500170 CMessageFamiliarAdd::Run -- differential emu case.

exe (Ghidra, docs/evidence/500170.md): GetDeny([baldur+0x1C54]+0x372C
inlined receiver, m_targetId, 0, -1) retry while SHARED/DENIED; on
SUCCESS: pSprite->GetObjectType() (vtable +4) == '1' (0x31) and
m_bGlobal ([sprite+0x4C52]) != 0 -> build CAIObjectType temp (11-param
ctor 0x40AE80: EA_NEUTRAL 0x80 when m_bFamiliarAdd==0, EA_FAMILIAR 3
otherwise), call [vtable+0xBC] SetAIType(&temp, 1, 0), ~CString
0x7FCC1A (inlined temp dtor teardown), then RemoveCharacterFromFamiliars
(0x5BDB20) / AddCharacterToFamiliars (0x5BDAA0); ReleaseDeny(tid, 0, -1)
in SUCCESS regardless.  Ours (src/CMessage.cpp:25283): same flow, the
accessor chain is real out-of-line calls (GetObjectGame/GetObjectArray)
and the temp dtor shape is our own (CString teardown invisible below).

Fixture:
- fake sprite blob with vptr -> fake vtable: every slot -> one stub lane
  (GetObjectType), slot 0xBC -> the SetAIType lane, so both sides land
  on the same lanes regardless of slot arithmetic.
- CAIObjectType ctor stubbed BOTH sides (c403a40 precedent): the 11
  literals ARE the observable -- exe folds EA_NEUTRAL/EA_FAMILIAR
  immediates, ours loads the EA_FAMILIAR/EA_NEUTRAL statics (live-read
  asserted 0x80/3, and TYPE_SPRITE == 0x31, the exe literal).
- invisible plumbing (inline_ok, out of the compare): exe's direct
  ~CString 0x7FCC1A vs ours' dtor shape (??1CAIObjectType lane, unused
  if the dtor inlines), ours' GetObjectGame/GetObjectArray accessors
  (exe inlines the chain), ours /GS cookie check.
- sets cover: add / remove arm, nonglobal sprite (no temp, no familiars
  call), not-sprite (gtype 0x32, no temp), deny failure (ret 1: only
  GetDeny, no ReleaseDeny), and a SHARED retry (rets [4, 0]).
"""
import struct
from pathlib import Path

EXE_RUN = 0x500170
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (inlined)
EXE_ARR = 0x372C              # CInfGame::m_cObjectArray rel (inlined)
EXE_GETDENY = 0x599C70
EXE_RELEASEDENY = 0x59A010
EXE_ADDFAM = 0x5BDAA0
EXE_REMFAM = 0x5BDB20
EXE_AIOBJ_CTOR = 0x40AE80     # CAIObjectType 11-param ctor
EXE_CSTR_DTOR = 0x7FCC1A      # ~CString (exe's inlined temp teardown)
EXE_GLOBAL = 0x4C52           # CGameSprite::m_bGlobal (both sides)
EXE_SETAITYPE_SLOT = 0xBC     # CGameSprite vtable slot

CASE = {
    'name': 'CMessageFamiliarAdd::Run',
    'short': 'msg familiaradd run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessageFamiliarAdd@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageFamiliarAdd',
    'this_size': 0x10,        # CMessage head 0xC + m_bFamiliarAdd + pad
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map',
                        '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gdeny_orig': EXE_GETDENY,
        'gdeny_ours': ('map',
                       '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rdeny_orig': EXE_RELEASEDENY,
        'rdeny_ours': ('map',
                       '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'addfam_orig': EXE_ADDFAM,
        'addfam_ours': ('map',
                        '?AddCharacterToFamiliars@CInfGame@@QAEHH@Z'),
        'remfam_orig': EXE_REMFAM,
        'remfam_ours': ('map',
                        '?RemoveCharacterFromFamiliars@CInfGame@@QAEHH@Z'),
        'objctor_orig': EXE_AIOBJ_CTOR,
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'csdt_orig': EXE_CSTR_DTOR,
        'csdt_ours': ('map', '??1CString@@QAE@XZ'),
        'aidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'tsprite_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
        'eafam_ours': ('map', '?EA_FAMILIAR@CAIObjectType@@2EB'),
        'eaneu_ours': ('map', '?EA_NEUTRAL@CAIObjectType@@2EB'),
    },
}

SETS = {
    'add':       dict(tid=0x1234, add=1, bg=1, gt=0x31, deny=[0]),
    'remove':    dict(tid=0x2345, add=0, bg=1, gt=0x31, deny=[0]),
    'nonglobal': dict(tid=0x3456, add=1, bg=0, gt=0x31, deny=[0]),
    'notsprite': dict(tid=0x4567, add=1, bg=1, gt=0x32, deny=[0]),
    'fail-deny': dict(tid=0x5678, add=1, bg=1, gt=0x31, deny=[1]),
    'retry-sh':  dict(tid=0x6789, add=1, bg=1, gt=0x31, deny=[4, 0]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x10)      # CMessageFamiliarAdd
    baldur = blk_alloc(0x1C90)
    game = blk_alloc(0x40)      # fake CInfGame (array offset asserted)
    sprite = blk_alloc(0x4C60)  # fake CGameSprite object
    vt = blk_alloc(0xC0)        # fake sprite vtable
    vt_got = blk_alloc(0x10)    # stub lane: GetObjectType (all slots)
    vt_sat = blk_alloc(0x10)    # stub lane: SetAIType (slot 0xBC)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])             # Run() takes no stack args

    # message fields: m_targetId @+4, m_bFamiliarAdd @+0xC
    m.uc.mem_write(this + 0, struct.pack('<I', 0x5A5A5A5A))
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 8, struct.pack('<I', 0x5A5A5A5A))
    m.uc.mem_write(this + 0xC, struct.pack('<B', inp['add']))
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    # fake sprite: vptr -> fake vtable, every slot -> GetObjectType lane
    # except 0xBC -> SetAIType lane; m_bGlobal planted per set
    m.uc.mem_write(sprite, struct.pack('<I', vt))
    for slot in range(0, 0xC0, 4):
        m.uc.mem_write(vt + slot, struct.pack('<I', vt_got))
    m.uc.mem_write(vt + EXE_SETAITYPE_SLOT, struct.pack('<I', vt_sat))
    m.uc.mem_write(sprite + EXE_GLOBAL, struct.pack('<B', inp['bg']))

    if not o:
        # ours' enum statics vs the exe's folded literals (0x31 is the
        # exe GetObjectType compare; 3/0x80 the ctor immediates)
        for nm, want in (('tsprite', 0x31), ('eafam', 3), ('eaneu', 0x80)):
            got = bytes(m.uc.mem_read(addrs[nm + '_ours'], 1))
            assert got == bytes([want]), (side, nm, got.hex())
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msgb = layout.our_offsets(pdb, 'CMessage')
        msg = layout.our_offsets(pdb, 'CMessageFamiliarAdd')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        inf = layout.our_offsets(pdb, 'CInfGame')
        assert msgb['m_targetId'][0] == 4, 'm_targetId moved'
        assert msg['m_bFamiliarAdd'][0] == 0xC, 'm_bFamiliarAdd moved'
        assert spr['m_bGlobal'][0] == EXE_GLOBAL, 'm_bGlobal moved'
        assert inf['m_cObjectArray'][0] == EXE_ARR, 'm_cObjectArray moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    w = 'orig' if o else 'ours'
    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetDeny', addrs['gdeny_' + w], 'thiscall',
         4, 16, arg_masks=[None, None, 0xFF, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0},
         rets=inp['deny'])
    stub('CGameObjectArray::ReleaseDeny', addrs['rdeny_' + w],
         'thiscall', 3, 12, arg_masks=[None, None, 0xFF, None],
         default={'ret': 0})
    stub('CInfGame::AddCharacterToFamiliars', addrs['addfam_' + w],
         'thiscall', 1, 4, arg_masks=[None, None], default={'ret': 0})
    stub('CInfGame::RemoveCharacterFromFamiliars', addrs['remfam_' + w],
         'thiscall', 1, 4, arg_masks=[None, None], default={'ret': 0})
    # CAIObjectType temp ctor: the 11 literals carry the EA observable
    # (exe immediates vs ours' loaded statics); masks cover the receiver
    # (caller stack temp, per-side address) and the dead high words VC6
    # pushes for BYTE params
    stub('CAIObjectType::ctor', addrs['objctor_' + w], 'thiscall', 11, 44,
         arg_masks=[0] + [0xFF] * 8 + [None, 0xFF, None],
         default={'ret': 0})
    # invisible CString plumbing: exe inlines the temp dtor and calls
    # ~CString 0x7FCC1A directly; ours either inlines the whole dtor or
    # calls ??1CAIObjectType out-of-line -- both lanes inline_ok so the
    # teardown shape never enters the compare
    stub('CString::~CString', addrs['csdt_' + w], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
    if not o:
        stub('CAIObjectType::dtor', addrs['aidtor_ours'], 'thiscall',
             0, 0, arg_masks=[0], default={'ret': 0}, inline_ok=True)
        # exe inlines [baldur+0x1C54] / [+0x372C]; ours uses real
        # accessors -- script them to the same blobs
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, arg_masks=[None], inline_ok=True,
             default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, arg_masks=[None], inline_ok=True,
             default={'ret': game + EXE_ARR})
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0, default={'ret': this}, inline_ok=True)

    # virtual lanes on the fake sprite vtable -- receiver is the sprite
    # blob, allocated at the same address both sides; SetAIType's arg1
    # is the CAIObjectType temp (per-side stack address, masked)
    stub('CGameObject::GetObjectType', vt_got, 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0}, rets=[inp['gt']])
    stub('CGameSprite::SetAIType', vt_sat, 'thiscall', 3, 12,
         arg_masks=[None, 0, None, None], default={'ret': 0})
    return m
