"""0x5A79E0 FUN_005a79e0(src, dst) -- GAM party entry shuffle GAMEV2.0 -> 2.1

Evidence docs/evidence/5A79E0.md: a pure byte shuffle of one 2.0 party
entry (max read byte 0x180) into a 2.1 entry (max write byte 0x220) --
a fixed series of fixed-offset dword/word copies plus inlined loops of
0x18, 6, 8, 8, 8, 8 and 8 dwords.  No reads beyond 0x180, no writes
beyond 0x220; bytes past 0x220 stay as the caller's buffer had them.
Vanilla is a cdecl static (no ECX use, caller-cleans); ours is the
file-local sub_5A79E0 in src/CInfGame.cpp (one memcpy per original
copy/loop), called from CInfGame::Unmarshal 0x5A81F7/0x5A8869.

The case fills the source with a per-set byte pattern, poisons the
whole destination with 0xC3, and compares final destination state over
the full 0x400 block -- the untouched 0x220..0x400 tail pins the
no-over-copy property, and the poison pins every write as an observed
write.  A memcpy-per-copy ours must reproduce the exe byte-for-byte.

Expected behaviour is the exe's shuffle itself: the original game file
has no GAMEV2.0 entries (evidence exemption), so emulation is the only
way this code path can be measured at all.  Returns 'void'.

Vanilla body: 0x5A79E0.  Ours: mangled map name ?sub_5A79E0@@YAXPBEPAE@Z
(cdecl static); ours' memcpys go through the CRT import, stubbed as a
copy IAT call.
"""

CASE = {
    'name': 'FUN_005a79e0',
    'short': 'GAM20to21 shuffle',
    'exe': 0x5A79E0,
    'ours': ('map', '?sub_5A79E0@@YAXPBEPAE@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 16,                             # cdecl: dummy, never read
    'members': (),
    'field_mapped': False,
    'extra': {'memcpy_ours': ('import', 'memcpy')},
    'returns': 'void',
}

PATTERNS = {
    'set1-distinct': lambda: bytes(((i * 7 + 0x31) & 0xFF) for i in range(0x400)),
    'set2-zeros':    lambda: bytes(0x400),
    'set3-ff':       lambda: bytes([0xFF]) * 0x400,
}


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import Machine, blk_alloc
    machine.BLK_PTR[0] = machine.BLK_LO          # same addresses on both sides
    this = blk_alloc(16)
    src = blk_alloc(0x400)
    dst = blk_alloc(0x400)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 16,
                [('src', src, 0x400, 'ref'), ('dst', dst, 0x400, 'ref')])
    m.set_arg('src', 0, PATTERNS[inp['pattern']]())
    m.set_arg('dst', 0, b'\xC3' * 0x400)         # poison: every write must show
    if side != 'orig':                           # ours calls CRT memcpy
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpy_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-distinct': dict(pattern='set1-distinct'),
    'set2-zeros':    dict(pattern='set2-zeros'),
    'set3-ff':       dict(pattern='set3-ff'),
}
