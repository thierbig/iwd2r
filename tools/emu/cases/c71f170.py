"""0x71F170 CGameSprite::DisplayTextRef, in a made-up world (tools/emu/world.py).

7 sets: the 5 search sets plus 'tlk-text-sound', which pins
nameRef = -8 (below 0xfffffff9 unsigned -> `jb 0x71f31a`, the TLK name
arm) and scripts CTlkTable::Fetch 0x7941d0 on both sides to fill the
STR_RES blobs.  With the text strRes's cSound.pRes != 0 the exe's
sound arm executes (pRes gate `test eax,eax; je 0x71f3a8` at
0x71f39c..0x71f3a8, m_nLooping read [esp+0x5c], SetFireForget
0x7a8f60, SetChannel 0x7aa4b0, GetPos through the receiver vtable
slot 0x1c, Play 0x7a9db0), and operator!= ret 1 opens the DisplayText
arm (`mov ecx,[edx+0x1c88]` + CScreenWorld::DisplayText 0x692290) --
blocks 71f364..71f3d2, 7 of the 8 the search could not reach.
'name-arm' pins nameRef = -2 (inside [-7,-2]: 0x71f1e3
`cmp eax,0xfffffff9; jb` and 0x71f1f4 `cmp eax,0xfffffffe; ja` both
fall through) and drives the GetShare do-while head 71f218 the search
never reached: CInfGame::GetCharacterSlot 0x5bd650 (arg 0xfffffffe -
nameRef = 0, compared full both sides), GetShare 0x599a50 reting
SUCCESS 0 (exe .data 0x85186c/70/71/73 == ours' CGameObjectArray
constants 0/4/5/0, byte-verified) and writing the sprite through the
&out stack slot (rets_writes); the sprite's m_name (exe +0x5a4) = -1
so the exe skips its inline name refresh (0x4537f0 + second Fetch
stay unreached), operator= sources &m_sName (exe +0x5a0, m_pData =
CHBUF) on both sides -- exe `lea esi,[eax+0x5a0]` at 71f274, ours
via an ours-only inline_ok GetName stub reting the same address (exe
inlines the getter; ours calls it out-of-line, ours 5d3efd -> thunk
0x41e010 -> 0x5e1950) -- then ReleaseShare 0x599e70 (slot compared
full), and the same sound+DisplayText tail.  exe reads m_pObjectGame
[gbc+0x1c54] inline (planted with a fake CInfGame token); ours gets
it from an ours-only inline_ok CBaldurChitin::GetObjectGame stub,
and the CGameObjectArray receivers differ per side (exe
`lea ecx,[eax+0x372c]`, ours CInfGame::GetObjectArray stub ret) so
they are masked.

Conventions (following c465630/c5855b0):
 1. gbc chain: mem_map(0x20000000) + the gbc cell planted per side
    (exe 0x8cf6dc / ours g_pBaldurChitin map symbol); the exe lea's
    TLK +0x1cac and reads GetScreenWorld +0x1c88 off gbc inline, ours
    gets the same values from ours-only inline_ok
    CBaldurChitin::GetTlkTable/GetScreenWorld stub rets.
 2. Fetch scripted both sides, two calls per set (name then text):
    rets [1, 1]; rets_writes slot 1 = 20 dwords each call (szText :=
    blob, cSound.pRes := PRES, m_nLooping := loop, rest 0); arg_masks
    [None, None, 0]: receiver (gbc+0x1cac, same value both sides) and
    the dword-pushed strref compared, &strRes is stack.
 3. Synthetic receiver vtable (c5855b0): slot 0x1c = the
    CGameObject::GetPos stub (rets the pos block planted {x, y}),
    other slots tripwires; written on both sides; vptr_norm keeps
    ours' out-of-line CSound ctor vtbl store out of the state.
 4. Sound layer and DisplayText COMPARED (the callee/arg records are
    the arm proof); ctor/dtor family, trims and operator!= inline_ok
    (shape noise; the blob contents are never really compared).
 5. Layout asserts ours-side: STR_RES.cSound 4, CSound.pRes 8,
    CSound.m_nLooping 72, CGameObject::m_pArea 0x12 (exe reads
    [ebx+0x12] for the SetChannel area arg).
"""
import struct
from pathlib import Path

import world

