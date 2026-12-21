"""0x7A6895 EnumSessionsCallback -- differential emu case.

__stdcall (CALLBACK) free function, DPENUMSESSIONSCALLBACK2 shape:
BOOL(const DPENUMSESSION_DESC* lpSessionDesc, DWORD dwTimeout,
LPVOID lpContext, BOOL* lpbDone), ret 0x10.  Evidence
docs/evidence/7A6895.md / ours src/CNetwork.cpp:1734.

Carve-out (entry address): the surveyed row address 0x7A6895 is the
MAIN CONTINUATION, not the entry -- Ghidra splits the body into the
entry chunk 0x7A6840 (SEH frame setup: push -1 / handler / fs:[0]
chain, sub esp,0x14, the inlined default CString ctor, the lpContext
bit-0 cancel arm) and this continuation.  The continuation's frame
math only makes sense with that prologue below it (its frame-local
CString overlaps the return-address slot without it), so the case
drives the WHOLE function from the real entry 0x7A6840; 0x7A6895 and
everything after it runs in every non-cancel set.  The SEH prologue
runs live: fs:[0] install/restore through the emu's GDT-mapped TIB
(machine.py maps a TIB with the 0xFFFFFFFF chain end); the handler
slot 0x845438 is never invoked because no set faults.

Body driven: op=(LPCSTR) assigns desc+0x30 (lpszSessionName of the
desc_st prefix -- ours dpenumsession_desc_st puts it at +0x30 like the
exe; a +0x1C reader would pick up the planted DECOY pointer inside
guidApplication) into the frame-local CString; dwFlags bit 10
(DPSESSION_PASSWORDREQUIRED 0x400) -> flag byte; 16-byte instance GUID
from desc+8; then g_pChitin->cNetwork (chitin+0x952): when
m_nTotalSessions (+0x126) < CNETWORK_MAX_SESSIONS (0x40) the name goes
into m_psSessionName[count] (+0x12a) via CString::operator=(const
CString&), the GUID into m_pSessionGuid[count] (+0x22a), the flag into
m_pbSessionPasswordRequired[count] (+0x62a), count++; full list skips
the append; both paths return TRUE.

Stub plan: both CString assigns are 'assign_ecx' action stubs (the
refcount dance reduces to a 4-byte store; machine.py assign_ecx).
op=(LPCSTR) deref=False stores the char* into the frame local
(EXE-side call 0x7FCD57; ours' compat CString operator=(LPCSTR)
inline_ok=True so an inlined ours call stream does not mismatch --
if ours calls it out of line the stub still runs and writes ours'
local, keeping the frame local equal for the pair-assign).
op=(const CString&) deref=True (exe 0x7FCD07 / ours
??4CString@@QAEAAV0@ABV0@@Z) copies *(&local) into the planted
m_psSessionName[count] slot -- ours inlines that assign so the stub
is inline_ok there and the comparison rides on the recorded write
lanes / final state of the slot (same address both sides, offsets
asserted equal).  CString_Destruct (0x7FCC1A) plain ret, exe-side inline_ok.
dwTimeout/lpbDone never read.

Sets: append to slot 0, append to slot 1 (count indexing), full 0x40
list (skip append, still TRUE), password flag 0x400 -> byte 1, cancel
(lpContext bit 0 -> early FALSE through the entry chunk's dtor arm).
Expected EQUAL(state) on every set.
"""

from struct import pack
from pathlib import Path

EXE_G_CHITIN = 0x8CF6D8
EXE_NET = 0x952
EXE_COUNT = 0x126
EXE_NAMES = 0x12A
EXE_GUIDS = 0x22A
EXE_PWFLAGS = 0x62A

