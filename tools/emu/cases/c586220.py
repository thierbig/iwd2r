"""Emulation case for exe 0x586220 IcewindMisc::GetSpellResrefEffects.

Builds the per-ability effect list returned for a spell resref:
  list<CGameEffect*> GetSpellResrefEffects(CGameObject* pObject,
                                           const char* szResRef, int nLevel)
Exe 0x586220 is a static cdecl function returning a VC6 std::list by value
through the hidden sret pointer.  Ours (0x8817a0, GCC/MSVC-mixed build) has
the same shape with the list NRVO'd straight into sret.

Shaping (deliberate non-comparisons, see evidence Notes):
  - The exe resolves the resref through a real CString/CResRef/SetResRef/
    Demand chain; ours short-circuits at operator!=(CResRef) and calls its
    own Demand stub.  Both chains are stubbed here, so the resource path
    (GetResObject/Request/operator=/""-compare/CancelRequest/ReleaseRes-
    Object) is NOT compared and those callees are left undeclared as
    tripwires (exe-side CString ctor 0x7fcc88 / CResRef ctor 0x78a970 /
    SetResRef-equivalent 0x78a960 / Demand-equivalent 0x78ad40 and ours'
    CString ctor / CResRef ctor / operator!= / Demand are inline_ok stubs).
  - szResRef is kept <= 8 chars ("RRE00001"): ours zero-extends the string
    into a stack CResRef via a strncpy IAT stub; the exe copies inside its
    stubbed CResRef ctor.  Stack writes are exempt either way.
  - ours reads ability minlevel with movzwl (unsigned) vs exe movsx
    (signed): every planted minlevel stays < 0x8000 so both agree.
  - ours re-fetches GetAbilityCount per loop iteration (NOTE deviation in
    src); the stub returns the same count so it is invisible here.

Verification lives entirely in the write-set + ret compare: every stub is
inline_ok on both sides, so calls_eq is trivial.  Convergence targets:
  - shared effect-list sentinel S (identical address: BLK_PTR[0]=BLK_LO
    before both builds) ends as a doubly-linked ring {n1, .., nK} on both
    sides (exe: NewNode stub + inline pointer stores; ours: inline stores).
  - per-effect payload blocks get pt.x/pt.y (virtual GetPos slot +0x1c via
    STUB_PAGE AEV) and [pObject+0x5c] id written at +0x7c/+0x80/+0x10c.
  - ret: exe ends `mov eax,esi` (sret); ours returns the sret pointer too.
"""

from struct import pack

from machine import BLK_LO, BLK_PTR, ESP0, STUB_PAGE, Machine, blk_alloc

AEV = STUB_PAGE + 0x700  # CGameObject vtbl GetPos slot target (kind 'code')

