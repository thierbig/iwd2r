"""0x574DA0 CProjectileArea85024C::OnArrival -- the sunray carrier's
arrival shot, differential against our port (src/CProjectile.cpp:4047).

exe (listing /tmp/task97-nsb9k/exe-574da0.txt, wrapper 0x574da0..0x574eaa):
VC6 EH frame; operator new 0x29e (0x7fc95b, callee eax -> esi); two CString
locals from .rdata literals -- 0x8aee7c ("SunrayX", object at [esp+0x10])
and 0x8c5cf8 ("", object at [esp+0x14]); the CProjectileSunray ctor
0x57e860 with ecx = the new'd block and pushes (&"", &"SunrayX", 0xff, 1,
0, 0x145); the Fire vcall `call [edx+0x6c]` with pushes (m_pArea [edi+0xea],
m_sourceId [edi+0x72], m_targetId [edi+0x76], pos.y [edi+0xa], pos.x
[edi+6], 0, 0); the base CProjectileArea::OnArrival 0x56f410 direct call
(PARKED row -- stubbed here, out of scope); the two CString dtors driven
by the EH-state bits (bl 3 -> both, "SunrayX" at frame+0x10 0x574e55,
then "" at frame+0x14 0x574e6b -- the note used to say the reverse
order); ret.  The
new-NULL arm (je 0x574e3b) falls into `mov edx,[esi]` with esi 0 -- UB on
both sides, undrivable (the new stub never returns NULL, c432610 rule).

ours (0x6CC470, src/CProjectile.cpp:4047): same shape 1:1 -- new, CString
("SunrayX"), CString(""), the sunray ctor, `call [eax+0x6c]` Fire with the
same members, base OnArrival direct call, dtors.

Stubbed both sides: operator new (size arg masked -- exe 0x29e vs ours'
sizeof CProjectileSunray; one scripted ret NEW_RET, whose raw value as
ctor receiver AND vcall receiver is the allocation proof), the CString
ctor/dtor (inline_ok -- excluded from the call compare; the literal
pointer args are own-image addresses that can never match, c432610 rule,
and the real bodies would run each side's allocator), the sunray ctor
(ret 'ecx' hands back NEW_RET so the vtable fetch reads the plant), the
+0x6c Fire vcall (both sides dispatch through the SAME fake vtable: vptr
planted at NEW_RET -> this+FAKE_VT, slot +0x6c = the stub) and the base
OnArrival.  The body is straight-line call plumbing -- no gates, loops or
memory writes -- so the verdict is the call sequence itself; the field
VALUES reach the compare only as Fire arguments.

Second read (2026-12-29), 0x574DA0-0x574EA7 against src/CProjectile.cpp:4308
and our listing 0x70A560-0x70A650: same, no src change.  Order of the
temporaries: the exe constructs "" first (frame+0x14, 0x574de7), then
"SunrayX" (frame+0x10, 0x574e02), ours 0x70a5ae / 0x70a5c8 the same; the
ctor call pushes 0x145, 0, 1, 0xff, &"" (lea 0x574e1e = frame+0x14 with
four pushes), &"SunrayX" (lea 0x574e23 = frame+0x10 with five), receiver =
the new block (0x574e28); the byte store 0x574dfd is the TRY LEVEL
(frame+0x24), not a by-reference parameter; Fire pushes 0, 0, pos.y
[edi+0xa], pos.x [edi+6], m_targetId [edi+0x76], m_sourceId [edi+0x72],
m_pArea [edi+0xea] and dispatches through [vptr+0x6c] 0x574e8f; the
dtors run "SunrayX" (frame+0x10) then "" (frame+0x14), ours
0x70a5fa-0x70a619 the same order; base OnArrival last.  The only branch
is the new == NULL arm 0x574ddc -> 0x574e3b (esi = 0, then `mov edx,[esi]`
0x574e76 faults: UB on both sides, ours 0x70a5a4 the same).  MASKED, by
design: the new size (exe 0x29e = its sizeof CProjectileSunray, ours
pushes 0x2a0: the class is two bytes larger in our build) and the two
CString temporaries, which the compare sees only as STACK* tokens -- so
WHICH temporary is the first ctor argument and the dtor ORDER are read
from the two listings (same), not driven by any set; a swapped pair would
still read EQUAL.  No branch or loop is left unexercised, so no set was
added.  NOT TESTED: the real CString ctor/dtor, sunray ctor, Fire and
base OnArrival bodies.
"""

import struct
from pathlib import Path

import layout

