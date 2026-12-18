"""CDimm::CDimm (exe 0x781E60) - resource-manager constructor, returns this.

Both sides run their own member construction for real:
- exe calls the shared list ctor 0x7FBDCD seven times (0x781E85..0x781EE6) for
  the CObList members at +0xA/+0x26/+0x42/+0x5E/+0x7A/+0x96/+0xB2; verified
  trivial and side-effect-free (zeros +4..+0x14, vtable 0x85FD34 at +0, arg
  [esp+4]=0xA at +0x18, ret 4; xor ebx,ebx at 0x781E8A - no caller-carried
  EH-state regs), so it runs natively and ours' equivalent inlined stores
  (vtable 0xC4B814, zeros, 0xA per block, e.g. 0x4B4745..0x4B47CE) compare
  after vptr normalization.
- vptr_norm also covers the CList vtable (+0x278: exe 0x85DBF8 @0x781F31 vs
  ours 0xC4DEFC @0x4B4841) and both +0x290=0xA stores.  At +0x298 the exe
  inlines the emptyStr global read @0x781F63 (one own-image pointer store,
  normalized to 0); ours' default CString ctor (0x900A90 via thunk 0x4164EB
  @0x4B4891) is stubbed write-free inline_ok - its real body drags in CRT
  state the emu does not model (run stops there) - and a fresh block is
  already 0, so the final states still match.
- CResCache ctor stubbed write-free on BOTH sides (exe 0x78BF50 @0x781EF6,
  ours ??0CResCache@@QAE@XZ via thunk 0x416DC9 @0x4B47E2) - symmetric, the
  +0xF0..+0x24B body is out of scope for this case.
- GlobalMemoryStatus: exe IAT call [0x84720C] @0x781FC0 (stdcall, arg popped
  by callee), ours calls its cdecl shim @0x4B48F3. The stub writes the full
  8-dword MEMORYSTATUS through the buffer pointer; the two sets vary
  dwMemoryLoad and dwTotalPhys independently, pinning that BOTH sides store
  dwTotalPhys into +0xDE (exe reads [esp+0x14] @0x781FC6 -> +0xDE @0x781FD9;
  ours reads buf+8 -> +0xDE).
- Ours-only __security_check_cookie is inline_ok'd.

Store ORDER differs between the sides (compiler scheduling), so the verdict
lands on EQUAL(state).
"""
CASE = {
    'name': 'CDimm::CDimm', 'short': 'CDimm::CDimm',
    'exe': 0x781E60, 'ours': ('map', '??0CDimm@@QAE@XZ'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('m_lServicedLow', 'm_lServicedMedium', 'm_lServicedHigh',
                'm_lRequestedLow', 'm_lRequestedMedium',
                'm_lRequestedHigh', 'm_lFreed'),
    'field_mapped': False, 'vptr_norm': True,
    # field_D6: ours stores the constant 0xB71B00 (=12,000,000, the memory
    # threshold, exe @0x781FE3) there - inside OURS' larger image range it
    # reads as an image pointer, so vptr_norm would zap ours' copy while the
    # exe (smaller image) keeps it.  Exempt the member so it compares by
    # value (identical 0xB71B00 on both sides).
    'vptr_keep_members': ('field_D6',),
    'extra': {
        'rcctor_orig': 0x78BF50,
        'rcctor_ours': ('map', '??0CResCache@@QAE@XZ'),
        'csctor_ours': ('map', '??0CString@@QAE@XZ'),
        'gms_orig': 0x84720C,
        'gms_ours': ('map', '?GlobalMemoryStatus@@YAXPAUMEMORYSTATUS@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'ptr',
}

# Full MEMORYSTATUS fixtures; dwMemoryLoad (index 1) and dwTotalPhys (index 2)
# vary independently so the +0xDE store is pinned to dwTotalPhys on both sides.
_GMS_A = [0x20, 50, 0x40000000, 0x00100000, 0x08000000, 0x00200000, 0x7FE00000, 0]
_GMS_B = [0x20, 81, 0x80000000, 0x00080000, 0x04000000, 0x00100000, 0xFFE00000, 1]
SETS = {'base': dict(gms=_GMS_A), 'alt': dict(gms=_GMS_B)}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    if side == 'orig':
        stub('CResCache ctor', addrs['rcctor_orig'], 'thiscall', 0, 0)
        m.add_stub({'name': 'GlobalMemoryStatus', 'kind': 'iat',
                    'addr': addrs['gms_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'ret': 0,
                    'rets_writes': [[(0, inp['gms'])]]})
    else:
        stub('CResCache ctor', addrs['rcctor_ours'], 'thiscall', 0, 0)
        stub('CString ctor', addrs['csctor_ours'], 'thiscall', 0, 0,
             inline_ok=True)
        stub('GlobalMemoryStatus', addrs['gms_ours'], 'cdecl', 1, 0, ret=0,
             rets_writes=[[(0, inp['gms'])]])
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, inline_ok=True, keep_eax=True)
    return m
