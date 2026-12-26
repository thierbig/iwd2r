"""0x504740 CMessageRemoveReplies::MarshalMessage -- differential emu case.

exe (Ghidra): NULL guard -> UtilAssert cold; GetShare(this+4 /*tid*/,
0, &ppObj, -1) retry while 4/SHARED or 5/DENIED; rc != 0/SUCCESS ->
*dwSize = 0 and return; else read sprite m_remotePlayerID @+0x62 /
m_remoteObjectID @+0x66, ReleaseShare, len = *(m_name.pchData - 8)
(GetLength INLINED, MFC header), *dwSize = len + 0x16, write
*pData[0..4) = rPID, [4..8) = rOID, [8..10) = SHORT len,
[10..10+len) = name bytes (rep movsd + movsb, i.e. inlined memcpy),
[10+len..14+len) = m_entryIndex @+0x10, +len+0x14 = m_marker @+0x14,
+len+0x12+... = m_nameColor @+0x18, cnt==dwSize assert cold.  Ours
(src/CMessage.cpp:16387) is the same shape; ours calls the real
CString::GetLength (inline_ok stub, same value) and imports memcpy
through the IAT ('copy' stub) where vanilla inlines the copy.

Fixture (0x503210 marshal case + the fake-CString lane from
0x503AA0; CString member is a bare pchData pointer @+0xC with the
MFC length dword at pchData-8, so both sides read the identical
memory):
- stack args are BYTE** pData / DWORD* dwSize: slots block planted
  [bufslot]=buf, [sizeslot]=0xBEEF seed so both *dwSize writes
  (len+0x16 on success sets, 0 on fail1) are observable final-state
  writes.
- buf pre-seeded 0x5A; success sets overwrite [0..len+0x16); fail1
  must leave the 0x5A pattern untouched.
- GetShare/ReleaseShare stubbed at real addresses per side; rc
  scripted per set (rets=[...] then default SUCCESS).
- CString::GetBuffer is a real call on BOTH sides (exe 0x7FCFFE /
  ours map) -- kept CHECKED: same receiver (&m_name) and the same
  len argument, returning the fake pchData.
- name lens cover the exe copy granularity: 6 (movsd + movsb tail),
  4 (exact movsd), 11 (two movsd + three movsb), 0 (no copy).
"""
import struct
from pathlib import Path

EXE_RUN = 0x504740
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_ARR_REL = 0x372C          # CInfGame -> CGameObjectArray (both sides)
EXE_PID = 0x62                # CGameObject::m_remotePlayerID (both sides)
EXE_OID = 0x66                # CGameObject::m_remoteObjectID (both sides)
EXE_SBSZ = 0x8ABE0C           # exe STATICBUFFERSIZE file-static
EXE_GETBUFFER = 0x7FCFFE      # CString::GetBuffer(int)

CASE = {
    'name': 'CMessageRemoveReplies::MarshalMessage',
    'short': 'msg removereply marshal',
    'exe': EXE_RUN,
    'ours': ('map', '?MarshalMessage@CMessageRemoveReplies@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageRemoveReplies',
    'this_size': 0x1C,        # 0xC head + CString + 3 LONGs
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
        'getbuffer_orig': EXE_GETBUFFER,
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'getlength_ours': ('map', '?GetLength@CString@@QBEHXZ'),
        # our rebuild imports memcpy; vanilla inlines rep movsd+movsb.
        'memcpyiat_ours': ('import', 'memcpy'),
    },
}

_BASE = dict(share=[0], tid=0x2A, name=b'Gideon',
             entry=0x1234, marker=-5, color=0xFF804021,
             pid=0x51507341, oid=0x7EA51B2C, seed=0xBEEF)

SETS = {
    # len 6: dwSize=0x1c, one movsd + movsb tail
    'ok6':        dict(_BASE),
    # len 4: exact dword copy, no tail
    'ok4':        dict(_BASE, name=b'Tann'),
    # len 11: two movsd + three movsb tail bytes
    'ok11':       dict(_BASE, name=b'VampireKing'),
    # len 0: *dwSize = 0x16, GetBuffer(0), zero-byte copy
    'ok-empty':   dict(_BASE, name=b''),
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
    buf = blk_alloc(0x40)
    slots = blk_alloc(0x10)
    bufslot, sizeslot = slots, slots + 4

    # MarshalMessage(BYTE** pData, DWORD* dwSize): 'ref' pushes the
    # slot's address, so pData/sizeslot ARE the pushed arg values
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', bufslot, 4, 'ref'), ('dwSize', sizeslot, 4, 'ref')])

    # message fields: m_targetId @+4, m_name (CString) @+0xC,
    # m_entryIndex @+0x10, m_marker @+0x14, m_nameColor @+0x18
    name = inp['name']
    rblk = blk_alloc(8 + 16)
    rd = rblk + 8                            # fake-CString data pointer
    m.uc.mem_write(this + 4, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0xC, struct.pack('<I', rd))
    m.uc.mem_write(this + 0x10, struct.pack('<i', inp['entry']))
    m.uc.mem_write(this + 0x14, struct.pack('<i', inp['marker']))
    m.uc.mem_write(this + 0x18, struct.pack('<I', inp['color']))

    # MFC CString header: length dword at pchData-8; bytes at pchData
    m.uc.mem_write(rblk, struct.pack('<I', len(name)))
    m.uc.mem_write(rd, name + b'\x00' * (16 - len(name)))

    # CGameObject fields the exe/ours both read @+0x62 / +0x66
    m.uc.mem_write(sprite + EXE_PID, struct.pack('<I', inp['pid']))
    m.uc.mem_write(sprite + EXE_OID, struct.pack('<i', inp['oid']))

    # pData/dwSize slots + preseeded buffer (fail1 must not touch it)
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
        msg = layout.our_offsets(pdb, 'CMessageRemoveReplies')
        assert go['m_remotePlayerID'][0] == EXE_PID, 'm_remotePlayerID moved'
        assert go['m_remoteObjectID'][0] == EXE_OID, 'm_remoteObjectID moved'
        assert cm['m_targetId'][0] == 4, 'm_targetId moved'
        assert msg['m_name'][0] == 0xC, 'm_name moved'
        assert msg['m_entryIndex'][0] == 0x10, 'm_entryIndex moved'
        assert msg['m_marker'][0] == 0x14, 'm_marker moved'
        assert msg['m_nameColor'][0] == 0x18, 'm_nameColor moved'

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
    # real call both sides: receiver is &m_name (same address each
    # side), arg is the full string length, ret = fake pchData
    stub('CString::GetBuffer', addrs['getbuffer_' + ('orig' if o else 'ours')],
         'thiscall', 1, 4, default={'ret': rd})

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