CASE = world.case(
    0x71F170, 771, 'CGameSprite', 'CGameSprite::DisplayTextRef',
    vptr_norm=True,
    extra={
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'base_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),  # hand-written case marker; sizes.tsv lookup skipped
        'gbc_cell_orig': 0x8CF6DC,
        'gbc_cell_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'csctor_orig': 0x7A8BB0,
        'csctor_ours': ('map', '??0CString@@QAE@XZ'),
        'sndctor_ours': ('map', '??0CSound@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'eq_orig': 0x7FCD07,
        'eq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'gcs_orig': 0x5BD650,
        'gcs_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@'
                           'QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'ogame_ours': ('map',
                       '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oarr_ours': ('map',
                      '?GetObjectArray@CInfGame@@'
                      'QAEPAVCGameObjectArray@@XZ'),
        'gnm_ours': ('map', '?GetName@CGameSprite@@QAEABVCString@@XZ'),
        'snddtor_orig': 0x7A8E20,
        'snddtor_ours': ('map', '??1CSound@@UAE@XZ'),
        'fetch_orig': 0x7941D0,
        'fetch_ours': ('map', '?Fetch@CTlkTable@@QAEEIAAUSTR_RES@@@Z'),
        'gettlk_ours': ('map',
                        '?GetTlkTable@CBaldurChitin@@QAEAAVCTlkTable@@XZ'),
        'getsw_ours': ('map',
                       '?GetScreenWorld@CBaldurChitin@@'
                       'QAEPAVCScreenWorld@@XZ'),
        'triml_orig': 0x7FAF47,
        'triml_ours': ('map', '?TrimLeft@CString@@QAEXXZ'),
        'trimr_orig': 0x7FAEFB,
        'trimr_ours': ('map', '?TrimRight@CString@@QAEXXZ'),
        'sff_orig': 0x7A8F60,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setch_orig': 0x7AA4B0,
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play4_orig': 0x7A9DB0,
        'play4_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'cmp_orig': 0x7E7A54,
        'cmp_ours': ('map', '??9@YA_NABVCString@@PBD@Z'),
        'dt_orig': 0x692290,
        'dt_ours': ('map', '?DisplayText@CScreenWorld@@'
                           'QAEPAU__POSITION@@ABVCString@@0IIHE@Z'),
    })

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 720},
    'draw-3': {'seed': 17},
    'draw-4': {'seed': 24},
    'tlk-text-sound': {'seed': 0, 'set': {'arg0': -8, 'arg1': 500}},
    'name-arm': {'seed': 0, 'set': {'arg0': -2, 'arg1': 500}},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    pin = inp.get('set') or {}
    sound = pin.get('arg0') is not None
    nameRef = pin.get('arg0', 500) & 0xFFFFFFFF
    textRef = pin.get('arg1', 501) & 0xFFFFFFFF

    this = blk_alloc(0x600)
    vt = blk_alloc(0x40)        # synthetic CGameObject vtable
    pos = blk_alloc(8)          # GetPos result CPoint
    cells = blk_alloc(0x10)     # the 4 scalar args
    POSV, TRIPV = STUB_PAGE + 0x400, STUB_PAGE + 0x440

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x600,
                [('arg0', cells + 0x00, 4, 'val'),
                 ('arg1', cells + 0x04, 4, 'val'),
                 ('arg2', cells + 0x08, 4, 'val'),
                 ('arg3', cells + 0x0C, 4, 'val')])
    for i, val in enumerate((nameRef, textRef, 0x21424344, 0x31534346)):
        m.uc.mem_write(cells + 4 * i, pack('<I', val))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        assert go['m_pArea'][0] == 0x12
        assert layout.nested_offset(pdb, 'STR_RES', ('cSound',)) == 4
        so = layout.our_offsets(pdb, 'CSound')
        assert so['pRes'][0] == 8, 'CSound::pRes drift (exe gate cSound+8)'
        assert so['m_nLooping'][0] == 72, \
            'CSound::m_nLooping drift (exe gate [esp+0x5c])'

    def blob(content, size=0x20, nrefs=0x100):
        pad = size - 12 - len(content)
        raw = m.preseed_heap(size, pack('<iii', nrefs, len(content),
                                        size - 12)
                             + content + b'\0' * pad, 0)
        return raw + 12

    NAMEB = blob(b'NAME0')
    # draw sets leave the fetched text EMPTY so ours' inline
    # szText != "" agrees with the exe arm (empty -> skip DisplayText);
    # the sound set scripts operator!= ret 1 on both paths
    TEXTB = blob(b'TEXT0' if sound else b'')
    PRES = 0x20001100 if sound else 0

    # this-object plants (exe offsets): fake vptr, m_pArea
    m.uc.mem_write(this, pack('<I', vt))
    m.uc.mem_write(this + 0x12, pack('<I', this + 0x400))
    for k in range(16):
        m.uc.mem_write(vt + 4 * k, pack('<I', TRIPV))
    m.uc.mem_write(vt + 0x1C, pack('<I', POSV))
    m.uc.mem_write(pos, pack('<ii', 0x111, 0x222))

    # gbc chain outside the compared lanes; the exe lea's its tlk table
    # and reads its screen-world member off gbc inline, ours gets the
    # same values as the ours-only inline_ok getter stub rets
    m.uc.mem_map(0x20000000, 0xa000)
    gbc = 0x20000000
    m.uc.mem_write(addrs['gbc_cell_' + side], pack('<I', gbc))
    m.uc.mem_write(gbc + 0x1CAC, pack('<I', gbc + 0x2000))
    m.uc.mem_write(gbc + 0x1C88, pack('<I', gbc + 0x3000))

    # name-arm plants: fake CInfGame/CGameObjectArray tokens behind
    # m_pObjectGame (exe reads [gbc+0x1c54] inline, receivers masked),
    # and the GetShare &out sprite: m_name == -1 (exe +0x5a4) skips
    # the exe's inline name refresh; m_sName.m_pData (exe +0x5a0, the
    # operator= source on both sides) = CHBUF.  preseed_heap keeps the
    # sprite fields out of the compared lanes.
    FAKEDINF = blk_alloc(0x100)
    FAKEDARR = blk_alloc(0x40)
    FAKESPR = m.preseed_heap(0x600, b'\0' * 0x600, 0)
    CHBUF = m.preseed_heap(0x20, pack('<II', 0x100, 6) + b'GNOME0\0'
                           + b'\0' * (0x20 - 15), 0)
    m.uc.mem_write(gbc + 0x1C54, pack('<I', FAKEDINF))
    m.uc.mem_write(FAKESPR + 0x5A4, pack('<I', 0xFFFFFFFF))
    m.uc.mem_write(FAKESPR + 0x5A0, pack('<I', CHBUF))

    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': POSV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': pos}})
    m.add_stub({'name': 'CGameObject::vtable-unhooked-slot', 'kind': 'code',
                'addr': TRIPV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'noreturn': True})
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['csctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the CSound ctors of the stack strRes.cSounds
        m.add_stub({'name': 'CSound::CSound', 'kind': 'code',
                    'addr': addrs['sndctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
        # exe inlines lea [eax+0x1cac] / mov ecx,[edx+0x1c88]
        m.add_stub({'name': 'CBaldurChitin::GetTlkTable', 'kind': 'code',
                    'addr': addrs['gettlk_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': gbc + 0x1CAC}})
        m.add_stub({'name': 'CBaldurChitin::GetScreenWorld', 'kind': 'code',
                    'addr': addrs['getsw_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': gbc + 0x3000}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    # name = strResName.szText in the TLK arm (exe call 0x71f33a ->
    # operator= 0x7fcd07): COW pointer share, assign_ecx derefs the
    # source CString const& and stores m_pData through ecx; the write
    # lands in the stack local, dropped by keep()
    m.add_stub({'name': 'CString::operator=(CString const&)', 'kind': 'code',
                'addr': addrs['eq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'action': 'assign_ecx'}})
    m.add_stub({'name': 'CSound::~CSound', 'kind': 'code',
                'addr': addrs['snddtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CTlkTable::Fetch', 'kind': 'code',
                'addr': addrs['fetch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0],
                'default': {'ret': 1}, 'rets': [1, 1],
                'rets_writes': [[(1, [NAMEB, 0, 0, 0] + [0] * 16)],
                                [(1, [TEXTB, 0, 0, PRES] + [0] * 15
                                    + [0])]]})
    # name-arm family: only the [-7,-2] branch reaches these; the
    # both-side stubs are called by both sides there and by nobody in
    # the other six sets
    m.add_stub({'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
                'addr': addrs['gcs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 3}})
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': [0], 'rets_writes': [[(2, [FAKESPR])]]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the m_pObjectGame load, the +0x372c embedded
        # array and the GetName member reads; ours calls the getters
        # out-of-line (ours 5d3eae / 5d3efd / 5d3f0e..5d3f1b) --
        # inline_ok absorbs the one-sided calls
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['ogame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': FAKEDINF}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': FAKEDARR}})
        m.add_stub({'name': 'CGameSprite::GetName', 'kind': 'code',
                    'addr': addrs['gnm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True,
                    'default': {'ret': FAKESPR + 0x5A0}})
    m.add_stub({'name': 'CString::TrimLeft', 'kind': 'code',
                'addr': addrs['triml_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::TrimRight', 'kind': 'code',
                'addr': addrs['trimr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['sff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play(x,y,z,BOOL)', 'kind': 'code',
                'addr': addrs['play4_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 1}})
    # inline_ok both: exe calls cdecl 0x7e7a54, ours may inline the
    # compare or call the free ??9 -- scripted rets drive the szText
    # gate either way (present sets: rets exhaust to 0 -> arm skipped)
    m.add_stub({'name': 'CString::operator!=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['cmp_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                'inline_ok': True, 'default': {'ret': 0},
                'rets': [1] if sound else []})
    m.add_stub({'name': 'CScreenWorld::DisplayText', 'kind': 'code',
                'addr': addrs['dt_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, 0, None, None, None, None],
                'default': {'ret': 0}})
    return m
