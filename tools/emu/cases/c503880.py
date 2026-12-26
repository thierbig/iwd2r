"""0x503880 CMessagePlaySoundRef::Run -- differential emu case.

exe (capstone on 0x503880): builds a stack CSound (ctor 0x7A8BB0,
dtor 0x7A8E20), INLINES CResHelper<CSound>::SetResRef (operator!= /
operator== vs the empty CResRef global 0x8C5CF8, CDimm::GetResObject
0x786DF0 through [g_pChitin 0x8CF6D8]+0x542, CancelRequest /
Request / operator= on the hit arms), then `if (!m_nLooping)
SetFireForget(TRUE)` (0x7A8F60), GetShare(m_targetId this+4,
THREAD_ASYNCH 0x851873, &ppObj, -1) retry loop (rc==SHARED
0x851870 / DENIED 0x851871), and on SUCCESS 0x85186C:
SetChannel(m_nChannel byte this+0x14, [obj+0x12] /*area inlined
from CGameObject::GetArea*/) -> two vtable slot-7 calls
[obj+0x1C] /*GetPos, CPoint& -> [pt]/[pt+4]*/ -> Play(x, y, 0,
FALSE) -> ReleaseShare; else SetChannel(14, visibleArea
[game+0x37E0 idx] -> [game+idx*4+0x37E2]) -> Play(FALSE).
Ours (src/CMessage.cpp:16044) is the same shape but calls the
out-of-line CResHelper<CResWave,4>::SetResRef, CSound accessors,
GetArea/GetVisibleArea -- stubbed inline_ok ours-side so the
CHECKED pairs (GetShare/ReleaseShare/SetChannel/Play/SetFireForget/
GetPos) compare the real observables.

Fixture (c503430 CMessagePlaySound::Run sibling):
- object = blob in the blk pool; fake vtable slot 7 (0x1C, same
  slot both sides -- ours CGameObject.h pins GetPos at 0x1C) ->
  stub-lane GetPos rets a planted CPoint blk (x@0, y@4); area
  dword planted at obj+0x12 both sides (ours layout assert).
- GetShare rets-scripted rc streams, writes the object into
  stack-arg slot 2 (&ppObj); threadNum masked at BYTE width,
  &ppObj masked (Task-165 dead high word / per-side stack addr).
- CSound ctor/dtor stubbed inline_ok BOTH sides so the local
  starts from zeroed emu stack (== real ctor state: cResRef "",
  pRes NULL, m_nLooping 0) and the SetFireForget gate fires
  deterministically.
- game chain: baldur+0x1C54 -> game; game+0x372C is the array
  receiver both sides; visibleArea idx/array planted at
  game+0x37E0/0x37E2 exe-side, ours GetVisibleArea stub rets the
  same value. g_pChitin planted exe-side (0x8CF6D8 is .bss).
"""
import struct
from pathlib import Path

EXE_RUN = 0x503880
EXE_G_BALDUR = 0x8CF6DC
EXE_G_CHITIN = 0x8CF6D8       # .bss -> planted (exe side only)
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_VA_IDX = 0x37E0           # CInfGame visible-area index byte
EXE_VA_ARR = 0x37E2           # CInfGame visible-area pointer array
EXE_CTOR = 0x7A8BB0
EXE_DTOR = 0x7A8E20
EXE_GETRES = 0x786DF0         # CDimm::GetResObject
EXE_SFF = 0x7A8F60            # CSound::SetFireForget
EXE_SETCH = 0x7AA4B0
EXE_PLAY4 = 0x7A9DB0          # Play(x, y, z, replay)
EXE_PLAY1 = 0x7A9B10          # Play(replay)
EXE_GETSHARE = 0x599A50
EXE_RELSHARE = 0x599E70

