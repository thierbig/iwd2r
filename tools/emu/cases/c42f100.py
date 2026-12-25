"""0x42F100 CBaldurMessage::DemandCharacterSlot(SHORT, BOOLEAN, SHORT).

Demand-a-character flow: session guard, host/player name build, empty-name
op== gate, 2-byte payload into the static buffer, PLAYERCHAR/DEMAND_SLOT
send, then for host demands a bounded wait loop (PeekSpecificMessage) and
fetch -> OnDemandCharacterSlotReply -> free.

Waivers:
1. operator== -- exe calls the global MFC op== 0x7E7A54 (cdecl, caller
   cleans with `add esp,8` at 0x42f1bc); ours compiles the same compare
   to the compat helper ?CStringCompare@@YAHPBD0@Z (cdecl, no cleanup).
   Same stream name, same polarity both sides (exe test/jne 0x42f1bf-1c1:
   NONZERO proceeds, zero falls into the FALSE tail at 0x42f1c3), so the
   scripted ret IS the verdict (ret 0 = empty name -> FALSE, ret 1 =
   proceed); pointer args masked 0 (frame CString / literal).
2. GetSessionOpen / GetSessionHosting -- exe inlines the byte tests
   ([chitin+0x1032] at 0x42f12a (top guard), 0x42f2a7 (loop guard) and
   0x42f306 (post-loop recheck); [chitin+0x1033] at 0x42f14e); ours calls
   the real one-liners (ILT).  ours-only inline_ok stubs; GetSessionOpen
   uses a live-byte action reading the planted session byte on every
   call -- required for the session-drop set, where the byte is flipped
   inside the loop and the post-loop recheck must observe the flip;
   GetSessionHosting is scripted from the same planted byte (c42cff0
   doctrine).
3. GetHostPlayerName -- exe inlines it (m_nHostPlayer read at
   [chitin+0x10e0], empty-name branch = op=(LPCTSTR "")); ours calls the
   real ?GetHostPlayerName@CNetwork@@QAEXAAVCString@@@Z.  ours-only
   inline_ok stub writing nothing; planted m_nHostPlayer = -1 keeps the
   exe in the empty-name branch uniformly, so the exe's names-array
   op=(const CString&) arm is never reached and sSendTo only ever feeds
   masked args / the scripted op== compare.
4. CString mechanics -- op=(const CString&) (0x7fcd07 /
   ??4CString@@QAEAAV0@ABV0@@Z), op=(LPCTSTR) (0x7fcd57 /
   ??4CString@@QAEAAV0@PBD@Z) and ours' default ctor (??0CString@@QAE@XZ;
   the exe inlines its afxEmptyString store; the ctor action seeds a
   planted empty buffer so ours' inline m_pchData reads stay valid) are
   absorbed callable-action stubs; ~CString inline_ok both sides (exe
   dtors sSendTo at 0x42f1cf/0x42f314/0x42f36c; ours dtors sSendTo).
   No real MFC allocation runs on either side.
5. CreateBuffer -- inlined on both sides (exe cmp [0x8abe0c]/jb at
   0x42f1db-1ec; ours reads its own STATICBUFFERSIZE at
   src/CMessage.cpp:49).  dwSize = 2 < 0x4000 forces the STATIC arm in
   every set, so pMessage lands in each image's own static buffer: exe
   0x8D8FE4, ours the file-static STATICBUFFER (src/CMessage.cpp:55,
   PDB-resolved).  Raw buffer pointers differ per side -> SendSpecific-
   Message idx5 masked; the PAYLOAD (the stored SHORT, exe word store at
   0x42f221) is compared byte-wise through the image-watch lane.  The
   operator-new arm is therefore unexercised in every set (stubbed
   absorbed bump_new for safety only).  The free-skip test (exe
   cmp esi,0x8d8fe4 / je at 0x42f258-25e; ours DestroyBuffer at
   src/CMessage.cpp:64) runs as real code on both sides against each
   image's own static -- only the fetch path frees, waiver 6.
6. free spelling -- exe calls operator delete 0x7FC984 (cdecl, `add
   esp,4` at 0x42f365) on the fetched buffer; ours spells the same free
   delete[] (??_V@YAXPAX@Z) -- the DEVIATION already recorded in the
   evidence doc.  Recorded on BOTH sides under one stream name ('operator
   delete', per-side raw arity exe 1 / ours 2, pointer compared full
   width): skip-vs-free stays visible in the call stream.  The SPELLING
   difference is exactly what is not compared; only the fetched fblk is
   ever freed (the static-buffer arm skips on both sides).
7. HandleBlockingMessages -- exe calls 0x43C4A0 real with the receiver
   lea [g_pBaldurChitin+0x4888] (0x42f2b0-2bb, its inlined GetBaldur-
   Message); ours calls its own real body through out-of-line
   CBaldurChitin.cpp:2114 GetBaldurMessage -> &m_cBaldurMessage.  NOT
   compared and NOT equal: ours' live PDB puts m_cBaldurMessage at
   CBaldurChitin+0x48b0, +0x28 past the exe (the header comment
   `/* 4888 */` at CBaldurChitin.h:192 records the EXE offset; ours'
   class layout drifts by then).  Both sides are internally consistent
   (every access goes through the same compiled offset), ours' layout
   may not be changed in this task, and the receiver is a hidden-call
   arg -- so the offset divergence is invisible to the case and reported
   instead of forced.  Both sides' HBM are absorbed callable-action
   stubs (a real body would touch unrelated engine state).  In the
   session-drop set the action flips the planted session byte after its
   first call, which proves the post-loop recheck reads the LIVE byte on
   both sides (exe 0x42f306; ours re-calls GetSessionOpen()) -- without
   the flip both sides would run on to fetch/reply/TRUE and the stream
   would say nothing about the recheck.
8. Loop evidence -- PeekSpecificMessage recorded both sides, scripted
   rets [0, 1]: exactly one loop iteration, two Peek calls (exe's rotated
   form calls it pre-loop at 0x42f293 and at the loop tail 0x42f2f8; ours
   through its own site -- same count both sides).  SleepEx recorded
   (exe IAT 0x84733c stdcall; ours compat ?SleepEx@@YAIIH@Z cdecl;
   c42d070 spec).  The m_bDisplayStale store (exe dword [chitin+0x193a]=1
   at 0x42f2ca; ours' member, static_assert CChitin.h:302) lands in the
   planted chitin blob and is compared via final state.
9. FetchSpecificMessage -- recorded both sides, stub ret = the planted
   fblk (same address both sides) and the stub does NOT write *dwSize, so
   dwSize stays 2 through OnDemandCharacterSlotReply on both sides (exe
   reads the home slot at 0x42f34e; ours the same local).  OnDemandChar-
   acterSlotReply recorded with FULL raw-arg compare (receiver = this,
   slot, fblk, size 2) -- the strongest lane in the case.
10. Expected verdicts -- the two payload-store sets (host-demand-full,
    player-noloop) land EQUAL(state): the image-lane store offset differs
    per side, everything else (streams, state, ret) matches; the other
    four sets have no image write and land EQUAL (or EQUAL(state) from
    the chitin-blob stores).  Message constants (type/subtype/flags) are
    read from each image's own baked globals ([0x84cf9f]/[0x84cfa2]/
    [0x84cfa3]/[0x85e664]; ours' definitions match, 42D4E0 precedent) --
    no plant.
"""
import struct
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_G_BC = 0x8CF6DC              # g_pBaldurChitin
EXE_FOLD = 0x952                 # CChitin::cNetwork fold
EXE_NET_OPEN = 0x1032            # [chitin] cNetwork.m_bConnectionEstablished
EXE_NET_HOST = 0x1033            # [chitin] cNetwork.m_bIsHost
EXE_NAMES = 0x1088               # cNetwork fold: player-name array
EXE_HOSTNUM = 0x10E0             # cNetwork fold: m_nHostPlayer
EXE_STALE = 0x193A               # CChitin::m_bDisplayStale
EXE_STATICBUF = 0x8D8FE4         # exe's static buffer (image watch)
EXE_NEW = 0x7FC95B               # operator new
EXE_DEL = 0x7FC984               # operator delete
EXE_OPEQ = 0x7E7A54              # operator==(const CString&, LPCTSTR)
EXE_OPA_C = 0x7FCD07             # CString::operator=(const CString&)
EXE_OPA_P = 0x7FCD57             # CString::operator=(LPCTSTR)
EXE_DTOR = 0x7FCC1A              # CString::~CString
EXE_GPN = 0x7A7240               # CNetwork::GetPlayerName
EXE_PEEK = 0x7A81C0              # CNetwork::PeekSpecificMessage
EXE_FETCH = 0x7A8060             # CNetwork::FetchSpecificMessage
EXE_SSM = 0x7A84F0               # CNetwork::SendSpecificMessage
EXE_HBM = 0x43C4A0               # CBaldurMessage::HandleBlockingMessages
EXE_ODSR = 0x42FA60              # CBaldurMessage::OnDemandCharacterSlotReply
EXE_SLEEP_IAT = 0x84733C         # SleepEx IAT slot (stdcall callee-pops)

