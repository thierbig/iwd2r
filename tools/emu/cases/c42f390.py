"""0x42F390 CBaldurMessage::OnDemandCharacterSlot(INT, BYTE*, DWORD).

Server-side answer to a DEMAND_SLOT message: with the session open, read
the requested slot from the payload (past the 3-byte spec-message header),
ask CInfGame whether that slot holds a character, look up the sender's
name and forward everything to DemandCharacterSlotReply; with the session
closed, destroy the reply string and return FALSE touching nothing else.

Waivers:
1. Session guard -- exe inlines the byte test ([chitin+0x1032] at
   0x42f3b2-3c8, jne 0x42f3ef); ours calls the real one-liner
   ?GetSessionOpen@CNetwork@@QAEEXZ.  ours-only inline_ok stub scripted
   from the same planted byte (c42f100 waiver-2 doctrine); no mid-run
   flip exists in this function, so a default ret matches the plant.
2. GetObjectGame -- exe inlines the fold (mov ecx,[g_pBaldurChitin] /
   mov ecx,[ecx+0x1c54] at 0x42f3f8-3fe); ours calls the real
   ?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ.  ours-only
   inline_ok stub returning the planted game address, which the exe
   reads through the same chitin+0x1c54 plant.  ours' live m_pObjectGame
   offset is asserted == 0x1c54 (NO drift here, unlike m_cBaldurMessage).
3. CString default ctor -- exe inlines the afxEmptyString store (mov
   eax,[0x8c1758] / mov [esp+4],eax at 0x42f3a6-3ae); ours calls the
   real ??0CString@@QAE@XZ.  ours-only action stub seeding a planted
   empty buffer (c42f100 waiver-4 doctrine); ~CString inline_ok both
   sides (exe 0x42f3d6 closed tail / 0x42f45d open tail; ours dtors
   sSendTo on both paths).  No real MFC allocation runs on either side,
   so sSendTo's buffer never feeds an unmasked compare.
4. Baked constants -- the payload offset (exe reads HDR_LEN from
   [0x85e670] = 3 at 0x42f3f3 and forms [pMessage+3] at 0x42f405; ours
   reads its own CNetwork::SPEC_MSG_HEADER_LENGTH) and the invalid-slot
   sentinel (exe cmp eax,[0x851878] with INVALID_INDEX = 0xffffffff at
   0x42f417; ours cmps its own CGameObjectArray::INVALID_INDEX) are each
   image's own baked data.  The case runs both inline reads against one
   shared planted payload and the fully-masked-at-width bSendCharInfo /
   nCharacterSlot args of DemandCharacterSlotReply are the proof the
   two constants agree (slot 0x1234 passes through unchanged, the
   sentinel comparison flips bSendCharInfo in the slot-invalid set).
5. Dead high-word garbage -- the exe parks bSendCharInfo as a BYTE in
   the pMessage home slot (mov byte [esp+0x24],1 at 0x42f40d / mov byte
   [esp+0x20],0 at 0x42f41f, both mapping to esp0+0x1c) and pushes the
   reloaded DWORD at 0x42f43f, so the bSendCharInfo arg carries the
   caller's pointer bits above the byte; likewise the slot rides esi's
   low half (mov si at 0x42f405, push esi at 0x42f444) with the caller's
   upper bits.  Both args are masked at declared width (0xFFFF slot /
   0xFF bSendCharInfo; Task 165/216 CONCAT22 doctrine).  ours pushes
   clean sign/zero-extended dwords, which the same masks pass.
6. The REQUIRED flip -- GetCharacterSlot rets flip across the two open
   sets (0x40 vs -1 = INVALID_INDEX), flipping bSendCharInfo 1 -> 0 in
   DemandCharacterSlotReply's masked raw args; the per-set --verbose
   dumps of both raw arg sets are the proof.
7. Expected verdicts -- all three sets plain EQUAL: neither side writes
   image or heap state (the payload blob is read-only to both), every
   callee is recorded/absorbed symmetrically, and the BOOLEAN return
   (al) matches on both tails.
"""
import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BC = 0x8CF6DC              # g_pBaldurChitin
EXE_FOLD = 0x952                 # CChitin::cNetwork fold
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_MPOBJ = 0x1C54               # CBaldurChitin::m_pObjectGame fold
EXE_GCS = 0x5BD650               # CInfGame::GetCharacterSlot
EXE_GRPN = 0x7A7290              # CNetwork::GetRawPlayerName
EXE_DSR = 0x42F750               # CBaldurMessage::DemandCharacterSlotReply
EXE_DTOR = 0x7FCC1A              # CString::~CString

