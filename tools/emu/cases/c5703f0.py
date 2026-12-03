"""0x5703F0 CProjectileArea::TargetFriend(pCaster) -- the twin of
0x5704E0 TargetEnemy (c5704e0.py) with the two EA constants swapped.

Aim the area projectile's target type by the caster's allegiance.
Exe: NULL pCaster ([esp+0x8c]; test 0x570412, je 0x5704c0) does
nothing.  Else the caster's virtual GetAIType (call [eax+0x10] at
0x57041c) returns a CAIObjectType whose BYTE m_nEnemyAlly ([eax+4],
0x57041f) is compared UNSIGNED with EA_GOODCUTOFF [0x847c3b]=30
(cmp 0x570422, ja 0x57047f):
  <= 30: CAIObjectType temp(0,0,0,0,0,0,0,0,-1,0,0) (eleven pushes
         0x570428..0x57043c; ctor 0x40AE80 at 0x570444, ret 0x2c),
         temp.m_nEnemyAlly = EA_ALLY [0x847c37]=4 (load 0x570449,
         store [esp+8] 0x570453);
  > 30: same ctor (0x570483), temp.m_nEnemyAlly = EA_ENEMY
         [0x847c40]=255 (load 0x570488, store [esp+0x48] 0x5704a3).
Both arms then m_targetType.Set(temp) -- the survey's "hidden ECX
write": lea ecx,[esi+0x2be] at 0x570457 / 0x570491, push &temp, call
Set 0x40B6E0 at 0x570469 / 0x5704a7 -- and ONE CString dtor on the
temp (0x7fcc1a at 0x5704bb); ret 4.

Our port (src/CProjectileArea.cpp TargetFriend 0x6d9af0) is the same
shape: je 0x6d9bb4 at 0x6d9b23; call [eax+0x10] 0x6d9b2b; cmp
al,ds:0xc45ac7 0x6d9b47, ja 0x6d9b4d; low arm ctor thunk 0x6d9b52,
EA_ALLY [0xc45ac3], lea ecx,[esi+0x2cc] 0x6d9b5c, store [ebp-0x4c]
0x6d9b62, push 0x6d9b68, call Set thunk 0x415037 at 0x6d9b70; high
arm ctor 0x6d9b80, EA_ENEMY [0xc45acc], lea ecx,[esi+0x2cc] 0x6d9b8a,
store [ebp-0x8c] 0x6d9b90, push 0x6d9b96, call Set 0x6d9ba4; one
CString dtor (thunk 0x40fc09) at 0x6d9baf; ret 4 0x6d9bcd.  The EA
statics are byte-identical on both images (.rdata 04 05 06 07 1e 0f
1f 80 c7 ff: exe 0x847c37, ours 0xc45ac3); m_nEnemyAlly is a BYTE, so
the compare is unsigned on both sides.  Only drift: m_targetType exe
+0x2be -> ours +0x2cc (the auto field_map row for CProjectileArea).

What is measured, per non-NULL set:
- the virtual dispatch: slot +0x10 with the caster as `this`, and the
  returned type pointer being the one read at +4 (a side reading a
  wrong offset would consume unseeded 0 and take the low arm for the
  high-arm sets);
- the ctor's eleven immediates (compared as call args) and its target
  being a stack temp;
- the ARM: the EA byte this function stored in the temp is read by a
  case-local probe at the `call Set` instruction (see below) and
  recorded into `this` at PROBE_OFF -- 4 on the low arm, 255 on the
  high arm, i.e. the SWAP against the twin -- so the unsigned compare,
  the cutoff value (30 low / 31 high) and the stored constant are all
  machine-compared;
- the Set write TARGET: the Set stub performs the ECX store, recorded
  as a 'this' write at 0x2be (exe) / 0x2cc (ours) and reconciled by the
  field_map (flat map: a wrong offset on either side DIFFs);
- exactly one CString dtor per run; the NULL arm makes no call and no
  write at all (the probe stays 0).

Stub waivers, none hiding a semantic diff:
- GetAIType: 'iat' stub on the fixture caster's vtable slot +0x10
  returning the fixture type block (its body is another row's).
- CAIObjectType ctor stubbed (c511f40 precedent): its eleven arguments
  are compared; what the real ctor stores is not measured here.
- CAIObjectType::Set stubbed with action assign_ecx: the real Set is a
  member copy of a class whose exe layout is PACKED (0x3C: nInstance
  +0xA ...) and ours NATURAL (0x40: +0xC ...) -- the field_map is flat
  inside a member, so the inner drift cannot be reconciled (Bart's
  lane; c511f40 precedent).  Its `this` argument (index 0) and return
  value are masked (arg_masks [0, None], rets [0]): both carry the
  drifted &m_targetType, which the recorded write compares instead.
  The copied VALUE (temp+0, left 0 by the ctor stub) is 0 on both
  sides -- Set's value path is not measured here.
- The temp's address arg is frame traffic ('STACK*' on both sides).
- CString dtor stubbed ('STACK*' arg).
- The arm probe: a case-local UC_HOOK_CODE hook at the two `call Set`
  instructions, where [esp] is the pushed &temp; it reads temp+4 and
  records ONE byte at `this`+PROBE_OFF.  It ADDS a measurement (the
  stored EA byte is otherwise a frame-local STACK store that the
  comparison filters) and hides nothing.  The call sites are found by
  scanning each function for the E8 whose target is the map-named Set
  (through an incremental-link JMP thunk on our side) -- no
  build-specific literal for our image; the exe sites are asserted to
  be the listing's 0x570469 / 0x5704a7.
- SEH trylevel stores, fs:[0], the security-cookie check and the ILT
  thunk hops are frame/CRT traffic.
`this` is 0x800 bytes, past the whole CProjectileArea on both sides
(header ends at /* 064E */ m_excludedTargets); PROBE_OFF 0x780 lies
beyond the class on both sides, so the field_map leaves it alone.
"""

