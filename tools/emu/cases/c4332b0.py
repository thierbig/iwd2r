"""0x4332B0 CBaldurMessage::OnRequestClientSignal(INT, BYTE*, DWORD) -> BOOLEAN.

Server->client signal-request handler (ours src/CMessage.cpp:5317).
Reads SPEC_MSG_HEADER_LENGTH(=3) + 1 = signalType and +2 = the boolean
payload byte, stores `byte_8E7528 = data != 0`, fires
CScreenConnection::ReadyEndCredits() when signalType == SIGNAL_END_GAME
(54), then returns SendSignal(SIGNAL_SERVER(83), signalType).  Listing
0x4332b0..0x43330d (exe, all boundaries verified):

    eax = [0x85E670] SPEC_MSG_HEADER_LENGTH (global read, not folded)
    ecx = [esp+0x14] pMessage;  bl = pMessage[len+1];  dl = pMessage[len]
    cl = [0x84CFBC] SIGNAL_SERVER(83)
    setne al from bl;  mov [0x8E7528], al      <- byte_8E7528 = data != 0
    cmp dl, [0x84CFC2] SIGNAL_END_GAME(54)
    arg slots reused as SendSignal temps: [esp+0x14]=dl, [esp+8]=cl
    jne 0x4332f6 (skip credits)
      edx=[0x8CF6DC]; ecx=[edx+0x1C98]; call 0x605840 ReadyEndCredits
    push signalType; push SIGNAL_SERVER; call 0x4333C0 SendSignal;
    return its AL.  ret 0xC.

ours matches 1:1.  Comparison surface = call stream + two live lanes:

* image watch 'be' (1 byte): exe CInfGame::byte_8E7528 0x8E7528 vs ours
  ?byte_8E7528@CInfGame@@2EA -- pre-planted 0x33 both sides, the setne
  result (0 or 1) is the compared store; data flips 0 / 1 / 0x80 across
  sets prove the bool normalize;
* SendSignal stub (row 4's function, stubbed here) with per-set ret --
  its scripted return drives row 3's return lane; BYTE arg lanes
  compared at width 1 (0xFF masks) because the exe reuses the pMessage
  arg slot as the arg temp and the upper 3 bytes carry stale pointer
  bits;
* ReadyEndCredits stub records fire only in SIGNAL_END_GAME sets --
  endgame vs midgame flips the record presence (control-flow proof);
* SPEC len / SIGNAL_SERVER / SIGNAL_END_GAME asserted from real image
  bytes on both sides (exe 0x85E670/0x84CFBC/0x84CFC2; ours the same
  values via map statics ?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB,
  ?SIGNAL_SERVER@CBaldurMessage@@2EB, ?SIGNAL_END_GAME@CBaldurMessage@@2EB).

Expected verdicts: all EQUAL(state) -- the byte_8E7528 lane differs
from its pre-plant in every set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnRequestClientSignal',
    'short': 'handle signal request: byte_8E7528=data, credits on END_GAME',
    'exe': 0x4332B0,
    'ours': ('map', '?OnRequestClientSignal@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'be', 'orig': 0x8E7528,
               'ours': ('map', '?byte_8E7528@CInfGame@@2EA'), 'size': 1}],
    'extra': {
        'baldur_orig': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'rec_orig': 0x605840,   # exe CScreenConnection::ReadyEndCredits
        'rec_ours': ('map', '?ReadyEndCredits@CScreenConnection@@QAEXXZ'),
        'ss_orig': 0x4333C0,    # exe CBaldurMessage::SendSignal (row 4)
        'ss_ours': ('map', '?SendSignal@CBaldurMessage@@QAEEEE@Z'),
        'spec_orig': 0x85E670,  # CNetwork::SPEC_MSG_HEADER_LENGTH
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
        'ssv_orig': 0x84CFBC,   # SIGNAL_SERVER
        'ssv_ours': ('map', '?SIGNAL_SERVER@CBaldurMessage@@2EB'),
        'egc_orig': 0x84CFC2,   # SIGNAL_END_GAME
        'egc_ours': ('map', '?SIGNAL_END_GAME@CBaldurMessage@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a1 = blk_alloc(4)   # nMsgFrom (unused by both sides)
    a2 = blk_alloc(8)   # pMessage payload
    a3 = blk_alloc(4)   # dwSize (unused by both sides)
    pocket = blk_alloc(8)
    ec = blk_alloc(0x10)  # m_pEngineConnection receiver
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('a1', a1, 4, 'val'), ('a2', a2, 4, 'ref'),
                 ('a3', a3, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['nfrom']))
    m.set_arg('a3', 0, struct.pack('<I', 7))

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        assert m.uc.mem_read(addrs['spec_orig'], 4) == struct.pack('<i', 3)
        assert m.uc.mem_read(addrs['ssv_orig'], 1) == b'\x53'  # 83
        assert m.uc.mem_read(addrs['egc_orig'], 1) == b'\x36'  # 54
    else:
        assert m.uc.mem_read(addrs['spec_ours'], 4) == struct.pack('<i', 3)
        assert m.uc.mem_read(addrs['ssv_ours'], 1) == b'\x53'
        assert m.uc.mem_read(addrs['egc_ours'], 1) == b'\x36'
        import layout
        assert layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineConnection'][0] == 0x1C98

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', pocket))
    m.uc.mem_write(pocket + 0x1C98, struct.pack('<I', ec))
    # payload: 3-byte header junk, [3]=signalType, [4]=data byte
    m.uc.mem_write(a2, bytes([0x11, 0x22, 0x33, inp['sig'], inp['data'],
                              0x44]))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CScreenConnection::ReadyEndCredits', 'kind': 'code',
                'addr': a('rec'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::SendSignal', 'kind': 'code',
                'addr': a('ss'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, 0xFF, 0xFF],
                'default': {'ret': inp['ss']}})
    return m


SETS = {
    # END_GAME: credits stub fires; SendSignal ret drives TRUE/FALSE
    'endgame-true':  dict(nfrom=1, sig=54, data=1, ss=1),
    'endgame-false': dict(nfrom=1, sig=54, data=1, ss=0),
    # not END_GAME: no credits call; bool normalize lanes
    'midgame-true':  dict(nfrom=2, sig=52, data=1, ss=1),
    'data-0':        dict(nfrom=2, sig=52, data=0, ss=1),
    'data-80':       dict(nfrom=2, sig=52, data=0x80, ss=1),
}
