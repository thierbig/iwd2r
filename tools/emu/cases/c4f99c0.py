"""0x4F99C0 CMessageChangeDirection::UnmarshalMessage -- differential emu case.

exe (Ghidra): NULL guard -> UtilAssert cold; cnt = SPEC_MSG_HEADER_LENGTH
(exe global 0x85E670 = 3); remotePlayerID = DWORD [pData+3],
remoteObjectID = DWORD [pData+7]; CGameRemoteObjectArray::Find(rPID,
rOID, &localObjectID) on &m_cRemoteObjectArray (embedded CInfGame
+0x375A); rc != 1/TRUE -> return FALSE; else m_targetId @+4 =
localObjectID, m_face WORD @+0xC = [pData+0xB], cnt(13)==dwSize
assert cold, return TRUE.  Ours (src/CMessage.cpp:11588) same shape;
 localObjectID is a local (exe reuses arg1's stack home for it --
VC6 arg-home reuse; the stub writes each side's own home so the
m_targetId store compares, the home pointer itself is masked).

Fixture (clone of the 0x4F94E0 CMessageAnimationChange unmarshal
case; only the message class, its symbol, and the +0xC field differ):
- stack args are BYTE* pData / DWORD dwSize pushed by VALUE: two
  one-dword 'val' blocks, [pdcell]=msgbuf, [szcell]=13 (dwSize must
  equal the marshaled length 3+4+4+2; the final assert is cold).
- msgbuf preseeded 0x5A with payload planted at +3/+7/+0xB -- a stray
  header-length misread would land on 0x5A filler bytes.
- Find stubbed at real addresses per side (exe 0x59B300 / ours map):
  rets scripted per set (1 TRUE, 0, 2), through-pointer write of the
  scripted localObjectID into stack-arg slot 2, arg_masks zero the
  per-side &localObjectID home (norm-arg index 3; receiver = index 0).
- this+4 / this+0xC preseeded garbage: fail sets must leave them
  untouched (write-seq compares absence too).
- exe inlines [baldur+0x1C54] / [game+0x375A]; ours goes through the
  real GetObjectGame / GetRemoteObjectArray accessors -- ours-side
  inline_ok stubs rets the same game / game+0x375A (c42dcf0/4f94e0
  precedent).
- SPEC_MSG_HEADER_LENGTH live-read (exe 0x85E670 / ours map symbol)
  must equal 3 on both sides; message field offsets live-asserted
  against the ours PDB.
"""
import struct
from pathlib import Path

EXE_RUN = 0x4F99C0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_RARR_REL = 0x375A         # CInfGame -> CGameRemoteObjectArray (both)
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessageChangeDirection::UnmarshalMessage',
    'short': 'msg changedir unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageChangeDirection@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageChangeDirection',
    'this_size': 0x10,        # 0xC CMessage head + SHORT m_face
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'baldur_orig': EXE_G_BALDUR,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getobj_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getrarr_ours': ('map', '?GetRemoteObjectArray@CInfGame@@QAEPAVCGameRemoteObjectArray@@XZ'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'spec_orig': EXE_SPEC,
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}

_BASE = dict(find=[1], rid=0x51507341, oid=0x7EA51B2C, face=0x1F4,
             lid=0x2A, dwsz=13)

SETS = {
    # TRUE: m_targetId = localObjectID, m_face = [pData+0xB]
    'ok':      dict(_BASE),
    # every value different: staleness/width proof (m_targetId is a
    # full DWORD of the scripted out-value, m_face WORD 0xFFFF)
    'ok-2':    dict(_BASE, rid=0x401, oid=-2, face=0xFFFF, lid=0x12345678),
    # Find FALSE: return 0, this untouched
    'fail0':   dict(_BASE, find=[0]),
    # BYTE 2 still != TRUE: same FALSE path, second value set
    'fail2':   dict(_BASE, find=[2]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x10)      # CMessageChangeDirection
    msgbuf = blk_alloc(0x20)    # marshaled special message
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameRemoteObjectArray embedded @+0x375A
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    # UnmarshalMessage(BYTE* pData, DWORD dwSize), both by value
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    # marshaled payload at cnt=3 / 7 / 0xB over the 0x5A preseed
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, struct.pack('<I', inp['rid']))
    m.uc.mem_write(msgbuf + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(msgbuf + 0xB, struct.pack('<H', inp['face']))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', inp['dwsz']))

    # fail sets must leave these preseeded values untouched
    m.uc.mem_write(this + 4, struct.pack('<I', 0xDEAD0001))
    m.uc.mem_write(this + 0xC, struct.pack('<H', 0xDEAD))

    # globals + game pointer chain
    m.uc.mem_write(addrs['baldur_' + ('orig' if o else 'ours')],
                   struct.pack('<I', baldur))
    m.uc.mem_write(baldur + EXE_CH_GAME, struct.pack('<I', game))

    # live asserts: SPEC_MSG_HEADER_LENGTH == 3 on BOTH sides
    got = struct.unpack('<I', bytes(m.uc.mem_read(
        addrs['spec_' + ('orig' if o else 'ours')], 4)))[0]
    assert got == 3, (side, 'SPEC_MSG_HEADER_LENGTH', got)
    if not o:
        # ours-side only: the vanilla exe has no .pdb to read
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        msg = layout.our_offsets(pdb, 'CMessage')
        cd = layout.our_offsets(pdb, 'CMessageChangeDirection')
        assert msg['m_targetId'][0] == 4, 'm_targetId moved'
        assert cd['m_face'][0] == 0xC, 'm_face moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pair -- the semantic observable: which key the
    # message resolves to, and whether the FALSE path is taken
    stub('CGameRemoteObjectArray::Find',
         addrs['find_' + ('orig' if o else 'ours')], 'thiscall', 3, 12,
         arg_masks=[None, None, None, 0],
         default={'writes': [(2, [inp['lid']])], 'ret': 0},
         rets=inp['find'])  # items must be ints: 4-byte stores

    if not o:
        # exe inlines [baldur+0x1C54] / [game+0x375A]; ours uses the
        # real accessors -- script them so the Find receiver compares
        stub('CBaldurChitin::GetObjectGame', addrs['getobj_ours'],
             'thiscall', 0, 0, inline_ok=True, default={'ret': game})
        stub('CInfGame::GetRemoteObjectArray', addrs['getrarr_ours'],
             'thiscall', 0, 0, inline_ok=True,
             default={'ret': game + EXE_RARR_REL})
    return m
