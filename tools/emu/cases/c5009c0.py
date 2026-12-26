"""0x5009C0 CMessageSpellHitEffectSecondaryProjectile::MarshalMessage.

exe (docs/evidence/5009C0.md): NULL guard -> UtilAssert cold;
GetShare(this+4 /*m_targetId*/, THREAD_ASYNCH [0x851873]=0, &pObject,
INFINITE) retry while SHARED [0x851870]=4 / DENIED [0x851871]=5;
rc != SUCCESS [0x85186C]=0 -> *dwSize = 0, early return (0x500A42);
on SUCCESS read pObject m_remotePlayerID @+0x62 / m_remoteObjectID
@+0x66 then ReleaseShare (0x599E70); *dwSize = 0x23 (35), assert
<= STATICBUFFERSIZE [0x8ABE0C] cold; payload stores (0x500AD0..):
[0x00] rPID, [0x04] rOID, [0x08] WORD this+0xC (m_projectileType),
then a second GetShare on this+0xE (m_projectileTargetId) whose
FAIL writes rPID = 0 / rOID = [0x851878] INVALID_INDEX = -1
(0x500B47) and SUCCESS reads + ReleaseShare again; [0x0A] pt-rPID,
[0x0E] pt-rOID, [0x12] CPoint this+0x12, [0x1A] LONG this+0x1A
(m_height), [0x1E] int this+0x20 (field_20), [0x22] BYTE this+0x1E
(field_1E); cnt == *dwSize assert cold.  Ours (src/CMessage.cpp:
25615) is the same shape with the same field offsets, the same
fail-early return, and the same 0 / INVALID_INDEX fallback.

Fixture (clone of the 0x4FFF90 CMessageFamiliarAdd marshal case;
only the message class/size, the 0x23-byte payload width, and the
second GetShare round differ):
- stack args BYTE** pData / DWORD* dwSize: 'ref' slots -- bufslot
  planted [bufslot]=buf, sizeslot seeded 0xBEEF so *dwSize writes
  (0x23 / 0) are observable final-state writes.
- buf pre-seeded 0x5A; success sets overwrite [0..0x23), fail1
  leaves ALL of it 0x5A (the early-return width proof), pt-fail
  writes the 0 / -1 sentinel pair at +0x0A / +0x0E.
- GetShare is stubbed at real addresses per side (exe 0x599A50 /
  ours map): ppObject write-through injects the game object, rc
  scripted per set via rets=[...] then default SUCCESS -- the loop's
  only terminal; the ONE stub serves both GetShare rounds (scripts
  are consumed in call order, so ok = [0, 0], retry = [4, 0, 0]).
- exe inlines [baldur+0x1C54] / [game+0x372C]; ours goes through the
  real GetObjectGame / GetObjectArray accessors -- ours-side-only
  inline_ok stubs rets the same game / game+0x372C (c42dcf0/4f93b0
  precedent).
- the object field offsets (+0x62/+0x66) and all message field
  offsets are live-asserted against the ours PDB; the exe
  STATICBUFFERSIZE global is planted 0x4000 so its (cold) compare
  matches ours' folded constant.
"""
import struct
from pathlib import Path

EXE_RUN = 0x5009C0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_PID = 0x62                # CGameObject::m_remotePlayerID (both sides)
EXE_OID = 0x66                # CGameObject::m_remoteObjectID (both sides)
EXE_SBSZ = 0x8ABE0C           # exe STATICBUFFERSIZE file-static

