"""0x583E60 CLUAConsole::ResolveCommand -- 15-word encoded match table.

Body (635 bytes, 0x583E60-0x5840DA; docs/evidence/583E60.md): thiscall,
ecx = console; one by-value CString param (caller-made object copy,
callee-cleans `ret 4` at 0x5840D8). field_4 = sWord via
CString::operator= 0x7FCD07 @0x583E89; a stack copy (copy ctor 0x7FC98F
@0x583E9A) goes through the scrambler EncodeCommandWord 0x5844E0
@0x583EA6 -- in-place (ch+8)*2 per char via CString::SetAt 0x7FD114 --
and the encoded result lands in a local via a second 0x7FCD07
@0x583EB5 (the by-value return's copy ctor / param dtor are the
compiler traffic inside 0x5844E0). Then a 15-arm strcmp chain (CRT
strcmp 0x7E7A54) over baked literal pointers 0x8AF644..0x8AF6F0 writes
field_0 = command id; a miss sets field_0 = -1 @0x5840AB and calls
CommandNotFound 0x584320 @0x5840B3 (ecx = console; prints on the live
world screen, so stubbed). Input words are pre-uppercase: the
dispatcher (0x5838A0) uppercases before calling; ResolveCommand does
not.

Mechanism stubs (c42aba0 idiom): ALL CString copy/dtor traffic is
stubbed on both sides under the same names -- operator= and copy ctor
are pointer stores ([ecx] = [arg0]), the dtor a no-op. The vanilla
helper bodies hit the KERNEL32 InterlockedIncrement/Decrement IAT
slots, whose file-image values are exe-local junk (see task-103b
report 0x409090), so they can never run natively. EncodeCommandWord,
SetAt and strcmp themselves run NATIVE on both sides: fixture blobs
are CStringData-shaped (nRefs=1 at -12, nDataLength at -8, nAllocLength
at -4, chars at 0) so SetAt's CopyBeforeWrite sees nRefs==1 and edits
in place; the stubbed copies alias the one blob identically on both
sides and no allocation ever runs.

Ours-only inline_ok import stubs support our compat literal ctor
(malloc -> bump_new, memcpy -> copy, strlen) inside ours'
EncodeCommandWord("LITERAL"): our port re-encodes each literal at run
time -- equivalent because the scrambler is injective over the letter
range (src/CLUAConsole.cpp) -- where the exe strcmps baked bytes.
Waived as inline_ok so the compared call streams still match.

Observable state: field_0 = the id (or -1), field_4 = the param CString
data pointer, and the blob bytes (encoded in place through the aliased
copies, same on both sides). Recorded calls: CommandNotFound on miss
sets only.
"""

import struct

CASE = {
    'name': 'CLUAConsole::ResolveCommand',
    'short': 'ResolveCommand',
    'exe': 0x583E60,
    'ours': 'CLUAConsole::ResolveCommand',
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': ('field_0', 'field_4'),
    'field_mapped': True,
    'extra': {
    'entry_orig': 0x583E60,
    'entry_ours': ('map', '?ResolveCommand@CLUAConsole@@QAEXVCString@@@Z'),
    'opass_orig': 0x7FCD07,   # CString::operator=(const CString&)
    'opass_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    'cc_orig': 0x7FC98F,      # CString::CString(const CString&)
    'cc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
    'dtor_orig': 0x7FCC1A,    # CString::~CString
    'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    'cnf_orig': 0x584320,     # CLUAConsole::CommandNotFound
    'cnf_ours': ('map', '?CommandNotFound@CLUAConsole@@QAEXXZ'),
    # ours-only: compat literal ctor allocation/copy support
    'malloc_ours': ('import', 'malloc'),
    'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, LIST_SCRATCH, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)                    # zeroed CLUAConsole
    word = inp['word']
    blob = blk_alloc(12 + len(word) + 1)      # CStringData + chars + NUL
    # The exe treats its param slot as the CString object itself: the
    # operator= / copy-ctor stubs deref the arg, so pushing the slot VALUE
    # (blob + 12, i.e. m_pchData) is what feeds field_4, the EncodeCommandWord
    # param copy and the strcmp local with the blob pointer.  (A 'ref' arg
    # would leave the address of a second, empty object in the chain and the
    # scrambler would read its length as <= 0 -- every set misses.)
    m = Machine(side, pe, addrs['entry_' + side], 'thiscall', this, 0x40,
                [('sWord', blob + 12, 4, 'ref')])
    m.uc.mem_write(blob, struct.pack('<iii', 1, len(word), len(word)))
    m.uc.mem_write(blob + 12, word)

    # CString helper mechanism stubs, same names both sides.
    m.add_stub({'name': 'CString::operator=(const CString&)',
                'kind': 'code', 'addr': addrs['opass_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True})
    m.add_stub({'name': 'CString::CString(const CString&)',
                'kind': 'code', 'addr': addrs['cc_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'action': 'assign_ecx', 'deref': True,
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString',
                'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0},
                'inline_ok': True})
    # miss arm's report callee (prints on the live world screen)
    m.add_stub({'name': 'CLUAConsole::CommandNotFound',
                'kind': 'code', 'addr': addrs['cnf_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    if side == 'ours':
        # our compat CString(const char*) for the per-arm literal temps;
        # vanilla's literals are baked pointers, never constructed.  The
        # temps land on the dropped stack lane (the list_init scaffolding
        # idiom): vanilla has no matching writes to compare against.
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0,
                    'default': {'ret': LIST_SCRATCH},
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # hit arms: first, second, middle, late, longest-last of the chain
    'set1-firstaid': dict(word=b'FIRSTAID', expect=0xC),
    'set2-hans': dict(word=b'HANS', expect=0xD),
    'set3-addgold': dict(word=b'ADDGOLD', expect=0x10),
    'set4-createitem': dict(word=b'CREATEITEM', expect=0x15),
    'set5-enablecheatkeys': dict(word=b'ENABLECHEATKEYS', expect=0x18),
    'set6-setchapter': dict(word=b'SETCHAPTER', expect=0x25),
    'set7-jeffkdefends': dict(word=b'JEFFKDEFENDS', expect=0x27),
    # the eight arms no earlier set reached (literals read back from the exe
    # image at 0x8AF658/68/74/A0/AC/B8/C8/E0 and unscrambled ch=b//2-8)
    'set10-midas': dict(word=b'MIDAS', expect=0xE),
    'set11-addspell': dict(word=b'ADDSPELL', expect=0x11),
    'set12-checkvar': dict(word=b'CHECKVAR', expect=0x12),
    'set13-explorearea': dict(word=b'EXPLOREAREA', expect=0x19),
    'set14-movetoarea': dict(word=b'MOVETOAREA', expect=0x1A),
    'set15-setcurrentxp': dict(word=b'SETCURRENTXP', expect=0x1C),
    'set16-setglobal': dict(word=b'SETGLOBAL', expect=0x1D),
    'set17-jeffkattacks': dict(word=b'JEFFKATTACKS', expect=0x26),
    # unknown word: full chain walk, field_0 = -1 + CommandNotFound
    'set8-unknown': dict(word=b'NOPE', expect=-1),
    # empty word: zero-length scrambler pass, still a miss
    'set9-empty': dict(word=b'', expect=-1),
}