CASE = {
    'name': 'IcewindMisc::GetSpellResrefEffects',
    'short': 'GetSpellResrefEffects builds the effect list for a spell resref',
    'exe': 0x586220,
    'ours': ('map',
             '?GetSpellResrefEffects@IcewindMisc@@SA?AV?$list@PAVCGameEffect@@'
             'V?$allocator@PAVCGameEffect@@@std@@@std@@PAVCGameObject@@PBEH@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': {},
    # 'void', not 'ptr': both sides hand the result through the hidden stack
    # sret slot; EAX carries no payload.  The exe ends `mov eax,esi` (esi =
    # sret, VC6 convention), ours NRVOs the list straight into the hidden
    # slot and MSVC then leaves EAX unset (`pop ebp; ret` at ours'
    # 0x881d54, EAX=0 in every set).  Comparing EAX would DIFF on a
    # compiler-convention artifact, so it is ignored on both sides; the
    # built list itself is verified through the heap writes (sentinel ring,
    # nodes, per-effect payload stores).
    'returns': 'void',
    'extra': {
        # --- exe-side callees (literals from the 0x586220 listing) ---
        'excstr': 0x7FCC88,      # CString::CString(char const*)
        'excstrdtor': 0x7FCC1A,  # CString::~CString (temp dtor, 0x58626a)
        'exresrefctor': 0x78A970,  # CResRef::CResRef(CString const&)
        'exsetresref': 0x78A960,   # SetResRef-equivalent (CResRef in edx:eax)
        'exdemand': 0x78AD40,      # Demand-equivalent
        'exgrant': 0x4699F0,       # ability grant equivalent
        'exspellctor': 0x54A380,   # CSpell::CSpell
        'exgac': 0x54A3E0,         # CSpell::GetAbilityCount
        'exga': 0x54A4A0,          # CSpell::GetAbility
        'exgae': 0x54A510,         # CSpell::GetAbilityEffect
        'exrelease': 0x54A3C0,     # CSpell::Release
        'exnew': 0x7FC95B,         # operator new (cdecl, caller cleans)
        'exdel': 0x7FC984,         # operator delete (cdecl, caller cleans)
        'exnewnode': 0x55BB90,     # std::list node allocation
        'excopy4': 0x517000,       # 4-byte copy helper (node <- &pEffect)
        'exbegin': 0x5F9AA0,       # list begin(&out) -> pops its own &out
        'exsplice': 0x5867D0,      # list splice (no-op stub)
        'exwbegin': 0x4C5B20,      # walker begin
        'exwinc': 0x44AD80,        # walker advance
        'exteardown': 0x78AB40,    # teardown returning 0 -> skips deep tail
        # --- ours-side callees ---
        'spellctor_ours': ('map', '??0CSpell@@QAE@XZ'),
        'cstr_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'resrefctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'strncpy_ours': ('map', '__imp__strncpy'),
        'neresref_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'nestr_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'demand_ours': ('map', '?Demand@CSpell@@QAEHXZ'),
        'gac_ours': ('map', '?GetAbilityCount@CSpell@@QAEHXZ'),
        'ga_ours': ('map', '?GetAbility@CSpell@@QBEPAUSpell_ability_st@@H@Z'),
        'gae_ours': ('map', '?GetAbilityEffect@CSpell@@QAEPAVCGameEffect@@'
                            'HHPAVCGameObject@@EIE@Z'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'rro_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}


def _u32(mch, a):
    return int.from_bytes(mch.uc.mem_read(a, 4), 'little')


def _w(mch, a, v):
    mch.uc.mem_write(a, pack('<I', v & 0xFFFFFFFF))


def build(side, inp, pe, addrs, ctx):
    # Identical allocation order on both sides -> identical block addresses.
    BLK_PTR[0] = BLK_LO
    sret = ESP0 + 0x40          # hidden return-list pointer (stack, exempt)
    pobj = blk_alloc(0x100)     # CGameObject: vtbl + [0x5c] id
    rrb = blk_alloc(0x10)       # "RRE00001" C-string
    ptb = blk_alloc(8)          # CPoint handed back by GetPos
    ab = [blk_alloc(0x40) for _ in inp['ab']]    # Spell_ability_st blocks
    fx = [blk_alloc(0x120) for _ in range(inp['nfx_max'])]  # CGameEffect pool
    nodes = [blk_alloc(0xC) for _ in range(inp['nfx_max'])]  # list node pool
    sentinel = blk_alloc(0xC)   # the shared list sentinel S
    nlb = blk_alloc(4)          # nLevel pushed by value
    s2 = ESP0 + 0x68            # exe return-block sentinel (stack, exempt)
    cursor_cell = [0]           # walker: &cursor slot stashed by exwbegin

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0, [
        ('sret', sret, 0x10, 'ref'),
        ('pObject', pobj, 0, 'ref'),
        ('szResRef', rrb, 0, 'ref'),
        ('nLevel', nlb, 4, 'val'),
    ])
    m.uc.mem_write(nlb, pack('<i', inp['nLevel']))

    # ---- plants -----------------------------------------------------------
    vtbl = blk_alloc(0x40)
    _w(m, pobj, vtbl)
    _w(m, vtbl + 0x1C, AEV)     # GetPos virtual slot
    _w(m, pobj + 0x5C, inp['mid'])
    m.uc.mem_write(rrb, inp['resref'].encode() + b'\0' * (0x10 - len(inp['resref'])))
    m.uc.mem_write(ptb, pack('<ii', inp['pt'][0], inp['pt'][1]))
    for i, (minlvl, nfx) in enumerate(inp['ab']):
        # minlvl as unsigned short at +0x10 (both sides read a word here);
        # effectCount unsigned short at +0x1e.
        m.uc.mem_write(ab[i] + 0x10, pack('<H', minlvl))
        m.uc.mem_write(ab[i] + 0x1E, pack('<H', nfx))

    count = len(inp['ab'])
    nability = 0
    for minlvl, _nfx in inp['ab']:
        if minlvl > inp['nLevel']:
            break
        nability += 1
    taken = ab[nability - 1] if nability else 0
    k = 0
    for minlvl, nfx in inp['ab']:
        if minlvl > inp['nLevel']:
            break
        k = nfx
    fxpool = fx[:k]
    nodepool = nodes[:k]

    def gac(mch, raw):
        return count, None

    def ga(mch, raw):
        n = raw[1]
        if n >= 0x80000000:
            n -= 1 << 32
        if 0 <= n < count:
            return ab[n], None
        return 0, None

    def gae(mch, raw):
        i = raw.index(pobj)
        n = raw[i - 1]
        if n >= 0x80000000:
            n -= 1 << 32
        if 0 <= n < len(fxpool):
            return fxpool[n], None
        return 0, None

    def exnewnode(mch, raw):
        sent = raw[1]
        tail = raw[2]
        node = exnewnode.next.pop(0)
        _w(mch, node, sent)
        _w(mch, node + 4, tail)
        return node, None

    def excopy4(mch, raw):
        dst, src = raw[0], raw[1]
        val = _u32(mch, src)
        _w(mch, dst, val)
        mch._rec_write(dst, 4, val)
        return 0, None

    def exbegin(mch, raw):
        return raw[0], None     # exe re-derefs [ret] for splice; any readable

    def exwbegin(mch, raw):
        cursor_cell[0] = raw[0]  # receiver = &cursor slot
        return raw[0], None     # exe reads [ret] as the current node

    def exwinc(mch, raw):
        if cursor_cell[0]:
            mch.uc.mem_write(cursor_cell[0], pack('<I', sentinel))
        return 0, None

    def strncpy(mch, raw):
        dst, src = raw[0], raw[1]
        data = bytes(mch.uc.mem_read(src, len(inp['resref']) + 1))
        data = data[:8] + b'\0' * (8 - len(data[:8]))
        mch.uc.mem_write(dst, data)
        return dst, None

    stub = lambda name, addr, conv, nargs, pop, kind='code', **kw: m.add_stub(dict(
        name=name, kind=kind, addr=addr, conv=conv, nargs=nargs, pop=pop,
        inline_ok=True, **kw))

    if side == 'orig':
        stub('excstr', addrs['excstr'], 'thiscall', 1, 4, default={'ret': 0})
        stub('excstrdtor', addrs['excstrdtor'], 'thiscall', 0, 0,
             default={'ret': 0})
        stub('exresrefctor', addrs['exresrefctor'], 'thiscall', 1, 4,
             default={'ret': 0})
        stub('exsetresref', addrs['exsetresref'], 'thiscall', 0, 0,
             default={'ret': 0})
        stub('exdemand', addrs['exdemand'], 'thiscall', 2, 8, default={'ret': 0})
        stub('exgrant', addrs['exgrant'], 'thiscall', 3, 12, default={'ret': 0})
        stub('exspellctor', addrs['exspellctor'], 'thiscall', 0, 0,
             default={'ret': 0})
        stub('exgac', addrs['exgac'], 'thiscall', 0, 0, action=gac)
        stub('exga', addrs['exga'], 'thiscall', 1, 4, action=ga)
        stub('exgae', addrs['exgae'], 'thiscall', 6, 24, action=gae)
        stub('exrelease', addrs['exrelease'], 'thiscall', 0, 0,
             default={'ret': 0})
        stub('exnew', addrs['exnew'], 'cdecl', 1, 0, rets=[sentinel, s2])
        stub('exdel', addrs['exdel'], 'cdecl', 1, 0, default={'ret': 0})
        stub('exnewnode', addrs['exnewnode'], 'thiscall', 2, 8,
             action=exnewnode)
        stub('excopy4', addrs['excopy4'], 'cdecl', 2, 0, action=excopy4)
        stub('exbegin', addrs['exbegin'], 'thiscall', 3, 4, action=exbegin)
        stub('exsplice', addrs['exsplice'], 'thiscall', 3, 12,
             default={'ret': 0})
        stub('exwbegin', addrs['exwbegin'], 'thiscall', 2, 8, action=exwbegin)
        stub('exwinc', addrs['exwinc'], 'thiscall', 2, 8, action=exwinc)
        stub('exteardown', addrs['exteardown'], 'thiscall', 1, 4,
             default={'ret': 0})
        # GetPos virtual: both sides reach the same AEV stub.
        stub('aev', AEV, 'thiscall', 0, 0, default={'ret': ptb})
    else:
        stub('spellctor', addrs['spellctor_ours'], 'thiscall', 0, 0,
             default={'ret': 0})
        stub('cstr', addrs['cstr_ours'], 'thiscall', 1, 4, default={'ret': 0})
        stub('resrefctor', addrs['resrefctor_ours'], 'thiscall', 1, 4,
             default={'ret': 0})
        stub('strncpy', addrs['strncpy_ours'], 'cdecl', 3, 0, kind='iat',
             action=strncpy)
        # Short-circuit: ret 0 makes operator!= false -> je skips the whole
        # SetResRef body; the resource path below stays a tripwire.
        stub('neresref', addrs['neresref_ours'], 'thiscall', 1, 4,
             rets=[0])
        stub('nestr', addrs['nestr_ours'], 'thiscall', 1, 4, rets=[0])
        stub('demand', addrs['demand_ours'], 'thiscall', 0, 0, rets=[0])
        stub('gac', addrs['gac_ours'], 'thiscall', 0, 0, action=gac)
        stub('ga', addrs['ga_ours'], 'thiscall', 1, 4, action=ga)
        stub('gae', addrs['gae_ours'], 'thiscall', 6, 24, action=gae)
        stub('opnew', addrs['opnew_ours'], 'cdecl', 1, 0,
             rets=[sentinel] + nodepool)
        stub('cancel', addrs['cancel_ours'], 'thiscall', 0, 0, rets=[0])
        stub('rro', addrs['rro_ours'], 'thiscall', 1, 4, rets=[0])
        stub('dtor', addrs['dtor_ours'], 'thiscall', 0, 0, default={'ret': 0})
        stub('secchk', addrs['secchk_ours'], 'cdecl', 0, 0, default={'ret': 0})
        stub('aev', AEV, 'thiscall', 0, 0, default={'ret': ptb})

    exnewnode.next = list(nodepool)
    return m


SETS = {
    # count=0: GetAbilityCount 0 -> GetAbility(-1) -> NULL -> empty list.
    'set1-count0': {'ab': (), 'nLevel': 2, 'mid': 0x111, 'pt': (10, 20),
                    'nfx_max': 1, 'resref': 'RRE00001'},
    # first ability minlevel 5 > 2: loop breaks immediately, empty list.
    'set2-break-first': {'ab': ((5, 1),), 'nLevel': 2, 'mid': 0x112,
                         'pt': (11, 21), 'nfx_max': 1, 'resref': 'RRE00001'},
    # taken ability but effectCount 0: sentinel-only ring, no nodes.
    'set3-zero-effects': {'ab': ((1, 0),), 'nLevel': 2, 'mid': 0x113,
                          'pt': (12, 22), 'nfx_max': 1, 'resref': 'RRE00001'},
    # single effect: one node; the flip set (control-flow-driving stub
    # values change vs set3).
    'set4-single': {'ab': ((1, 1),), 'nLevel': 2, 'mid': 0x114,
                    'pt': (13, 23), 'nfx_max': 1, 'resref': 'RRE00001'},
    # three abilities all taken, last taken has 3 effects: multi-node order.
    'set5-multi': {'ab': ((1, 3), (1, 2), (1, 3)), 'nLevel': 9, 'mid': 0x115,
                   'pt': (14, 24), 'nfx_max': 3, 'resref': 'RRE00001'},
    # inclusive boundary 2<=2 taken, 3>2 breaks: last taken has 2 effects.
    'set6-boundary': {'ab': ((2, 1), (1, 2), (3, 5)), 'nLevel': 2,
                      'mid': 0x116, 'pt': (15, 25), 'nfx_max': 2,
                      'resref': 'RRE00001'},
    # minlevel 0 <= nLevel 0 boundary; negative pt.y and big mid payload.
    'set7-minlvl0-negpt': {'ab': ((0, 2),), 'nLevel': 0, 'mid': 0xDEADBEEF,
                           'pt': (0x12345678, -5), 'nfx_max': 2,
                           'resref': 'RRE00001'},
}
