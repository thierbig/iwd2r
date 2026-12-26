"""0x503210 CMessagePlaySound::MarshalMessage -- differential emu case.

exe (Ghidra): NULL guard -> UtilAssert cold; GetShare(this+4 /*tid*/,
0, &ppObj, -1) retry while 4/SHARED or 5/DENIED; rc != 0/SUCCESS ->
*dwSize = 0 and return; else read sprite m_remotePlayerID @+0x62 /
m_remoteObjectID @+0x66, ReleaseShare, *dwSize = 0xb, STATICBUFFERSIZE
assert cold (exe reads DAT_008abe0c), write *pData[0..4) = rPID,
[4..8) = rOID, [8] = BYTE this+0x14 (m_soundId),
[9] = (int)this+0xC == 1 (m_showText), [10] = (int)this+0x10 == 1
(m_showCircle), cnt==dwSize assert cold.  Ours
(src/CMessage.cpp:15771) is the same shape with the same field
offsets and the same ==1 (not truthiness) compares.

Fixture (clone of the 0x4F9890 CMessageChangeDirection marshal case;
only the message class, its symbol, the dwSize and the two BOOL
fields differ):
- stack args are BYTE** pData / DWORD* dwSize: slots block planted
  [bufslot]=buf, [sizeslot]=0xBEEF seed so both *dwSize writes (0xb on
  success sets, 0 on fail1) are observable final-state writes.
- buf pre-seeded 0x5A; success sets overwrite [0..11) with the planted
  sprite fields + soundId + the two BOOL folds (final-state compared);
  fail1 must leave the 0x5A pattern untouched.
- GetShare is stubbed at real addresses per side (exe 0x599A50 /
  ours map): ppObject write-through injects the sprite, rc scripted
  per set (rets=[...] then default SUCCESS -- the loop's only
  terminal); masks: ppObject exe &stack local vs ours arg home.
- exe inlines [baldur+0x1C54] / [game+0x372C]; ours goes through the
  real GetObjectGame / GetObjectArray accessors -- ours-side-only
  inline_ok stubs rets the same game / game+0x372C (c42dcf0/4f9890
  precedent).
- sprite field offsets (m_remotePlayerID/m_remoteObjectID) and the
  message fields (m_showText @+0xC, m_showCircle @+0x10, m_soundId
  @+0x14) are live-asserted against the ours PDB; the exe
  STATICBUFFERSIZE global is planted 0x4000 so its (cold) compare
  matches ours' folded constant.
"""
import struct
from pathlib import Path

EXE_RUN = 0x503210
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_PID = 0x62                # CGameObject::m_remotePlayerID (both sides)
EXE_OID = 0x66                # CGameObject::m_remoteObjectID (both sides)
EXE_SBSZ = 0x8ABE0C           # exe STATICBUFFERSIZE file-static

CASE = {
    'name': 'CMessagePlaySound::MarshalMessage',
    'short': 'msg playsound marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessagePlaySound@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySound',
    'this_size': 0x18,        # 0xC CMessage head + 2 BOOL + BYTE (+pad)
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'share_orig': 0x599A50,
        'share_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': 0x599E70,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'success_orig': 0x85186C,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': 0x851870,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': 0x851871,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': 0x851873,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'sbsz_orig': EXE_SBSZ,
    },
}

_BASE = dict(share=[0], tid=0x2A, text=1, circle=1, sound=0xAB,
             pid=0x51507341, oid=0x7EA51B2C, seed=0xBEEF)

SETS = {
    # SUCCESS: dwSize=0xb, buf[0..11) = rPID/rOID/soundId/text==1/circle==1
    'ok':         dict(_BASE),
    # BOOL folds are ==1: 0 must marshal 0 (not-TRUE path)
    'ok-false':   dict(_BASE, text=0, circle=0),
    # ==1 is equality, not truthiness: 2 / 0x55 marshal 0; sound 0xFF
    'ok-two':     dict(_BASE, text=2, circle=0x55, sound=0xFF),
    # rc 1 (not SUCCESS/SHARED/DENIED): *dwSize = 0, buf untouched
    'fail1':      dict(_BASE, share=[1]),
    # share retry scripts, then success
    'retry-sh':   dict(_BASE, share=[4, 0]),
    'retry-deny': dict(_BASE, share=[5, 0]),
    # retry mix + negative LONG m_remoteObjectID + second value set
    'retry-mix':  dict(_BASE, share=[5, 4, 0], pid=0x11111111, oid=-2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    sprite = blk_alloc(0x100)   # fields only; read-only here
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C
    buf = blk_alloc(0x20)
    slots = blk_alloc(0x10)
    bufslot, sizeslot = slots, slots + 4

    # MarshalMessage(BYTE** pData, DWORD* dwSize): 'ref' pushes the
    # slot's address, so pData/sizeslot ARE the pushed arg values
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    # message fields: m_targetId @+4, m_showText @+0xC, m_showCircle
    # @+0x10, m_soundId BYTE @+0x14
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<i', inp['text']))
    m.uc.mem_write(this + 0x10, struct.pack('<i', inp['circle']))
    m.uc.mem_write(this + 0x14, struct.pack('<B', inp['sound']))

    # CGameObject fields the exe/ours both read @+0x62 / +0x66
    m.uc.mem_write(sprite + EXE_PID, struct.pack('<I', inp['pid']))
    m.uc.mem_write(sprite + EXE_OID, struct.pack('<i', inp['oid']))

    # pData/dwSize slots + preseeded buffer (fail1 must not touch it)
    m.uc.mem_write(bufslot, struct.pack('<I', buf))
    m.uc.mem_write(sizeslot, struct.pack('<I', inp['seed']))
    m.uc.mem_write(buf, b'\x5a' * 0x20)

    # globals + game pointer chain
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))
    m.uc.mem_write(game + EXE_ARR_REL, struct.pack('<I', 0))  # count 0
    if o:
        m.uc.mem_write(addrs['sbsz_orig'], struct.pack('<I', 0x4000))

    # live asserts: enum constants + (ours) layout pins
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + ('_orig' if o else '_ours')], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        go = layout.our_offsets(pdb, 'CGameObject')
        cm = layout.our_offsets(pdb, 'CMessage')
        msg = layout.our_offsets(pdb, 'CMessagePlaySound')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert go['m_remotePlayerID'][0] == EXE_PID, 'm_remotePlayerID moved'
        assert go['m_remoteObjectID'][0] == EXE_OID, 'm_remoteObjectID moved'
        assert cm['m_targetId'][0] == 4, 'm_targetId moved'
        assert msg['m_showText'][0] == 0xC, 'm_showText moved'
        assert msg['m_showCircle'][0] == 0x10, 'm_showCircle moved'
        assert msg['m_soundId'][0] == 0x14, 'm_soundId moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetShare',
         addrs['share_' + ('orig' if o else 'ours')], 'thiscall', 4, 16,
         arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [sprite])], 'ret': 0},
         rets=inp['share'])  # items must be ints: 4-byte stores
    stub('CGameObjectArray::ReleaseShare',
         addrs['release_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None] * 4, default={'ret': 0})

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetShare receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
    return m