# exe call sites (listing-verified in /tmp/task97-nsb9k/exe-574da0.txt)
EXE_NEW = 0x7FC95B          # VC6 allocator                    0x574dc8
EXE_CTO = 0x7FCC88          # CString::CString(char const*)  0x574de7/0x574e02
EXE_CTD = 0x7FCC1A          # CString::~CString       0x574e55/0x574e6b
EXE_SRCTOR = 0x57E860       # CProjectileSunray ctor             0x574e32
EXE_BOA = 0x56F410          # base CProjectileArea::OnArrival    0x574e94
V_FIRE = 0x6C               # CProjectileSunray vtable slot of Fire (both)
FAKE_VT = 0x800             # fake vtable pocket inside this, past our_end
# (CProjectileArea ends ~0x66E: m_excludedTargets at 0x64E + set overhead)

# the scripted sunray allocation, identical address both sides
NEW_RET = 0x1100F200

CASE = {
    'name': 'CProjectileArea85024C::OnArrival',
    'short': 'OnArrival85024C',
    'exe': 0x574DA0,
    'ours': ('map', '?OnArrival@CProjectileArea85024C@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea85024C',
    'this_size': 0x900,
    'field_mapped': True,
    'returns': 'void',
    'members': ('m_pos', 'm_sourceId', 'm_targetId', 'm_pArea'),
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'cto_orig': EXE_CTO,
        'cto_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd_orig': EXE_CTD,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'sr_orig': EXE_SRCTOR,
        'sr_ours': ('map', '??0CProjectileSunray@@QAE@ABVCString@@0EHHG@Z'),
        'boa_orig': EXE_BOA,
        'boa_ours': ('map', '?OnArrival@CProjectileArea@@UAEXXZ'),
    },
}

# base world: the four Fire members, read live off this
W = dict(pos=(104, 60), src=0x1111, tgt=0x2222, null_area=False)

SETS = {
    # the straight-line shot: new -> ctors -> Fire -> base teardown
    'base': dict(W),
    # the members are read live: different pos/source/target flow through
    'fields-varied': dict(W, pos=(-5, 70000), src=0x3333, tgt=0x4444),
    # a gone area still flows through as a NULL Fire receiver-side arg
    'null-area': dict(W, null_area=True),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    off = ctx['off'][side]
    if side == 'orig':
        # the exe listing reads the members at these offsets
        assert off['m_pArea'] == 0xEA
        assert off['m_sourceId'] == 0x72
        assert off['m_targetId'] == 0x76
        assert off['m_pos'] == 6
    assert max(off['m_pArea'], off['m_sourceId'], off['m_targetId'],
               off['m_pos'] + 8) < size

    # member state: the Fire arguments, planted at each side's live offsets
    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_sourceId'], pack('<I', inp['src']))
    m.set_this(off['m_targetId'], pack('<I', inp['tgt']))
    m.set_this(off['m_pArea'], pack('<I', 0 if inp['null_area'] else area))

    # the sunray object at the scripted NEW_RET: vptr -> the fake table
    # inside this, slot +0x6c = the Fire stub -- BOTH sides dispatch
    # through the same planted slots
    assert (ctx.get('our_end') or 0) <= FAKE_VT
    assert FAKE_VT + V_FIRE + 4 <= size
    m.uc.mem_write(NEW_RET, pack('<I', this + FAKE_VT))
    m.uc.mem_write(this + FAKE_VT + V_FIRE, pack('<I', STUB_PAGE + V_FIRE))

    # size masked (exe 0x29e vs ours' sizeof sunray); the raw scripted ret
    # is the allocation proof (ctor/vcall receiver)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'rets': [NEW_RET]})
    # CString temporaries: inline_ok -- the literal pointer args are
    # own-image addresses that can never match, and the real bodies would
    # run each side's allocator (c432610 rule).  ret 'ecx': OURS reuses
    # the ctor's return as the sunray-ctor argument (0x6cc4c3 mov esi,eax;
    # exe leas the slots instead), so the stub must hand back the object.
    m.add_stub({'name': 'CString::CString', 'kind': 'code',
                'addr': addrs['cto_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'ret': 'ecx'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['ctd_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    # sunray ctor: receiver raw (the new'd block), the two CString refs
    # normalize STACK*, the four scalars are the same immediates both
    # sides; ret 'ecx' hands back NEW_RET so the vtable fetch works
    m.add_stub({'name': 'CProjectileSunray::CProjectileSunray', 'kind': 'code',
                'addr': addrs['sr_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                'arg_masks': [None, None, None, None, None, None, None],
                'ret': 'ecx'})
    # Fire, through the planted slot on BOTH sides; receiver = NEW_RET raw
    m.add_stub({'name': 'CProjectileSunray::Fire', 'kind': 'code',
                'addr': STUB_PAGE + V_FIRE, 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'arg_masks': [None],
                'default': {'ret': 0}})
    # the PARKED row: base teardown stubbed, receiver this raw
    m.add_stub({'name': 'CProjectileArea::OnArrival', 'kind': 'code',
                'addr': addrs['boa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m
