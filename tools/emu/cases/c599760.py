"""Case 0x599760 CDungeonMaster::TimerSynchronousUpdate vs ours.

exe 0x599760 (SEH frame) vs ours ?TimerSynchronousUpdate@CDungeonMaster@@UAEXXZ
0x4bd340 (SEH+cookie frame).  Body = the master-engine overlay draw, one
three-call sequence through the CVidMode vtable at this+4 (CWarp::m_pVidMode):

    pVidMode->EraseScreen(0, 0);                     // vcall [vt+0xB4]
    pVidMode->DoTextOut(0, CString("Master Engine"),
                        30, 30, RGB(255,255,255));   // vcall [vt+0x80]
    pVidMode->Flip(TRUE);                            // vcall [vt+0xB8]

exe: 0x59976b mov ecx,[esi+4]; 0x599773 push 0,0; 0x599782 call [eax+0xb4];
0x599784 push 0x8afc2c ("Master Engine"); 0x59978e call 0x7fcc88 (CString
ctor from char*); 0x5997b3 call [edx+0x80]; 0x5997c8 call 0x7fcc1a
(CString dtor); 0x5997d1 call [edx+0xb8]; ret 0x5997e6.
ours: 0x4bd371 call [eax+0xb4]; ctor via ILT 0x40c7fc -> jmp 0x900960 =
??0CString@@QAE@PBD@Z; 0x4bd3a4 call esi where esi = [eax+0x80] preloaded
BEFORE the ctor call (compiler scheduling -- the same slot, listed);
dtor via ILT 0x420266 -> jmp 0x900a00 = ??1CString@@QAE@XZ; 0x4bd3bc
call [eax+0xb8].  SAME slots 0xB4/0x80/0xB8, same arg order both sides.

Two cross-side shape notes, both compiler traffic:
- ours loads the slot-0x80 target into esi before constructing the temp and
  reloads `mov eax,[ecx]` before Flip; exe re-reads the vtable per call.
  The vstub addresses are identical so the schedule is invisible.
- ours consumes the CTOR RETURN as &temp (0x4bd38f-0x4bd398 push eax);
  exe recomputes lea [esp+0x10].  The ctor stub uses ret 'ecx'
  (ctor-returns-this, c4370b0 precedent) so ours' push eax carries the real
  temp slot; _norm maps both sides' stack temps to the same 'STACK*' token.

Plants: fake CVidMode object blk at this+4, its [obj+0] -> fake vtable blk
with slot 0x80 -> textout vstub, 0xB4 -> erase vstub, 0xB8 -> flip vstub
(STUB_PAGE; a drifted slot would call an unstubbed address and fault
loudly).  CString ctor/dtor stubbed as compared pairs (exe helpers
0x7fcc88/0x7fcc1a vs ours' mfc_string compat members); the ctor's literal
arg is compared by pointed-to bytes (arg_cstr) so the pin is the CONTENT
"Master Engine", not each image's own .rdata address (exe 0x8afc2c vs ours
0xc4e434 -- asserted on the exe side in build(), ours' proven by the token).
Per-SIDE blk cursor reset (c786E50 precedent) pins this/vmo/vt at the same
blk offsets both sides -- run.py resets the cursor per SET only.
Exe/ours SEH frame traffic (EH state stores, cookie/psi) = stack writes,
dropped by verdict lanes.

Expected verdict: EQUAL -- same 5-call stream (erase(0,0) -> ctor("Master
Engine") -> textout(vmo, temp, 30, 30, 0xffffff) -> dtor -> flip(1)), no
kept writes, void return.
"""

import struct

CASE = {
    'name': 'CDungeonMaster::TimerSynchronousUpdate',
    'short': 'DmTimerSync',
    'exe': 0x599760,
    'ours': ('map', '?TimerSynchronousUpdate@CDungeonMaster@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CDungeonMaster',
    'this_size': 0x106,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [],
    'extra': {
        # CString temp ctor/dtor (c4370b0 precedent): exe MFC-lite helpers
        # vs ours' compat mfc_string members (ILT 0x40c7fc/0x420266 targets)
        'ctorlp': 0x7FCC88,
        'ctorlp_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {'tsu': {}}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR, STUB_PAGE
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # per-SIDE cursor reset (c786E50 precedent): pins this/vmo/vt at the
    # same blk offsets both sides -- run.py resets per SET only.
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    vmo = blk_alloc(0x10)   # fake CVidMode object; only its vptr is read
    vt = blk_alloc(0xC0)    # fake vtable: slots 0x80/0xB4/0xB8
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, CASE['this_size'], [])

    # exe-side literal assert (ours' literal has no map symbol; its content
    # is proven by the ctor stub's arg_cstr token in the compared stream)
    if side == 'orig':
        assert bytes(m.uc.mem_read(0x8AFC2C, 14)) == b'Master Engine\x00'

    # -- plants ------------------------------------------------------------
    # this->m_pVidMode (CWarp base, this+4) -> fake object -> fake vtable;
    # slot 0xB4 EraseScreen / 0x80 DoTextOut / 0xB8 Flip (same offsets both
    # sides -- ours' esi preload reads [eax+0x80] from the same table).
    m.uc.mem_write(this + 4, pack('<I', vmo))
    m.uc.mem_write(vmo, pack('<I', vt))
    m.uc.mem_write(vt + 0xB4, pack('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(vt + 0x80, pack('<I', STUB_PAGE + 0x110))
    m.uc.mem_write(vt + 0xB8, pack('<I', STUB_PAGE + 0x120))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CVidMode::EraseScreen (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # arg1 = &temp CString (a stack object, not chars): normalized, no deref
    m.add_stub({'name': 'CVidMode::DoTextOut (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x110, 'conv': 'thiscall',
                'nargs': 5, 'pop': 0x14, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::Flip (vcall)', 'kind': 'code',
                'addr': STUB_PAGE + 0x120, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # CString("Master Engine"): literal arg compared by pointed-to bytes;
    # ret 'ecx' = ctor-returns-this so ours' `push eax` temp slot is real
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctorlp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_cstr': [None, True], 'ret': 'ecx',
                'default': {}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    return m
