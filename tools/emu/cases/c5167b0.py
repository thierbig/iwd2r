"""0x5167B0 CMessageChangeStat::UnmarshalMessage -- differential emu case.

exe (Ghidra, docs/evidence/5167B0.md): NULL guard -> UtilAssert cold;
cnt = SPEC_MSG_HEADER_LENGTH (exe global 0x85E670 = 3); remotePlayerID
= DWORD [pData+3], remoteObjectID = DWORD [pData+7];
CGameRemoteObjectArray::Find(rPID, rOID, &localObjectID) on
&m_cRemoteObjectArray (embedded CInfGame +0x375A); if Find == 1:
m_targetId @+4 = localObjectID, WORD @+0xC = [pData+0xB] (m_stat),
DWORD @+0xE = [pData+0xD] (m_value), BYTE @+0x12 = [pData+0x11]
(m_modify), cnt(0x12) == dwSize assert cold (exe folds to
dwSize != 0x12 -> UtilAssert 0x7d63, s_cnt____dwSize @0x8a7758),
return 1; else return 0 with NO stores.  Ours (src/CMessage.cpp:29199)
same shape -- the Find-fail path is a plain `return FALSE` (Task-191
precedent 06c6cfbd9), and the trailing assert is cnt == dwSize
(fixed this batch, commit 20ac235ef; ours previously re-asserted
pData != NULL there).

Fixture (clone of c4ffcd0 CMessageExitStoreMode::UnmarshalMessage;
only the message class, its symbol, this_size 0x14, and the three
+0xB/+0xD/+0x11 wire fields differ):
- stack args are BYTE* pData / DWORD dwSize pushed by VALUE: two
  one-dword 'val' blocks, [pdcell]=msgbuf, [szcell]=0x12 (dwSize must
  equal the marshaled length 3+4+4+2+4+1; the final assert is cold).
- msgbuf preseeded 0x5A with payload planted at +3/+7/+0xB/+0xD/+0x11
  -- a stray header-length misread would land on 0x5A filler bytes.
- Find stubbed at real addresses per side (exe 0x59B300 / ours map):
  rets scripted per set (1 TRUE, 0, 2), through-pointer write of the
  scripted localObjectID into stack-arg slot 2, arg_masks zero the
  per-side &localObjectID home (norm-arg index 3; receiver = index 0).
- this blob preseeded garbage (m_targetId 0xDEAD0001, 0xEE on the
  three fields): ok sets must show the scripted localObjectID +
  payload fields, fail sets must leave ALL of it untouched -- any
  skipped or extra store is visible.
- exe inlines [baldur+0x1C54] / [game+0x375A]; ours goes through the
  real GetObjectGame / GetRemoteObjectArray accessors -- ours-side
  inline_ok stubs rets the same game / game+0x375A (c42dcf0/4ffcd0
  precedent).
- SPEC_MSG_HEADER_LENGTH live-read (exe 0x85E670 / ours map symbol)
  must equal 3 on both sides; message field offsets live-asserted
  against the ours PDB.
"""
import struct
from pathlib import Path

EXE_RUN = 0x5167B0
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_RARR_REL = 0x375A         # CInfGame -> CGameRemoteObjectArray (both)
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessageChangeStat::UnmarshalMessage',
    'short': 'msg chgstat unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageChangeStat@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageChangeStat',
    'this_size': 0x14,        # 0xC head + WORD m_stat + DWORD + BOOLEAN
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

_BASE = dict(find=[1], rid=0x51507341, oid=0x7EA51B2C, lid=0x2A,
             stat=0x5D, value=0x12345678, modify=1, dwsz=0x12)

SETS = {
    # TRUE: m_targetId = localObjectID + stat/value/modify from wire
    'ok':    dict(_BASE),
    # every value different: staleness/width proof
    'ok-2':  dict(_BASE, rid=0x401, oid=-2, lid=0x12345678,
                  stat=0xFFFF, value=-5, modify=0xFF),
    # Find FALSE: return 0, this blob untouched (no INVALID_INDEX)
    'fail0': dict(_BASE, find=[0]),
    # BYTE 2 still != TRUE: same untouched path, second value set
    'fail2': dict(_BASE, find=[2]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x14)      # CMessageChangeStat
    msgbuf = blk_alloc(0x20)    # marshaled special message
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameRemoteObjectArray embedded @+0x375A
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    # UnmarshalMessage(BYTE* pData, DWORD dwSize), both by value
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    # marshaled payload at cnt=3 / 7 / 0xB / 0xD / 0x11 over 0x5A preseed
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, struct.pack('<I', inp['rid']))
    m.uc.mem_write(msgbuf + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(msgbuf + 0xB, struct.pack('<H', inp['stat']))
    m.uc.mem_write(msgbuf + 0xD, struct.pack('<i', inp['value']))
    m.uc.mem_write(msgbuf + 0x11, bytes([inp['modify']]))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', inp['dwsz']))

    # fail sets must not touch ANY message field: preseed garbage any
    # skipped (ok sets) or extra (fail sets) store would leave behind
    m.uc.mem_write(this + 4, struct.pack('<I', 0xDEAD0001))
    m.uc.mem_write(this + 0xC, b'\xee' * 6)   # m_stat..m_modify region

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
        cs = layout.our_offsets(pdb, 'CMessageChangeStat')
        assert msg['m_targetId'][0] == 4, 'm_targetId moved'
        assert cs['m_stat'][0] == 0xC, 'm_stat moved vs exe in_ECX[0xC]'
        assert cs['m_value'][0] == 0xE, 'm_value moved vs exe in_ECX[0xE]'
        assert cs['m_modify'][0] == 0x12, 'm_modify moved vs in_ECX[0x12]'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pair -- the semantic observable: which key the
    # message resolves to, and which stores each Find result produces
    # (lid + payload vs untouched blob)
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