CASE = {
    'name': 'CMessageSpellHitEffectSecondaryProjectile::MarshalMessage',
    'short': 'msg spellhit2 marshal',
    'exe': EXE_RUN,
    'ours': ('map',
             '?MarshalMessage@CMessageSpellHitEffectSecondaryProjectile'
             '@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageSpellHitEffectSecondaryProjectile',
    'this_size': 0x24,        # 0xC head + tid + type/ptid/pt/height/1E/20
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

_BASE = dict(share=[0, 0], tid=0x2A, ptid=0x401, ptype=0x1015,
             tx=0x11223344, ty=-5, height=0x7A, f1e=0xAB, f20=-7,
             pid=0x51507341, oid=0x7EA51B2C, ppid=0x12345678,
             poid=-3, seed=0xBEEF)

SETS = {
    # both GetShare rounds SUCCESS: dwSize=0x23, buf[0..0x23) filled
    'ok':         dict(_BASE),
    # different field values flow through (staleness/width proof)
    'ok-2':       dict(_BASE, ptype=0x1111, ppid=0x22222222,
                       poid=0x33333333, f1e=1, f20=99),
    # rc 1 (not SUCCESS/SHARED/DENIED) on round 1: *dwSize = 0 and
    # the buffer is left untouched (0x5A everywhere) -- the early
    # return at 0x500A42 vs our "if (rc != SUCCESS)" return.
    'fail1':      dict(_BASE, share=[1]),
    # round 2 fails: payload still marshalled with pt-rPID = 0 /
    # pt-rOID = INVALID_INDEX at +0x0A / +0x0E, rest normal
    'pt-fail':    dict(_BASE, share=[0, 1], ppid=0x5A5A5A5A),
    # retry scripts per round, then success (call order: round 1
    # consumes [4, 0], round 2 consumes [5, 4, 0])
    'retry-sh':   dict(_BASE, share=[4, 0, 0]),
    'retry-mix':  dict(_BASE, share=[5, 4, 0, 5, 4, 0]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x24)      # CMessageSpellHitEffectSecondaryProjectile
    obj = blk_alloc(0x100)      # fields only; read-only here
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C
    buf = blk_alloc(0x40)
    slots = blk_alloc(0x10)
    bufslot, sizeslot = slots, slots + 4

    # MarshalMessage(BYTE** pData, DWORD* dwSize): 'ref' pushes the
    # slot's address, so bufslot/sizeslot ARE the pushed arg values
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    # message fields (exe store table == ours field offsets)
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<H', inp['ptype']))
    m.uc.mem_write(this + 0xE, struct.pack('<I', inp['ptid']))
    m.uc.mem_write(this + 0x12, struct.pack('<ii', inp['tx'], inp['ty']))
    m.uc.mem_write(this + 0x1A, struct.pack('<i', inp['height']))
    m.uc.mem_write(this + 0x1E, struct.pack('<B', inp['f1e']))
    m.uc.mem_write(this + 0x20, struct.pack('<i', inp['f20']))

    # CGameObject fields both sides read @+0x62 / +0x66
    m.uc.mem_write(obj + EXE_PID, struct.pack('<I', inp['pid']))
    m.uc.mem_write(obj + EXE_OID, struct.pack('<i', inp['oid']))

    # pData/dwSize slots + preseeded buffer ([0x23..) must survive every set)
    m.uc.mem_write(bufslot, struct.pack('<I', buf))
    m.uc.mem_write(sizeslot, struct.pack('<I', inp['seed']))
    m.uc.mem_write(buf, b'\x5a' * 0x40)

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
        msg = layout.our_offsets(pdb,
                                 'CMessageSpellHitEffectSecondaryProjectile')
        assert bc['m_pObjectGame'][0] == EXE_CH_GAME
        assert go['m_remotePlayerID'][0] == EXE_PID, 'm_remotePlayerID moved'
        assert go['m_remoteObjectID'][0] == EXE_OID, 'm_remoteObjectID moved'
        assert msg['m_projectileType'][0] == 0xC, 'm_projectileType moved'
        assert msg['m_projectileTargetId'][0] == 0xE, 'm_projectileTargetId moved'
        assert msg['m_projectileTarget'][0] == 0x12, 'm_projectileTarget moved'
        assert msg['m_height'][0] == 0x1A, 'm_height moved'
        assert msg['field_1E'][0] == 0x1E, 'field_1E moved'
        assert msg['field_20'][0] == 0x20, 'field_20 moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pairs -- the semantic observables
    stub('CGameObjectArray::GetShare',
         addrs['share_' + ('orig' if o else 'ours')], 'thiscall', 4, 16,
         arg_masks=[None, None, 0, 0, None],
         default={'writes': [(2, [obj])], 'ret': 0},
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
