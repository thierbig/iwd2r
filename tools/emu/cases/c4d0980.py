"""0x4D0980 CGameSpy::sub_4D0980 -- differential emu case (master.gamespy.com
resolver).  exe 0x4d0980 / ours CGameSpy::sub_4D0980, thiscall, this=CGameSpy
(0x2C bytes), ret = m_bWSAStarted (exe 0x4d0aee mov bl,[esi] -> 0x4d0b0c
mov al,bl; start-fail arm exits xor al,al at 0x4d0a18).

Flow (exe listing, verified): EnterCriticalSection(g_pChitin+0x952+0xF6A)
(0x4d09cf push; our CRITICAL_SECTION compat keeps the same RTL footprint
at chitin+0x18BC both sides); if !m_bWSAStarted -> WSAStartup(2,&wsaData)
(0x4d09e2) then reads wVersion FROM THE WSADATA STRUCT (cmp word [esp+0x10],2
at 0x4d09e8) -> != 2: WSACleanup + m_bWSAStarted=0 + early ret (NO LeaveCS --
exe 0x4d0a03 skips it, documented #design-flaw in src/CGameSpy.cpp; CS stubs
are inline_ok so the divergent LeaveCS count is excluded, the member/return
state still compares); else GetWnd (real both sides: exe 0x78fde0 lea
eax,[ecx+0x78], ours CChitin::GetWnd #guess returns &cWnd) -> hWnd=[wnd+0x1C]
(exe CWnd::m_hWnd 0x1C, ours layout) -> WSAAsyncGetHostByName(hWnd,0x402,
&sLocation,&hostBuffer,0x400) (0x4d0a60; exe pushes 7 stack slots -- the 5
API args plus ebx/ebp scratch -- while the callee pops 20, and its frame
arithmetic compensates the +8 drift: hostBuffer lea [esp+0x1ac] pre-call ==
[esp+0x1a8] post-call, pHostent [esp+0x14] post == the [esp+0xc] entry init,
so the stub is registered nargs=7/pop=20 on the exe side); m_bHostResolved=0;
hTask==0 -> WSACleanup (0x4d0a73); else poll loop SleepEx(300,FALSE) x10
(0x4d0a83, break on [esi+0x26]); timeout -> WSACancelAsyncRequest(hTask) +
m_bWSAStarted=0 + WSACleanup; resolved -> pHostent=hostBuffer; common tail
LeaveCS + CString dtor + ret m_bWSAStarted; m_nMasterAddress (this+6) =
*(*(*(pHostent+0xC))) (0x4d0ac8-0x4d0acf) when m_bWSAStarted==1.

winsock stubs: exe hooks the real IAT slots (pefile-confirmed 0x847564
WSAStartup / 0x847558 WSACleanup / 0x847560 WSAAsyncGetHostByName /
0x84755c WSACancelAsyncRequest / 0x8472cc EnterCriticalSection /
0x8472c8 LeaveCriticalSection / 0x84733c SleepEx); ours dispatches the
same APIs through the image global g_gameSpySockets (platform/
win32_stubs.cpp) -- the case plants a 0x28-byte per-side table at a
lane-aligned address with self-pointing entries and hooks the called
slots (tbl+0 WSAStartup, tbl+4 WSACleanup, tbl+0x20 gethost, tbl+0x24
cancel) as code stubs.  The gethost stub plants the hostent head
(h_name/h_aliases NULL, h_addrtype 2, h_length 4, h_addr_list -> one
entry -> 0x0A000001) through the buf stack slot so both parsers read
identical bytes; name/buf pointers and the exe's scratch args 6/7 are
masked (per-side frames/garbage), hWnd/0x402/0x400 compare.

CString traffic is stubbed inline_ok per the c432c50 mask doctrine (exe
CString::operator=(LPCTSTR) 0x7fcd57 + dtor 0x7fcc1a; ours ctor
??0CString@@QAE@PBD@Z + dtor): MFC CStringData vs std::string blob
writes would diverge in the heap lane and the name content is masked at
the gethost call anyway.  CS enter/leave + Sleep stubs are inline_ok
(exe SleepEx 2-arg stdcall vs ours platform::Sleep -> kernel32!Sleep
1-arg); the resolved set flips this->m_bHostResolved=1 on the 1st sleep
call of BOTH sides (flips fire on inline_ok stubs) to break the poll
loop and reach the parse.

Not driven: only the pHostent-NULL arm (exe 0x4d0ad4) -- pHostent is
only written in the resolved arm, which always sets it non-NULL and
leaves m_bWSAStarted at 1, so the arm is dead code.

Second read (Task 259): the whole listing (0x4D0980..0x4D0B1E) against
src/CGameSpy.cpp:129, same -- CString "master.gamespy.com" (0x8AB880),
EnterCS(g_pChitin+0x18BC), [esi]==0 gate, WSAStartup(2, &data) with the
return value unused, WORD [data]==2 test, cleanup + [esi]=0 + return 0
WITHOUT LeaveCS (ours leaves it: NOTE #design-flaw, deliberate), GetWnd
(0x78FDE0; hWnd = [wnd+0x1C] or 0), WSAAsyncGetHostByName(hWnd, 0x402,
name, buf, 0x400), [esi+0x26]=0, hTask==0 -> [esi]=0 + WSACleanup, else
do { ++bl; SleepEx(300,FALSE) } while (![esi+0x26] && bl < 10) (unsigned
jb), unresolved -> WSACancelAsyncRequest(hTask) + [esi]=0 + WSACleanup,
resolved -> pHostent = buf, [esi]==1: [esi+6] = *(*(*(pHostent+0xC))),
LeaveCS, dtor, al = [esi].  Six new sets: started-resolved /
started-timeout (entry state m_bWSAStarted = 1: no WSAStartup call, the
gate at 0x4D09D9 is taken; 1 and 10 sleeps), resolved-tenth (flag raised
on the tenth sleep: loop ends resolved with 10 sleeps and no cancel),
start-ret-nonzero (WSAStartup returns 0xFFFFFFFF, ignored), task-neg
(handle 0xFFFFFFFF is nonzero: 3 sleeps then resolved), addr-first-of-two
(h_addr_list = [0x0A000001, 0x0B0B0B0B, NULL] -> +6 = 0x0A000001, the
first entry).  Sleep calls per side, read from the verbose log:
timeout 10/10, resolved 1/1.
"""