CASE = {
    'name': 'c42f100',
    'short': 'CBaldurMessage::DemandCharacterSlot',
    'exe': 0x42F100,
    'ours': ('map', '?DemandCharacterSlot@CBaldurMessage@@QAEEFEF@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x10,           # never dereferenced by either side
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: test/je tails + ret al both sides
    'extra': {
        'chitin_orig': EXE_G_CHITIN,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'bc_orig': EXE_G_BC,
        'bc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'del_orig': EXE_DEL,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'opeq_orig': EXE_OPEQ,
        'opeq_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'opa_orig': EXE_OPA_C,
        'opa_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'opap_orig': EXE_OPA_P,
        'opap_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctd_orig': EXE_DTOR,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ghost_ours': ('map', '?GetHostPlayerName@CNetwork'
                              '@@QAEXAAVCString@@@Z'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gpn_orig': EXE_GPN,
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'peek_orig': EXE_PEEK,
        'peek_ours': ('map', '?PeekSpecificMessage@CNetwork'
                             '@@QAEEABVCString@@EE@Z'),
        'fetch_orig': EXE_FETCH,
        'fetch_ours': ('map', '?FetchSpecificMessage@CNetwork'
                              '@@QAEPAEABVCString@@EEAAI@Z'),
        'ssm_orig': EXE_SSM,
        'ssm_ours': ('map', '?SendSpecificMessage@CNetwork'
                            '@@QAEEABVCString@@IEEPAXI@Z'),
        'hbm_orig': EXE_HBM,
        'hbm_ours': ('map', '?HandleBlockingMessages@CBaldurMessage'
                            '@@QAEXXZ'),
        'odsr_orig': EXE_ODSR,
        'odsr_ours': ('map', '?OnDemandCharacterSlotReply@CBaldurMessage'
                             '@@QAEEHPAEI@Z'),
        'sleep_orig': EXE_SLEEP_IAT,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
    },
    # the stored payload SHORT, byte-compared across the two images'
    # static buffers (waiver 5)
    'image': [{'name': 'staticbuf', 'orig': EXE_STATICBUF,
               'ours': ('sym', 'STATICBUFFER', 'CMessage'), 'size': 2}],
}

# open/host = planted session bytes; frm = bDemandFromHost; opeq = the
# empty-name gate verdict (ret 0 = empty -> FALSE, waiver 1); peek =
# PeekSpecificMessage rets in call order (one loop iteration, waiver 8);
# flip = flip the session byte inside the loop body (waiver 7).
W = dict(open=1, host=0, frm=1, opeq=[1], peek=[0, 1], flip=0)
SETS = {
    'host-demand-full': dict(W),            # loop, fetch, reply, free, TRUE
    'player-noloop':    dict(W, frm=0),     # GetPlayerName arm, no loop
    'host-self':        dict(W, host=1),    # GetSessionHosting==TRUE -> FALSE
    'session-closed':   dict(W, open=0),    # top guard -> FALSE, no calls
    'empty-name':       dict(W, opeq=[0]),  # op== zero -> FALSE after gate
    'session-drop':     dict(W, flip=1),    # loop then open flips -> FALSE
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # ours-side offsets, read live (never literal): the exe offsets above
    # are listing literals; ours' must fold to the same guard bytes,
    # host-number slot, display-stale flag and embedded message handler.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net_rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net_rel == EXE_FOLD
        assert net_rel + net['m_bConnectionEstablished'][0] == EXE_NET_OPEN
        assert net_rel + net['m_bIsHost'][0] == EXE_NET_HOST
        assert net_rel + net['m_nHostPlayer'][0] == EXE_HOSTNUM
        assert (layout.our_offsets(pdb, 'CChitin')
                ['m_bDisplayStale'][0] == EXE_STALE)
        # NOT the exe's 0x4888 (see waiver 7): ours' CBaldurChitin layout
        # drifts +0x28 at this member; recorded, not forced
        assert (layout.our_offsets(pdb, 'CBaldurChitin')
                ['m_cBaldurMessage'][0] == 0x48b0)

    # deterministic blobs, identical addresses both sides
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)     # spans guard/host/hostnum/stale bytes
    fblk = blk_alloc(0x40)         # "fetched" buffer: stub ret + freed ptr
    sbuf = blk_alloc(8)            # ctor-action seed for ours' sSendTo
    b_slot = blk_alloc(4)
    b_from = blk_alloc(4)
    b_pl = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nCharacterSlot', b_slot, 4, 'val'),
                 ('bDemandFromHost', b_from, 4, 'val'),
                 ('nPlayerSlot', b_pl, 4, 'val')])
    m.set_arg('nCharacterSlot', 0, pack('<i', 0x1234))
    m.set_arg('bDemandFromHost', 0, pack('<i', inp['frm']))
    m.set_arg('nPlayerSlot', 0, pack('<i', 2))

    m.uc.mem_write(sbuf, b'\x00' * 8)
    # one planted chitin object behind both g_pChitin and g_pBaldurChitin:
    # the exe views the guards/hostnum/stale bytes through g_pChitin and
    # the message handler through g_pBaldurChitin+0x4888 (c42d310 form)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['bc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + EXE_NET_OPEN, bytes([inp['open']]))
    m.uc.mem_write(chitin + EXE_NET_HOST, bytes([inp['host']]))
    m.uc.mem_write(chitin + EXE_HOSTNUM, pack('<i', -1))
    m.uc.mem_write(chitin + EXE_NAMES, b'\x00' * 0x20)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def opa_c(mach, raw):          # op=(const CString&): share src buffer
        src = int.from_bytes(mach.uc.mem_read(raw[1], 4), 'little')
        mach.uc.mem_write(raw[0], pack('<I', src))
        return src, None

    def opa_p(mach, raw):          # op=(LPCTSTR): point at the literal
        mach.uc.mem_write(raw[0], pack('<I', raw[1]))
        return raw[1], None

    def ctor(mach, raw):           # default ctor: seed the planted buffer
        mach.uc.mem_write(raw[0], pack('<I', sbuf))
        return sbuf, None

    def hbm_act(mach, raw):        # absorbed HBM; flip on first call
        if inp['flip'] and not hbm_act.fired:
            hbm_act.fired = True
            mach.uc.mem_write(chitin + EXE_NET_OPEN, bytes([0]))
        return 0, None
    hbm_act.fired = False

    def gso_act(mach, raw):        # GetSessionOpen: read the LIVE byte
        return mach.uc.mem_read(chitin + EXE_NET_OPEN, 1)[0], None

    # absorbed CString mechanics (waiver 4)
    stub('CString::operator=', addrs['opa_' + side], 'thiscall', 1, 4,
         action=opa_c)
    stub('CString::operator=(LPCTSTR)', addrs['opap_' + side], 'thiscall',
         1, 4, action=opa_p)
    stub('CString::~CString', addrs['ctd_' + side], 'thiscall', 0, 0,
         arg_masks=[0], default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        stub('CString::CString', addrs['cto_ours'], 'thiscall', 0, 0,
             action=ctor)
        stub('CNetwork::GetHostPlayerName', addrs['ghost_ours'], 'thiscall',
             1, 4, default={'ret': 0}, inline_ok=True)
        # live-byte session reads (waiver 2): exe runs these inline
        stub('CNetwork::GetSessionOpen', addrs['gso_ours'], 'thiscall',
             0, 0, action=gso_act, inline_ok=True)
        stub('CNetwork::GetSessionHosting', addrs['gsh_ours'], 'thiscall',
             0, 0, default={'ret': inp['host']}, inline_ok=True)

    # THE empty-name gate (waiver 1), recorded: ret IS the verdict.
    stub('CString::operator==', addrs['opeq_' + side], 'cdecl', 2, 0,
         arg_masks=[0, 0], rets=list(inp['opeq']))

    # allocator: the static arm is forced (dwSize = 2 < 0x4000), so the
    # new arm never runs; stubbed absorbed for safety only (waiver 5)
    stub('operator new', addrs['new_' + side], 'cdecl', 1, 0,
         action='bump_new')

    # free recorded both sides (waiver 6): skip-vs-free stays visible;
    # exe 1 raw arg / ours 2 (compat delete[]), pointer compared.
    stub('operator delete', addrs['del_' + side], 'cdecl',
         1 if side == 'orig' else 2, 0,
         arg_masks=[None] if side == 'orig' else [None, 0],
         default={'ret': 0}, inline_ok=True)

    # network callees, recorded
    stub('CNetwork::GetPlayerName', addrs['gpn_' + side], 'thiscall', 2, 8,
         arg_masks=[0, None, 0], default={'ret': 0})
    stub('CNetwork::PeekSpecificMessage', addrs['peek_' + side],
         'thiscall', 3, 12, arg_masks=[0, 0, None, None],
         rets=list(inp['peek']))
    stub('CNetwork::SendSpecificMessage', addrs['ssm_' + side],
         'thiscall', 6, 24, arg_masks=[0, 0, None, None, None, 0, None],
         default={'ret': 0})
    stub('CNetwork::FetchSpecificMessage', addrs['fetch_' + side],
         'thiscall', 4, 16, arg_masks=[0, 0, None, None, 0],
         default={'ret': fblk})
    stub('CBaldurMessage::OnDemandCharacterSlotReply', addrs['odsr_' + side],
         'thiscall', 3, 12, arg_masks=[None, None, None, None],
         default={'ret': 0})
    stub('CBaldurMessage::HandleBlockingMessages', addrs['hbm_' + side],
         'thiscall', 0, 0, action=hbm_act)

    # SleepEx: exe calls through IAT slot 0x84733c (stdcall callee-pops);
    # ours lands on the compat wrapper ?SleepEx@@YAIIH@Z (cdecl
    # caller-pops).  Args compared both sides; c42d070 spec (waiver 8).
    m.add_stub({'name': 'SleepEx',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['sleep_' + side], 'conv': 'cdecl', 'nargs': 2,
                'pop': 8 if side == 'orig' else 0, 'default': {'ret': 0}})
    return m
