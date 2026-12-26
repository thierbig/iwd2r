"""0x5034E0 CMessagePlaySoundRef::MarshalMessage -- differential emu case.

exe (Ghidra): CAIObjectType 11-arg zero ctor first (never read --
exe-only token, inline_ok); NULL guard -> UtilAssert cold; GetShare
retry loop; SUCCESS arm reads rPID @+0x62 / rOID @+0x66 +
ReleaseShare, MISS arm (rc != 0) keeps rPID = 0 / rOID = -1 and
DOES NOT zero *dwSize -- marshal continues either way;
CResRef::CopyToString(&strLocal) fills a local CString from
m_cResSound @+0xC; len = *(strLocal.pchData - 8) (GetLength
inlined), *dwSize = len + 0xb; write *pData[0..4) = rPID,
[4..8) = rOID, [8] = BYTE len, [9..9+len) = name bytes (inlined
memcpy: rep movsd + movsb), [9+len] = BYTE this+0x14 (m_nChannel),
[10+len] = BYTE this+0x15 (m_bPositioned), cnt==dwSize assert cold,
CString dtor x2 + CAIObjectType's embedded CString at epilog.
Ours (src/CMessage.cpp) is the same shape including the miss arm
(marshal continues with rPID 0 / rOID INVALID_INDEX -- same divergence
from the standard early-return family as 0x503AA0, pinned by the
miss sets).

Fixture (0x504740 RemoveReplies marshal case + the 0x503AA0
CString-local lane: CopyToString/GetBuffer receivers are stack
LOCALS (different address per side) so both are inline_ok with the
fixture-driven ret; GetBuffer's len argument stays provable through
the wire bytes instead):
- m_cResSound CResRef @+0xC planted (stubbed CopyToString reads
  nothing, but the bytes keep the receiver realistic); the fake
  CString local gets pchData = rd with the MFC length dword at rd-8
  and the name bytes at rd, identical memory read by both sides.
- buf pre-seeded 0x5A; success AND miss sets overwrite [0..len+0xb).
- GetShare/ReleaseShare stubbed at real addresses per side; rc
  scripted per set (rets=[...] then default SUCCESS).
- name lens cover the exe copy granularity: 6, 4, 11, 0.
- channel/positioned BYTE stores proved raw by ok-two (0x81/0x55).
"""
import struct
from pathlib import Path

EXE_RUN = 0x5034E0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_PID = 0x62                # CGameObject::m_remotePlayerID (both sides)
EXE_OID = 0x66                # CGameObject::m_remoteObjectID (both sides)
EXE_SBSZ = 0x8ABE0C           # exe STATICBUFFERSIZE file-static
EXE_CAICTOR = 0x40AE80        # CAIObjectType 11-arg ctor (exe-only token)
EXE_COPYTOSTRING = 0x78A9F0   # CResRef::CopyToString(CString&)
EXE_GETBUFFER = 0x7FCFFE      # CString::GetBuffer(int)
EXE_CSTRINGDTOR = 0x7FCC1A    # CString::~CString

CASE = {
    'name': 'CMessagePlaySoundRef::MarshalMessage',
    'short': 'msg playsoundref marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessagePlaySoundRef@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessagePlaySoundRef',
    'this_size': 0x18,        # 0xC head + CResRef(8) + BYTE + BOOLEAN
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
        'caictor_orig': EXE_CAICTOR,
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'copytostring_orig': EXE_COPYTOSTRING,
        'copytostring_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'getbuffer_orig': EXE_GETBUFFER,
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'getlength_ours': ('map', '?GetLength@CString@@QBEHXZ'),
        'cstringdtor_orig': EXE_CSTRINGDTOR,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor_ours': ('map', '??0CString@@QAE@XZ'),
        # our rebuild imports memcpy; vanilla inlines rep movsd+movsb.
        'memcpyiat_ours': ('import', 'memcpy'),
    },
}

_BASE = dict(share=[0], tid=0x2A, resref=b'SNDSHLD1',
             channel=3, pos=1,
             pid=0x51507341, oid=0x7EA51B2C, seed=0xBEEF)