CASE = {
    'name': 'CGameSpy::sub_4D0980',
    'short': 'GameSpyResolve',
    'exe': 0x4D0980,
    'ours': 'CGameSpy::sub_4D0980',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': ('m_bWSAStarted', 'm_nMasterAddress', 'm_bHostResolved'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gspy_ours': ('map', '?g_gameSpySockets@?A0xb8fa35dc@@3PBUIWD2R_GameSpySockets@@B'),
        'k32_enter_ours': ('import', 'kernel32.dll!EnterCriticalSection'),
        'k32_leave_ours': ('import', 'kernel32.dll!LeaveCriticalSection'),
        'k32_sleep_ours': ('import', 'kernel32.dll!Sleep'),
        'csctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'csenter_int_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'csleave_int_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'sleep_int_ours': ('map', '?Sleep@@YAXI@Z'),
        # exe IAT slots (pefile-confirmed) + exe CString helper entries
        'wsa_startup_orig': 0x847564,
        'wsa_cleanup_orig': 0x847558,
        'gethost_orig': 0x847560,
        'cancel_orig': 0x84755C,
        'cs_enter_orig': 0x8472CC,
        'cs_leave_orig': 0x8472C8,
        'sleepex_orig': 0x84733C,
        'cstr_op_eq_orig': 0x7FCD57,
        'cstr_dtor_orig': 0x7FCC1A,
    },
}