CASE = {
    'name': 'c42f390',
    'short': 'CBaldurMessage::OnDemandCharacterSlot',
    'exe': 0x42F390,
    'ours': ('map', '?OnDemandCharacterSlot@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: xor al/al + mov al,1 tails
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bc_orig': EXE_G_BC,
        'bc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin'
                             '@@QAEPAVCInfGame@@XZ'),
        'gcs_orig': EXE_GCS,
        'gcs_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'grpn_orig': EXE_GRPN,
        'grpn_ours': ('map', '?GetRawPlayerName@CNetwork'
                             '@@QAEXHAAVCString@@@Z'),
        'dsr_orig': EXE_DSR,
        'dsr_ours': ('map', '?DemandCharacterSlotReply@CBaldurMessage'
                            '@@QAEEAAVCString@@FE@Z'),
    },
}

# open = the planted session byte; gcs = GetCharacterSlot rets in call
# order (the flip lever, waiver 6).
W = dict(open=1, gcs=[0x40])
SETS = {
    'slot-valid':    dict(W),            # bSendCharInfo=1 -> DSR, TRUE
    'slot-invalid':  dict(W, gcs=[-1]),  # == INVALID_INDEX -> bsci=0, TRUE
    'session-closed': dict(W, open=0),   # top guard -> dtor + FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # ours-side offsets, read live (never literal): the exe offsets above
    # are listing literals; ours' must fold to the same guard byte and the
    # same m_pObjectGame slot (waiver 2 -- this one has NO drift).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel == EXE_FOLD
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert (layout.our_offsets(pdb, 'CBaldurChitin')
                ['m_pObjectGame'][0] == EXE_MPOBJ)

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)     # spans the guard byte and the game fold
    game = blk_alloc(0x100)        # CInfGame stand-in: GetCharacterSlot this
    pdata = blk_alloc(0x40)        # message payload: 3-byte header + SHORT
    sbuf = blk_alloc(8)            # ctor-action seed for ours' sSendTo
    b_from = blk_alloc(4)
    b_size = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nMsgFrom', b_from, 4, 'val'),
                 ('pMessage', pdata, 4, 'ref'),
                 ('dwSize', b_size, 4, 'val')])
    m.set_arg('nMsgFrom', 0, pack('<i', 5))
    m.set_arg('dwSize', 0, pack('<i', 7))

    m.uc.mem_write(sbuf, b'\x00' * 8)
    # one planted chitin object behind both g_pChitin and g_pBaldurChitin:
    # the exe reads the guard byte through g_pChitin (0x42f3b2) and the
    # game pointer through g_pBaldurChitin+0x1c54 (0x42f3f8-3fe)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['bc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_MPOBJ, pack('<I', game))
    # payload: SPEC_MSG_HEADER_LENGTH (3) zero header bytes, then the
    # requested slot as a SHORT -- the exe reads it at 0x42f405 through
    # its baked HDR_LEN, ours through its own constant (waiver 4)
    m.uc.mem_write(pdata, b'\x00' * 3 + pack('<H', 0x1234) + b'\x00' * 0x3b)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def ctor(mach, raw):           # default ctor: seed the planted buffer
        mach.uc.mem_write(raw[0], pack('<I', sbuf))
        return sbuf, None

    # absorbed CString mechanics (waiver 3)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        stub('CString::CString', addrs['cto_ours'], 'thiscall', 0, 0,
             action=ctor)
        # inlined exe session/game reads (waivers 1-2)
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, default={'ret': inp['open']}, inline_ok=True)
        stub('CBaldurChitin::GetObjectGame', addrs['gog_ours'], 'thiscall',
             0, 0, default={'ret': game}, inline_ok=True)

    # THE flip lever (waiver 6), recorded: ret vs INVALID_INDEX drives
    # bSendCharInfo on both sides
    stub('CInfGame::GetCharacterSlot', addrs['gcs_' + side], 'thiscall',
         1, 4, arg_masks=[0, None], rets=list(inp['gcs']))

    # recorded callees feeding DemandCharacterSlotReply
    stub('CNetwork::GetRawPlayerName', addrs['grpn_' + side], 'thiscall',
         2, 8, arg_masks=[0, None, 0], default={'ret': 0})
    # slot + bSendCharInfo masked at declared width (waiver 5); the flip
    # stays visible under the 0xFF mask
    stub('CBaldurMessage::DemandCharacterSlotReply', addrs['dsr_' + side],
         'thiscall', 3, 12, arg_masks=[None, 0, 0xFFFF, 0xFF],
         default={'ret': 1})
    return m