SETS = {
    # len 6: dwSize=0x11, one movsd + movsb tail, chan/pos at +9+len
    'ok6':        dict(_BASE, name=b'GhoulC'),
    # len 4: exact dword copy, no tail
    'ok4':        dict(_BASE, name=b'Toll'),
    # len 11: two movsd + three movsb tail bytes
    'ok11':       dict(_BASE, name=b'VampireKing'),
    # len 0: *dwSize = 0xb, GetBuffer(0), zero-byte copy
    'ok-empty':   dict(_BASE, name=b''),
    # channel/positioned are raw BYTE stores (no ==1 fold)
    'ok-two':     dict(_BASE, name=b'Bat', channel=0x81, pos=0x55),
    # MISS arm: rc 1 -> rPID=0, rOID=-1 in the payload, *dwSize STILL
    # len+0xb (no early return) and buf fully overwritten
    'miss1':      dict(_BASE, name=b'Missed', share=[1]),
    # miss after retries: same continue-marshal shape
    'miss-retry': dict(_BASE, name=b'Missed', share=[4, 5, 1]),
    # success retry scripts, then real payload
    'retry-sh':   dict(_BASE, name=b'Bat', share=[4, 0]),
    'retry-deny': dict(_BASE, name=b'Bat', share=[5, 0]),
    # retry mix + negative LONG m_remoteObjectID + second value set
    'retry-mix':  dict(_BASE, name=b'Bat', share=[5, 4, 0],
                       pid=0x11111111, oid=-2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(CASE['this_size'])
    sprite = blk_alloc(0x100)   # fields only; read-only here
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameObjectArray embedded @+0x372C
    buf = blk_alloc(0x40)
    slots = blk_alloc(0x10)
    bufslot, sizeslot = slots, slots + 4

    # MarshalMessage(BYTE** pData, DWORD* dwSize): 'ref' pushes the
    # slot's address, so pData/sizeslot ARE the pushed arg values
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    # message fields: m_targetId @+4, m_cResSound CResRef @+0xC (8
    # bytes), m_nChannel BYTE @+0x14, m_bPositioned BOOLEAN @+0x15
    name = inp['name']
    resref = inp['resref']
    rblk = blk_alloc(8 + 16)
    rd = rblk + 8                            # fake-CString data pointer
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, resref + b'\x00' * (8 - len(resref)))
    m.uc.mem_write(this + 0x14, struct.pack('<B', inp['channel']))
    m.uc.mem_write(this + 0x15, struct.pack('<B', inp['pos']))

    # fake CString local the CopyToString stub fills: MFC header
    # (length dword at pchData-8) + bytes, identical read both sides
    m.uc.mem_write(rblk, struct.pack('<I', len(name)))
    m.uc.mem_write(rd, name + b'\x00' * (16 - len(name)))

    # CGameObject fields the exe/ours both read @+0x62 / +0x66
    m.uc.mem_write(sprite + EXE_PID, struct.pack('<I', inp['pid']))
    m.uc.mem_write(sprite + EXE_OID, struct.pack('<i', inp['oid']))

    # pData/dwSize slots + preseeded buffer (only [0..len+0xb) changes)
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
        go = layout.our_offsets(pdb, 'CGameObject')
        cm = layout.our_offsets(pdb, 'CMessage')
        msg = layout.our_offsets(pdb, 'CMessagePlaySoundRef')
        assert go['m_remotePlayerID'][0] == EXE_PID, 'm_remotePlayerID moved'
        assert go['m_remoteObjectID'][0] == EXE_OID, 'm_remoteObjectID moved'
        assert cm['m_targetId'][0] == 4, 'm_targetId moved'
        assert msg['m_cResSound'][0] == 0xC, 'm_cResSound moved'
        assert msg['m_nChannel'][0] == 0x14, 'm_nChannel moved'
        assert msg['m_bPositioned'][0] == 0x15, 'm_bPositioned moved'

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

    # string-local lane: receivers are stack LOCALS (different address
    # per side) -- inline_ok with the fixture-driven pchData write
    stub('CResRef::CopyToString',
         addrs['copytostring_' + ('orig' if o else 'ours')],
         'thiscall', 1, 4,
         default={'writes': [(0, [rd])], 'ret': 0}, inline_ok=True)
    stub('CString::GetBuffer',
         addrs['getbuffer_' + ('orig' if o else 'ours')],
         'thiscall', 1, 4, default={'ret': rd}, inline_ok=True)
    # exe: TWO dtor calls (the second belongs to the CAIObjectType's
    # embedded CString); ours: ONE -- inline_ok keeps the tail equal.
    stub('CString::~CString',
         addrs['cstringdtor_' + ('orig' if o else 'ours')],
         'thiscall', 0, 0, default={'ret': 0}, inline_ok=True)
    stub('CAIObjectType::CAIObjectType',
         addrs['caictor_' + ('orig' if o else 'ours')],
         'thiscall', 11, 44, ret='ecx', inline_ok=True)

    if not o:
        # exe inlines GetLength (header dword at pchData-8); ours may
        # call the real function -- same value either way, not compared
        stub('CString::GetLength', addrs['getlength_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': len(inp['name'])})
        # exe inlines [baldur+0x1C54] / [game+0x372C]; ours uses the
        # real accessors -- script them so the GetShare receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetObjectArray', addrs['getarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_ARR_REL})
        # vanilla inlines the copy (rep movsd + movsb); ours imports
        # memcpy through the vcruntime140 IAT (call -> jmp [slot]).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