CASE = {
    'name': 'CMessagePlaySoundRef::Run',
    'short': 'msg playsoundref run',
    'exe': EXE_RUN,
    'ours': ('map', '?Run@CMessagePlaySoundRef@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySoundRef',
    'this_size': 0x18,        # targetId@4 + resref@0xC + channel@0x14 + bPos@0x15
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpchitin_orig': EXE_G_CHITIN,
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'getvis_ours': ('map', '?GetVisibleArea@CInfGame@@QAEPAVCGameArea@@XZ'),
        'getarea_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
        'setresref_ours': ('map',
            '?SetResRef@?$CResHelper@VCResWave@@$03@@QAEXABVCResRef@@HH@Z'),
        'ctor_orig': EXE_CTOR,
        'ctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'dtor_orig': EXE_DTOR,
        'dtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'sff_orig': EXE_SFF,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setch_orig': EXE_SETCH,
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play4_orig': EXE_PLAY4,
        'play4_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'play1_orig': EXE_PLAY1,
        'play1_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'share_orig': EXE_GETSHARE,
        'share_ours': ('map',
            '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': EXE_RELSHARE,
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'success_orig': 0x85186C,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': 0x851870,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': 0x851871,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': 0x851873,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
}

_BASE = dict(tid=0x2A, ref=b'SNDSHLD1', share=[0], ch=3, area=0x1A2B,
             px=100, py=200, va_idx=0, va=0x51F00)

SETS = {
    # plain SUCCESS: SetChannel(area) -> GetPos x2 -> Play(x,y,0,FALSE)
    # -> ReleaseShare
    'succ':       dict(_BASE),
    # GetShare retry arms
    'retry-sh':   dict(_BASE, share=[4, 0]),
    'retry-deny': dict(_BASE, share=[5, 0]),
    'retry-mix':  dict(_BASE, share=[4, 5, 0]),
    # rc not in {SHARED, DENIED, SUCCESS}: else branch -> SetChannel(14,
    # visibleArea) + Play(FALSE), no ReleaseShare
    'fail1':      dict(_BASE, share=[1]),
    # else branch with a nonzero visible-area index (idx*4 addressing)
    'fail6':      dict(_BASE, share=[6], va_idx=2),
    # channel BYTE width (0xFF) through SetChannel arg mask
    'ch-ff':      dict(_BASE, ch=0xFF),
    # empty wire resref: exe operator==(m_cResSound, "") hits -> whole
    # SetResRef request block skipped, no GetResObject call
    'empty-ref':  dict(_BASE, ref=b'\x00' * 8),
    # signed coordinate widths through the GetPos lane + Play args
    'neg-pt':     dict(_BASE, px=-5, py=-7),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    vt = blk_alloc(0x80)        # fake CGameObject vtable
    vt_gp = blk_alloc(0x10)     # stub-lane target for slot 7 (GetPos)
    pt = blk_alloc(0x10)        # CPoint returned by GetPos
    obj = blk_alloc(0x20)       # shared object: vptr + area @0x12
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3800)    # array @0x372C, visibleArea @0x37E0/0x37E2
    chitin = blk_alloc(0x600)   # exe cDimm receiver @+0x542 (never deref'd)

    # Run() takes no stack args (UAEXXZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # message fields: m_targetId @+4 (LONG), m_cResSound @+0xC (8
    # bytes), m_nChannel @+0x14 (BYTE) -- raw wire semantics (no ==TRUE
    # fold; fixed in 907ef32d2 for UnmarshalMessage 0x5036E0)
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, inp['ref'])
    m.uc.mem_write(this + 0x14, struct.pack('<B', inp['ch']))

    # fake object vtable: slot 7 (byte 0x1C) = GetPos, area @ obj+0x12
    m.uc.mem_write(obj, struct.pack('<I', vt))
    m.uc.mem_write(vt + 0x1C, struct.pack('<I', vt_gp))
    m.uc.mem_write(obj + 0x12, struct.pack('<I', inp['area']))
    # CPoint returned by GetPos (CPoint& -> caller derefs [pt]/[pt+4])
    m.uc.mem_write(pt, struct.pack('<ii', inp['px'], inp['py']))

    # globals + pointer chain
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    m.uc.mem_write(game + EXE_ARR_REL, struct.pack('<I', 0))  # count 0
    # visible area: index byte + pointer slot (exe else branch reads
    # these; ours GetVisibleArea stub rets the same value)
    m.uc.mem_write(game + EXE_VA_IDX, struct.pack('<B', inp['va_idx']))
    m.uc.mem_write(game + EXE_VA_ARR + 4 * inp['va_idx'],
                   struct.pack('<I', inp['va']))
    if o:
        # g_pChitin is .bss: plant the chitin blob for the cDimm
        # receiver computation (lea ecx,[eax+0x542] before the stubbed
        # GetResObject call -- the stub never dereferences it)
        m.uc.mem_write(addrs['gpchitin_orig'], struct.pack('<I', chitin))

    # live asserts: enum constants + layout pins
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + ('_orig' if o else '_ours')], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if not o:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        go = layout.our_offsets(pdb, 'CGameObject')
        msg = layout.our_offsets(pdb, 'CMessagePlaySoundRef')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert go['m_pArea'][0] == 0x12, 'CGameObject::m_pArea moved'
        assert go['m_pos'][0] == 0x6, 'CGameObject::m_pos moved'
        assert msg['m_targetId'][0] == 4, 'm_targetId moved'
        assert msg['m_cResSound'][0] == 0xC, 'm_cResSound moved'
        assert msg['m_nChannel'][0] == 0x14, 'm_nChannel moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetShare',
         addrs['share_' + ('orig' if o else 'ours')], 'thiscall', 4, 16,
         arg_masks=[None, None, 0xFF, 0, None],
         default={'writes': [(2, [obj])], 'ret': 0}, rets=inp['share'])
    stub('CGameObjectArray::ReleaseShare',
         addrs['relshare_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None, None, 0xFF, None], default={'ret': 0})
    stub('CSound::SetChannel',
         addrs['setch_' + ('orig' if o else 'ours')], 'thiscall', 2, 8,
         arg_masks=[None, 0xFF, None], default={'ret': 0})
    stub('CSound::Play4', addrs['play4_' + ('orig' if o else 'ours')],
         'thiscall', 4, 16, arg_masks=[None] * 5, default={'ret': 0})
    stub('CSound::Play1', addrs['play1_' + ('orig' if o else 'ours')],
         'thiscall', 1, 4, arg_masks=[None, None], default={'ret': 0})
    stub('CSound::SetFireForget',
         addrs['sff_' + ('orig' if o else 'ours')], 'thiscall', 1, 4,
         arg_masks=[None, None], default={'ret': 0})
    stub('CGameObject::GetPos', vt_gp, 'thiscall', 0, 0,
         default={'ret': pt})

    # CSound ctor/dtor: stubbed inline_ok BOTH sides -- the emu stack
    # starts zeroed, which is exactly the real ctor's end state
    # (cResRef "", pRes NULL, m_nLooping 0), so the !m_nLooping gate
    # fires deterministically and no CSound internals run.
    stub('CSound::ctor', addrs['ctor_' + ('orig' if o else 'ours')],
         'thiscall', 0, 0, inline_ok=True, default={'ret': 0})
    stub('CSound::dtor', addrs['dtor_' + ('orig' if o else 'ours')],
         'thiscall', 0, 0, inline_ok=True, default={'ret': 0})

    if o:
        # exe inlines SetResRef; its GetResObject arm returns NULL ->
        # empty path (operator= writes planted bytes; CancelRequest /
        # Request arms never fire with pRes == NULL)
        stub('CDimm::GetResObject', EXE_GETRES, 'thiscall', 3, 12,
             inline_ok=True, default={'ret': 0})
    else:
        # ours calls the out-of-line helpers the exe inlined -- script
        # them to the same values the exe reads/plants directly
        stub('CResHelper::SetResRef', addrs['setresref_ours'],
             'thiscall', 3, 12, inline_ok=True, default={'ret': 0})
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
        stub('CInfGame::GetVisibleArea', addrs['getvis_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': inp['va']})
        # exe inlines area as [obj+0x12] (planted both sides); ours
        # calls the real accessor -- hand it the same value
        stub('CGameObject::GetArea', addrs['getarea_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': inp['area']})
    return m