import struct

THIS_SIZE = 0x800
PROBE_OFF = 0x780
# `call CAIObjectType::Set` instruction addresses from the listings
# (docstring); the build asserts the scan finds exactly these.
CALL_SET = {'orig': (0x570469, 0x5704a7), 'ours': None}

CASE = {
    'name': 'CProjectileArea::TargetFriend',
    'short': 'ProjArea::TargetFriend',
    'exe': 0x5703F0,
    'ours': '?TargetFriend@CProjectileArea@@QAEXPAVCGameAIBase@@@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': THIS_SIZE,
    'members': ('m_targetType',),
    'field_mapped': True,
    'extra': {'ctor_orig': 0x40AE80,
              'ctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
              'cdt_orig': 0x7FCC1A,
              'cdt_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'void',
}


def _set_call_sites(m, entry, target):
    """Addresses of the `call CAIObjectType::Set` instructions in the
    function at `entry`: every E8 rel32 whose target is `target` or an
    incremental-link JMP thunk (E9 rel32) to it."""
    code = bytes(m.uc.mem_read(entry, 0x400))
    sites = []
    for i in range(len(code) - 5):
        if code[i] == 0xC2 and code[i + 1:i + 3] == b'\x04\x00' \
                and len(sites) >= 2:
            break                      # the function's own `ret 4`
        if code[i] != 0xE8:
            continue
        a = entry + i
        t = (a + 5 + struct.unpack_from('<i', code, i + 1)[0]) & 0xFFFFFFFF
        try:
            if bytes(m.uc.mem_read(t, 1)) == b'\xe9':
                t = (t + 5 + struct.unpack('<i', m.uc.mem_read(t + 1, 4))[0]) \
                    & 0xFFFFFFFF
        except Exception:            # a false E8 inside another instruction
            continue
        if t == target:
            sites.append(a)
    return sites


def build(side, inp, pe, addrs, ctx):
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_ESP
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    parg = blk_alloc(4)
    caster = blk_alloc(0x10)
    vtable = blk_alloc(0x20)
    aitype = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pCaster', parg, 4, 'val')])
    m.set_arg('pCaster', 0, struct.pack('<I', caster if inp.get('caster', 1) else 0))
    # fixture blocks are fresh Unicorn memory (zero); vptr -> vtable
    m.uc.mem_write(caster, struct.pack('<I', vtable))
    # the caster's CAIObjectType: only m_nEnemyAlly (+4) is read
    m.uc.mem_write(aitype + 4, bytes([inp.get('ea', 30) & 0xFF]))

    # arm probe: at the `call Set` instruction [esp] = the pushed &temp
    # and temp+4 is the EA byte this function stored
    sites = _set_call_sites(m, addrs[side], addrs['set_' + side])
    assert len(sites) == 2, 'call Set sites: %r' % [hex(s) for s in sites]
    if CALL_SET[side] is not None:
        assert tuple(sites) == CALL_SET[side], \
            'call Set sites: %r' % [hex(s) for s in sites]

    def probe(uc, addr, size, _ud):
        esp = uc.reg_read(UC_X86_REG_ESP)
        temp = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        m._rec_write(this + PROBE_OFF, 1, bytes(uc.mem_read(temp + 4, 1))[0])

    for a in sites:
        m.uc.hook_add(UC_HOOK_CODE, probe, begin=a, end=a)

    # CGameObject::GetAIType (vtable slot +0x10) through the fixture vtable
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'iat',
                'addr': vtable + 0x10, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': aitype}})
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'arg_masks': [0, None], 'rets': [0]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # --- NULL caster: no call, no write (probe byte stays 0) ---
    'caster-null': dict(caster=0),
    # --- low arm (m_nEnemyAlly <= 30): stores EA_ALLY 4 ---
    'ea0': dict(ea=0),
    'ea4-ally': dict(ea=4),
    'ea29': dict(ea=29),
    # EA_GOODCUTOFF itself: `ja` not taken
    'ea30-cutoff': dict(ea=30),
    # --- high arm (m_nEnemyAlly > 30): stores EA_ENEMY 255 ---
    'ea31': dict(ea=31),
    'ea61': dict(ea=61),
    # BYTE, unsigned compare on both sides: 127/128 is no boundary
    'ea127': dict(ea=127),
    'ea128': dict(ea=128),
    'ea199': dict(ea=199),
    'ea254': dict(ea=254),
    # -1 as a BYTE is 255, still the high arm
    'ea255': dict(ea=255),
}