CASE = {
    'name': 'EnumSessionsCallback',
    'short': 'c7a6895',
    'exe': 0x7A6840,
    'ours': ('map', '?EnumSessionsCallback@@YGHPBUdpenumsession_desc_st@@'
                    'IPAXPAH@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gpchitin_orig': EXE_G_CHITIN,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'opstr_orig': 0x7FCD57,
        'opstr_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'oppair_orig': 0x7FCD07,
        'oppair_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'destruct_orig': 0x7FCC1A,
        'destruct_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

_OFFS = {}

_SETS_BASE = {
    'name': 'ASCENSION',
    'pw': 0,          # desc->dwFlags bit 10
    'count': 0,       # m_nTotalSessions preset
    'ctx': 0,         # lpContext arg value; bit 0 = cancel arm
}

SETS = {
    'append': dict(_SETS_BASE),
    'slot1':  dict(_SETS_BASE, count=1),
    'full':   dict(_SETS_BASE, count=0x40),
    'pw':     dict(_SETS_BASE, pw=0x400),
    'cancel': dict(_SETS_BASE, ctx=1),
}


def _offs(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        net = layout.our_offsets(pdb, 'CNetwork')
        off = {
            'net': layout.nested_offset(pdb, 'CChitin', ('cNetwork',)),
            'count': net['m_nTotalSessions'][0],
            'names': net['m_psSessionName'][0],
            'guids': net['m_pSessionGuid'][0],
            'pwf': net['m_pbSessionPasswordRequired'][0],
        }
    else:
        off = dict(net=EXE_NET, count=EXE_COUNT, names=EXE_NAMES,
                   guids=EXE_GUIDS, pwf=EXE_PWFLAGS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _offs(side, pe)
    assert off['names'] + 0x100 == off['guids']
    assert off['guids'] + 0x400 == off['pwf']

    desc = blk_alloc(0x40)
    tout = blk_alloc(4)
    lpctx = blk_alloc(4)
    pbdone = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'stdcall', 0, 0,
                [('lpSessionDesc', desc, 0x40, 'ref'),
                 ('dwTimeout', tout, 4, 'val'),
                 ('lpContext', lpctx, 4, 'val'),
                 ('lpbDone', pbdone, 4, 'ref')])
    m.uc.mem_write(tout, pack('<I', 0x4000))
    m.uc.mem_write(lpctx, pack('<I', inp['ctx']))
    m.uc.mem_write(pbdone, pack('<I', 0))

    # desc: dwSize, dwFlags, guidInstance(16), guidApplication(16),
    # dwMaxPlayers, dwCurrentPlayers, lpszSessionName at +0x30.
    # DECOY pointer inside guidApplication: a reader of the real
    # DPSESSIONDESC2A name slot (+0x1C) picks it up instead of SRC.
    src = blk_alloc(0x20)
    txt = inp['name'].encode() + b'\0'
    m.uc.mem_write(src + 12, txt)          # CStringData header = 12 bytes
    decoy = blk_alloc(0x20)
    m.uc.mem_write(decoy + 12, b'DECOY\0')
    m.uc.mem_write(desc + 0, pack('<I', 0x38))
    m.uc.mem_write(desc + 4, pack('<I', inp['pw'] | 0x1))
    m.uc.mem_write(desc + 8,
                   bytes(range(0x40, 0x50)))          # instance GUID
    m.uc.mem_write(desc + 0x18, bytes(range(0x50, 0x60)))  # app GUID
    m.uc.mem_write(desc + 0x1C, pack('<I', decoy + 12))    # DECOY
    m.uc.mem_write(desc + 0x28, pack('<2I', 8, 4))
    m.uc.mem_write(desc + 0x30, pack('<I', src + 12))

    # g_pChitin->cNetwork with the session table preset.
    chitin = blk_alloc(0x1000)
    net = blk_alloc(0x1000)
    m.uc.mem_write(addrs['gpchitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['net'], pack('<I', net))
    m.uc.mem_write(net + off['count'], pack('<I', inp['count']))
    for i in range(0x40):
        m.uc.mem_write(net + off['names'] + 4 * i, pack('<I', 0))

    # CString::operator=(LPCSTR): deref=False stores the char* through
    # ECX (the frame local).  Exe call 0x7FCD57; ours' compat one is
    # inline_ok so an inlined ours body does not break calls_eq (when
    # ours calls it out of line the stub still writes ours' local).
    m.add_stub({
        'name': 'CString::operator=(LPCSTR)', 'kind': 'func',
        'addr': addrs['opstr_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'action': 'assign_ecx', 'deref': False,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    # CString::operator=(const CString&): deref=True reads the frame
    # local's m_pchData and stores it into m_psSessionName[count].
    # ours inlines this assign (no call) while the exe calls 0x7FCD07,
    # so the call lane is inline_ok on ours; the stub still runs on the
    # exe side and the append is proven by the write lanes/final state
    # of the m_psSessionName[count] slot (same address both sides,
    # offsets asserted equal).
    m.add_stub({
        'name': 'CString::operator=(const CString&)', 'kind': 'func',
        'addr': addrs['oppair_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'action': 'assign_ecx', 'deref': True,
        'default': {'ret': 0}, 'inline_ok': True,
    })
    # ~CString on the frame local: no observable state.  The exe dtor
    # (0x7FCC1A) ends 'pop esi; ret' -- thiscall, no stack args, pops
    # NOTHING; pop=4 here over-pops and the epilogue ret lands on the
    # desc block (pop only matches the real callee's ret N).
    m.add_stub({
        'name': 'CString::~CString', 'kind': 'func',
        'addr': addrs['destruct_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0, 'default': {'ret': 0}, 'inline_ok': True,
    })
    return m
