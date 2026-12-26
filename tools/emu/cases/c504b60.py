"""0x504B60 CMessageReputationChange::UnmarshalMessage -- differential emu case.

exe (Ghidra + capstone): NULL guard -> UtilAssert cold; cnt =
SPEC_MSG_HEADER_LENGTH (exe global 0x85E670 = 3); remotePlayerID =
DWORD [pData+3], remoteObjectID = DWORD [pData+7];
CGameRemoteObjectArray::Find(rPID, rOID, &localObjectID) on
&m_cRemoteObjectArray (embedded CInfGame +0x375A); Find failure skips
ONLY the m_targetId store (jne 0x504BC4 skips the mov [ebx+4], eax);
the m_deltaRep WORD store (mov word ptr [ebx+0xc], cx at 0x504BD3) and
the TRUE return (mov eax, 1 / ret 8 at 0x504BF3) are UNCONDITIONAL --
there is no FALSE path.  Run() never reads m_targetId, so the rep
change applies even when the sender sprite is gone.  cnt(0xD)==dwSize
assert cold.  Ours (src/CMessage.cpp:16588) originally had the
PlaySound-style early FALSE return -- fixed to the exe shape (fix
commit cites 0x504BBB/0x504BD3/0x504BF3); localObjectID is a local
(exe reuses arg1's stack home for it -- VC6 arg-home reuse; the stub
writes each side's own home so the m_targetId store compares, the home
pointer itself is masked).

Fixture (clone of the 0x503360 unmarshal case; class, symbol, SHORT
field, and fail semantics differ):
- stack args BYTE* pData / DWORD dwSize pushed by VALUE; dwSize=0xD
  (3+4+4+2; the final assert is cold).
- msgbuf preseeded 0x5A with payload at +3/+7/+0xB.
- Find stubbed at real addresses per side (exe 0x59B300 / ours map):
  rets scripted per set, through-pointer write of the scripted
  localObjectID into stack-arg slot 2, arg_masks zero the per-side
  &localObjectID home.
- fail sets (find=[0]/[2]) must CHANGE m_deltaRep, LEAVE m_targetId
  preseeded, and return TRUE -- the set verdicts pin the unconditional
  store + no-FALSE-path shape (this+4 preseeded 0xDEAD0001 must
  survive; this+0xC..0x10 preseeded 0xDEADBEEF must end in the
  marshaled SHORT only).
- exe inlines [baldur+0x1C54] / [game+0x375A]; ours-side inline_ok
  accessor stubs rets the same game / game+0x375A (c4f99c0 precedent).
- SPEC_MSG_HEADER_LENGTH live-read == 3 both sides; ours PDB layout
  asserts.
"""
import struct
from pathlib import Path

EXE_RUN = 0x504B60
EXE_G_BALDUR = 0x8CF6DC
EXE_CH_GAME = 0x1C54          # CBaldurChitin::m_pObjectGame (both sides)
EXE_RARR_REL = 0x375A         # CInfGame -> CGameRemoteObjectArray (both)
EXE_SPEC = 0x85E670           # exe SPEC_MSG_HEADER_LENGTH file-static

CASE = {
    'name': 'CMessageReputationChange::UnmarshalMessage',
    'short': 'msg repchange unmarshal',
    'exe': EXE_RUN,
    'ours': ('map', '?UnmarshalMessage@CMessageReputationChange@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageReputationChange',
    'this_size': 0x10,        # 0xC head + SHORT m_deltaRep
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

_BASE = dict(find=[1], rid=0x51507341, oid=0x7EA51B2C, rep=-30,
             lid=0x2A, dwsz=0xD)

SETS = {
    # TRUE: m_targetId = localObjectID, m_deltaRep = [pData+0xB]
    'ok':      dict(_BASE),
    # negative SHORT width proof: FFFB -- a wider read would clobber
    # the preseeded bytes past +0xE; second value set
    'ok-neg':  dict(_BASE, rid=0x401, oid=-2, rep=-5, lid=0x12345678),
    # positive second value set
    'ok-pos':  dict(_BASE, rep=100),
    # Find FALSE: m_deltaRep STILL written, m_targetId left preseeded,
    # STILL returns TRUE -- the exe's unconditional tail
    'fail0':   dict(_BASE, find=[0]),
    # BYTE 2 still != TRUE: same unconditional shape, second value set
    'fail2':   dict(_BASE, find=[2], rep=7),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    o = side == 'orig'
    this = blk_alloc(0x10)      # CMessageReputationChange
    msgbuf = blk_alloc(0x20)    # marshaled special message
    baldur = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)    # CGameRemoteObjectArray embedded @+0x375A
    pdcell = blk_alloc(4)       # pushed by value: holds msgbuf
    szcell = blk_alloc(4)       # pushed by value: holds dwSize

    # UnmarshalMessage(BYTE* pData, DWORD dwSize), both by value
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [('pData', pdcell, 4, 'val'), ('dwSize', szcell, 4, 'val')])

    # marshaled payload at cnt=3 / 7 / 0xB over the 0x5A seed
    m.uc.mem_write(msgbuf, b'\x5a' * 0x20)
    m.uc.mem_write(msgbuf + 3, struct.pack('<I', inp['rid']))
    m.uc.mem_write(msgbuf + 7, struct.pack('<i', inp['oid']))
    m.uc.mem_write(msgbuf + 0xB, struct.pack('<h', inp['rep']))
    m.uc.mem_write(pdcell, struct.pack('<I', msgbuf))
    m.uc.mem_write(szcell, struct.pack('<I', inp['dwsz']))

    # m_targetId @+4 must SURVIVE the fail sets (exe skips only that
    # store); m_deltaRep slot preseeded 0xDEADBEEF so the SHORT store
    # width is observable (a dword store would leave junk at +0xE)
    m.uc.mem_write(this + 4, struct.pack('<I', 0xDEAD0001))
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEADBEEF))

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
        rc = layout.our_offsets(pdb, 'CMessageReputationChange')
        assert msg['m_targetId'][0] == 4, 'm_targetId moved'
        assert rc['m_deltaRep'][0] == 0xC, 'm_deltaRep moved'

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # symmetric CHECKED pair -- the semantic observable: which key the
    # message resolves to, and which stores the rc gates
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