_TBL_SLOTS = (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24)


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, SENT, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    cs = blk_alloc(0x40)
    tbl = blk_alloc(0x28)
    b_list = blk_alloc(0x10)
    b_addr = blk_alloc(0x10)
    b_addr2 = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # g_pChitin -> chitin fixture both sides.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))

    # CNetwork CRITICAL_SECTION at chitin+0x952+0xF6A on both sides (ours:
    # live offsets from the PDB).  The compat CRITICAL_SECTION's impl points
    # at a scratch block; the real recursive_mutex::lock runs and parks its
    # kernel traffic on the stubbed kernel32!Enter/LeaveCriticalSection IAT.
    if side == 'orig':
        cn_off, f6a_off, cwnd_off, hwnd_off = 0x952, 0xF6A, 0x78, 0x1C
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cn_off = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        f6a_off = layout.our_offsets(pdb, 'CNetwork')['field_F6A'][0]
        cwnd_off = layout.our_offsets(pdb, 'CChitin')['cWnd'][0]
        hwnd_off = layout.our_offsets(pdb, 'CWnd')['m_hWnd'][0]
    cs_addr = chitin + cn_off + f6a_off
    m.uc.mem_write(cs_addr, p('<I', cs))
    if not inp.get('nohwnd'):
        m.uc.mem_write(chitin + cwnd_off + hwnd_off, p('<I', 0x00C00001))  # lint: ok fake HWND value, not an address

    # hostent fixture: h_addr_list -> [b_addr, NULL], b_addr -> 0x0A000001.
    m.uc.mem_write(b_addr, p('<I', 0x0A000001))
    m.uc.mem_write(b_list, p('<II', b_addr, 0))
    second = inp.get('second')
    if second:
        # two-entry h_addr_list: the code must take the FIRST entry
        m.uc.mem_write(b_addr, p('<I', inp.get('addr', 0x0A000001)))  # lint: ok fake IP values, not addresses
        m.uc.mem_write(b_list, p('<III', b_addr, b_addr2, 0))
        m.uc.mem_write(b_addr2, p('<I', second))

    if side == 'ours':
        # Plant the winsock dispatch table (all slots self-point; called
        # slots are additionally hooked as code stubs below).
        m.uc.mem_write(addrs['gspy_ours'], p('<I', tbl))
        for k in _TBL_SLOTS:
            m.uc.mem_write(tbl + k, p('<I', tbl + k))

    resolved_off = ctx['off'][side]['m_bHostResolved']
    flip = [{'nth': int(inp['flip']), 'addr': this + resolved_off, 'val': 1}] if inp.get('flip') else []
    if inp.get('started'):
        # entry state m_bWSAStarted == TRUE: the WSAStartup arm is skipped
        started_off = 0 if side == 'orig' else ctx['off'][side]['m_bWSAStarted']
        m.uc.mem_write(this + started_off, b'\x01')
    # rets_writes values are (val, nbytes) at stride 4*j from the slot base —
    # hostent: +0 h_name, +4 h_aliases, +8 dword 0x00040002 (type 2, len 4),
    # +12 h_addr_list = b_list.
    hw = [] if inp.get('hnull') else [[(3, [(0, 4), (0, 4), (0x00040002, 4), (b_list, 4)])]]
    sw = [] if inp.get('wsafail') else [[(1, [(2, 2)])]]
    sret = [inp.get('wsaret', 0)]      # WSAStartup return (the code ignores it)
    task = int(str(inp.get('task', 0x00C0FF01)), 0)  # lint: ok fake task handle, not an address

    if side == 'orig':
        m.add_stub({'name': 'wsa_startup', 'kind': 'iat',
                    'addr': addrs['wsa_startup_orig'], 'conv': 'stdcall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, 0],
                    'rets': sret, 'rets_writes': sw})
        m.add_stub({'name': 'wsa_cleanup', 'kind': 'iat',
                    'addr': addrs['wsa_cleanup_orig'], 'conv': 'stdcall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'wsa_gethost', 'kind': 'iat',
                    'addr': addrs['gethost_orig'], 'conv': 'stdcall',
                    # exe pushes 7 slots (5 API args + ebx/ebp scratch),
                    # callee pops 20 -- frame math compensates the drift.
                    'nargs': 7, 'pop': 20,
                    'arg_masks': [None, None, 0, 0, None, 0, 0],
                    'rets': [0] if inp.get('hnull') else [task],
                    'rets_writes': hw})
        m.add_stub({'name': 'wsa_cancel', 'kind': 'iat',
                    'addr': addrs['cancel_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
        m.add_stub({'name': 'cs_enter', 'kind': 'iat',
                    'addr': addrs['cs_enter_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'cs_leave', 'kind': 'iat',
                    'addr': addrs['cs_leave_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'sleep', 'kind': 'iat',
                    'addr': addrs['sleepex_orig'], 'conv': 'stdcall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                    'inline_ok': True, 'flips': flip})
        m.add_stub({'name': 'cstr_op_eq', 'kind': 'code',
                    'addr': addrs['cstr_op_eq_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'cstr_dtor', 'kind': 'code',
                    'addr': addrs['cstr_dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'wsa_startup', 'kind': 'code',
                    'addr': tbl + 0x00, 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [None, 0],
                    'rets': sret, 'rets_writes': sw})
        m.add_stub({'name': 'wsa_cleanup', 'kind': 'code',
                    'addr': tbl + 0x04, 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'wsa_cancel', 'kind': 'code',
                    'addr': tbl + 0x24, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
        # ours statically links the CS/Sleep wrappers
        # (iwd2r_platform threads.obj / clock.obj) — the kernel32 IAT slots
        # are never the call site, so hook the internal functions by map
        # symbol instead.
        # ours' table call pushes 5 real args; the exe's VC6 frame adds two
        # masked scratch slots (ebx/ebp) — record the same 7-slot shape so
        # the call lanes align (slots 5/6 masked to 0 on both sides).
        m.add_stub({'name': 'wsa_gethost', 'kind': 'code',
                    'addr': tbl + 0x20, 'conv': 'cdecl',
                    'nargs': 7, 'pop': 0,
                    'arg_masks': [None, None, 0, 0, None, 0, 0],
                    'rets': [0] if inp.get('hnull') else [task],
                    'rets_writes': hw})
        m.add_stub({'name': 'cs_enter', 'kind': 'code',
                    'addr': addrs['csenter_int_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'cs_leave', 'kind': 'code',
                    'addr': addrs['csleave_int_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'sleep', 'kind': 'code',
                    'addr': addrs['sleep_int_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True, 'flips': flip})
        # ours calls the compat CString ctor as a real call where the exe
        # inlines it — one-sided inline_ok keeps it out of the call compare.
        m.add_stub({'name': 'cstr_ctor', 'kind': 'code',
                    'addr': addrs['csctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'cstr_dtor', 'kind': 'code',
                    'addr': addrs['csdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    'start-fail': {'wsafail': True},
    'task-null': {'hnull': True},
    'timeout': {},
    'resolved': {'flip': 1},
    'wnd-null': {'nohwnd': True},
    # --- second read (Task 259) ---
    # entry state m_bWSAStarted = 1: no WSAStartup call, resolved on the
    # first sleep
    'started-resolved': {'flip': 1, 'started': 1},
    # entry state 1, never resolved: cancel, flag cleared, ret 0
    'started-timeout': {'started': 1},
    # resolved flag raised on the TENTH sleep (last try): loop exits resolved
    'resolved-tenth': {'flip': 10},
    # WSAStartup returns nonzero (ignored by the code), version ok
    'start-ret-nonzero': {'flip': 1, 'wsaret': 0xFFFFFFFF},
    # task handle with the sign bit set is nonzero -> poll loop
    'task-neg': {'flip': 3, 'task': '0xFFFFFFFF'},
    # h_addr_list with two entries: the first one is kept
    'addr-first-of-two': {'flip': 1, 'second': 0x0B0B0B0B},
}
