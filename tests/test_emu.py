"""Tests for tools/emu/layout.py and the tools/emu/cases/* module contract.

Run from the repository root: python3 -I tests/test_emu.py

Everything here runs on the stdlib alone: header and PDB parsing go against
the small text fixtures under tests/fixtures/emu/, the PDB cache is exercised
with a stubbed llvm-pdbutil, and case modules are only imported (they import
machine.py, which needs Unicorn, inside build()).  The one Unicorn-needing
test skips cleanly unless run with the emulation venv's python
($IWD2R_HOME/emu-venv/bin/python, made by tools/emu/setup.sh).
"""

import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
EMU = ROOT / 'tools' / 'emu'
FIX = Path(__file__).resolve().parent / 'fixtures' / 'emu'
sys.path.insert(0, str(EMU))
sys.path.insert(1, str(ROOT / 'tools'))

import layout                                               # noqa: E402
import sweep                                                # noqa: E402
import struct                                               # noqa: E402
import g2                                                   # noqa: E402
import winhome                                              # noqa: E402
import lint_addresses                                       # noqa: E402


HEADER = (FIX / 'emu_shapes.h').read_text()
PDB_TEXT = (FIX / 'types_emu.txt').read_text()

EXE_OFF_TFOO = {            # from the /* XXXX */ comments, pack(2)
    'm_flags': 0x0, 'm_barShort': 0x4,          # TBar base-relative, shifted
    'm_tag': 0x8, 'm_count': 0xA, 'm_bytes': 0xE, 'm_bar': 0x12,
    'm_exeOnly': 0x16, 'm_nester': 0x1E, 'm_kind': 0x2A,
}
OURS_TFOO = {               # from the PDB, natural alignment
    'm_flags': (0x0, 4), 'm_barShort': (0x4, 2),
    'm_tag': (0x8, 1), 'm_count': (0xC, 4), 'm_bytes': (0x10, 4),
    'm_bar': (0x14, 4), 'm_pdb_only': (0x18, 2), 'm_kind': (0x1C, 4),
    'm_nester': (0x20, 16),
}


class HeaderParseTests(unittest.TestCase):
    """exe-side parsing of the /* XXXX */ offset comments."""

    def test_parse_header_classes(self):
        recs = layout.parse_header_classes(HEADER)
        self.assertEqual(recs['TBar']['bases'], [])
        self.assertEqual(recs['TFoo']['bases'], ['TBar'])
        self.assertTrue(recs['TFoo']['virtual'])
        self.assertEqual(                                     # methods/statics dropped
            [(hex(o), t, n, d) for o, t, n, d in recs['TFoo']['members']],
            [(hex(0x8), 'char', 'm_tag', []),
             (hex(0xA), 'int', 'm_count', []),
             (hex(0xE), 'char', 'm_bytes', ['4']),
             (hex(0x12), 'TBar*', 'm_bar', []),
             (hex(0x16), 'RESID', 'm_exeOnly', []),
             (hex(0x1E), 'TNester', 'm_nester', []),
             (hex(0x2A), 'TFooKind', 'm_kind', [])])

    def test_exe_offsets_flat(self):
        err = io.StringIO()          # m_kind's type is unknown by design
        with redirect_stderr(err):
            got = layout.exe_offsets(HEADER, 'TFoo')
        self.assertEqual(got, EXE_OFF_TFOO)
        self.assertIn("unknown member type 'TFooKind'", err.getvalue())

    def test_exe_offsets_base_from_other_header(self):
        """The base lives in another header, pulled via the `headers` index."""
        foo = HEADER[HEADER.index('class TFoo'):]
        with redirect_stderr(io.StringIO()):
            got = layout.exe_offsets(foo, 'TFoo', headers={'TBar': HEADER})
        self.assertEqual(got, EXE_OFF_TFOO)

    def test_exe_offsets_missing_base_warns_not_raises(self):
        """A base with no header (MFC CObject, template bases) is assumed
        empty; derived members keep their absolute comments."""
        bar = HEADER[:HEADER.index('class TFoo')]
        foo = 'class TDeep : public TMissing {\npublic:\n' \
              '    /* 0010 */ int m_deep;\n};\n'
        err = io.StringIO()
        with redirect_stderr(err):
            got = layout.exe_offsets(foo + bar, 'TDeep', headers={'TBar': HEADER})
        self.assertEqual(got, {'m_deep': 0x10})
        self.assertIn("base 'TMissing' has no header", err.getvalue())

    def test_exe_class_size_pack2(self):
        recs = layout.parse_header_classes(HEADER)
        resolve = lambda n: recs.get(n)
        # TBar: virtual (vfptr 4) + m_flags 4 + m_barShort 2, pack(2) -> 6
        self.assertEqual(layout.exe_class_size(recs['TBar'], resolve, str), 6)


class PdbParseTests(unittest.TestCase):
    """our-side parsing of `llvm-pdbutil dump -types` output."""

    @classmethod
    def setUpClass(cls):
        cls.table = layout._parse_pdb_types(PDB_TEXT)

    def test_forward_ref_loses_to_definition(self):
        self.assertEqual(self.table['classes']['TBar'], 0x1003)

    def test_our_flat_offsets_and_sizes(self):
        """LF_INDEX continuations, LF_BCLASS shifts, inline basic types,
        LF_POINTER/LF_ARRAY/LF_ENUM sizes."""
        err = io.StringIO()
        with redirect_stderr(err):
            flat = layout._our_flat(self.table, 'TFoo', str)
        self.assertEqual({n: (o, s) for n, o, s in flat}, OURS_TFOO)
        self.assertEqual(err.getvalue(), '')

    def test_tsize_forward_class_resolves_by_name(self):
        self.assertEqual(layout._tsize(self.table, 0x1002, str), 8)   # fwd TBar
        self.assertEqual(layout._tsize(self.table, 0x1007, str), 4)   # enum
        self.assertEqual(layout._tsize(self.table, 0x1000, str), 4)   # pointer
        self.assertEqual(layout._tsize(self.table, 0x1006, str), 4)   # array

    def test_duplicate_full_records_pick_highest_index(self):
        """Stale TUs leave SEVERAL full LF_CLASS records for one name; the
        PDB type stream is append-only, so the linked codegen follows the
        HIGHEST index (CBaldurChitin: five full records, live = 0x1C5F5
        sizeof 20368 with m_cMessageHandler 18896 = the exe's six
        `lea eax,[ecx+0x49d0]` sites; the old first-wins setdefault picked
        the dead 17860 record and mis-seeded every chitin-anchored case).
        The stale record sits LAST in this dump text, so both first-wins
        and last-seen-wins would pick 0x2002 -- 0x2004 must win on index,
        not position.  A forward reference also resolves through the same
        pick (_tsize by name -> the newest sizeof)."""
        text = (
            "    0x2000 | LF_CLASS [size = 60] `TDup`\n"
            "             unique name: `.?AVTDup@@`\n"
            "             vtable: <no type>, base list: <no type>, field list: <no type>\n"
            "             options: forward ref (-> 0x2004), sizeof 0\n"
            "    0x2004 | LF_CLASS [size = 92] `TDup`\n"
            "             unique name: `.?AVTDup@@`\n"
            "             vtable: <no type>, base list: <no type>, field list: 0x2003\n"
            "             options: has unique name, sizeof 12\n"
            "    0x2003 | LF_FIELDLIST [size = 48]\n"
            "             - LF_MEMBER [name = `m_new`, Type = 0x0074 (int), offset = 0, attrs = public]\n"
            "             - LF_MEMBER [name = `m_tail`, Type = 0x0074 (int), offset = 4, attrs = public]\n"
            "    0x2002 | LF_CLASS [size = 92] `TDup`\n"
            "             unique name: `.?AVTDup@@`\n"
            "             vtable: <no type>, base list: <no type>, field list: 0x2001\n"
            "             options: has unique name, sizeof 8\n"
            "    0x2001 | LF_FIELDLIST [size = 36]\n"
            "             - LF_MEMBER [name = `m_old`, Type = 0x0074 (int), offset = 0, attrs = public]\n"
        )
        table = layout._parse_pdb_types(text)
        self.assertEqual(table['classes']['TDup'], 0x2004)
        self.assertEqual(layout._tsize(table, 0x2000, str), 12)   # via the pick
        err = io.StringIO()
        with redirect_stderr(err):
            flat = layout._our_flat(table, 'TDup', str)
        self.assertEqual({n: (o, s) for n, o, s in flat},
                         {'m_new': (0, 4), 'm_tail': (4, 4)})
        self.assertEqual(err.getvalue(), '')


class FieldMapTests(unittest.TestCase):
    """the exe <-> ours join."""

    def test_field_map_join(self):
        table = layout._parse_pdb_types(PDB_TEXT)
        with mock.patch.object(layout, 'load_pdb_types', return_value=table):
            fm = layout.field_map('TFoo', FIX, FIX / 'types_emu.txt', verbose=False)
        expected = {}
        for eo, oo, n in [(0x0, 0x0, 4), (0x4, 0x4, 2), (0x8, 0x8, 1),
                          (0xA, 0xC, 4), (0xE, 0x10, 4), (0x12, 0x14, 4),
                          # m_nester 0x1E->0x20: k_flags bytes, n_a, k_nest
                          # padding bytes, then TNest.n_b through the nested
                          # join (ours' n_pad pushed n_b from intra 4 to 8)
                          (0x1E, 0x20, 4), (0x22, 0x24, 1), (0x23, 0x25, 3),
                          (0x26, 0x2C, 4)]:
            for i in range(n):
                expected[eo + i] = oo + i
        self.assertEqual(fm.map, expected)          # byte-granular, drifted
        self.assertEqual(fm.exe_only, ['m_exeOnly'])
        self.assertEqual(fm.ours_only, ['m_pdb_only'])
        self.assertNotIn(0x1A, fm.map)              # m_kind: exe size unknown
        # the nested join: flat positional would map TNest.n_b onto ours'
        # n_pad (0x26->0x28) instead of its true offset
        self.assertEqual(fm.map[0x26], 0x2C)
        self.assertEqual(fm.map[0x22], 0x24)        # n_a, covered by both
        # k_nest is typed through the forward reference 0x1014 in the
        # fixture: the join had to resolve it to the definition 0x1011 --
        # on the raw fwdref _our_flat yields nothing and every nested byte
        # silently degrades to the positional bridge (this assert is that
        # regression: 0x26 would come out 0x28 again)

    def test_field_map_derived_wins_collision(self):
        """A derived block re-documenting bytes the base block also claims
        must win them: the derived comment is the authoritative layout for
        the class (0x52CCE0 CProjectileExploding m_strikeRange 02A0 over
        CProjectileBAM field_2A0).  The old single-pass setdefault join ran
        bases first, let field_8 claim 0x8->0x6, and the derived member
        silently degraded to the wrong bridge."""
        table = layout._parse_pdb_types(PDB_TEXT)
        with mock.patch.object(layout, 'load_pdb_types', return_value=table):
            fm = layout.field_map('TDrift', FIX, FIX / 'types_emu.txt',
                                  verbose=False)
        expected = {0x0 + i: 0x0 + i for i in range(6)}        # TBase head
        expected.update({0x8: 0x8, 0x9: 0x9})                  # m_over, not field_8
        expected.update({0xC + i: 0xC + i for i in range(4)})  # m_tail
        self.assertEqual(fm.map, expected)


class CacheTests(unittest.TestCase):
    """the $XDG_CACHE_HOME/iwd2r/emu cache: key, hit, version invalidation."""

    def test_cache_path_keyed_by_size_and_mtime(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
                pdb = Path(tmp) / 'fake.pdb'
                pdb.write_bytes(b'x' * 10)
                st = pdb.stat()
                p = layout._cache_path(pdb)
                self.assertEqual(p.parent, Path(tmp) / 'iwd2r' / 'emu')
                self.assertEqual(p.name, f'types-{st.st_size}-{int(st.st_mtime)}.json')

    def test_cache_hit_skips_pdbutil(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
                pdb = Path(tmp) / 'fake.pdb'
                pdb.write_bytes(b'x')
                cache = layout._cache_path(pdb)
                cache.parent.mkdir(parents=True)
                cache.write_text(json.dumps({'_v': layout.CACHE_VERSION,
                                             'classes': {'TFoo': 0x1008}}))
                boom = mock.Mock(side_effect=AssertionError('pdbutil ran'))
                with mock.patch.object(layout.subprocess, 'run', boom):
                    table = layout.load_pdb_types(pdb)
                self.assertEqual(table['classes'], {'TFoo': 0x1008})

    def test_version_mismatch_invalidates_and_rewrites(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
                pdb = Path(tmp) / 'fake.pdb'
                pdb.write_bytes(b'x')
                cache = layout._cache_path(pdb)
                cache.parent.mkdir(parents=True)
                cache.write_text(json.dumps({'_v': layout.CACHE_VERSION - 1}))
                done = subprocess.CompletedProcess([], 0, stdout=PDB_TEXT)
                with mock.patch.object(layout.subprocess, 'run',
                                       mock.Mock(return_value=done)) as ran:
                    table = layout.load_pdb_types(pdb)
                    self.assertEqual(ran.call_count, 1)
                    layout.load_pdb_types(pdb)          # now served from cache
                    self.assertEqual(ran.call_count, 1)
                self.assertEqual(table['_v'], layout.CACHE_VERSION)
                self.assertEqual(table['classes']['TFoo'], 0x1008)
                self.assertEqual(json.loads(cache.read_text())['_v'],
                                 layout.CACHE_VERSION)


class DataSymbolTests(unittest.TestCase):
    """file-scope statics: the S_LDATA32 dump parse (DECIMAL addr!), TU-local
    keying, cache roundtrip, and our_data_symbols' loud ambiguity."""

    # llvm-pdbutil-18 `dump -symbols` shape: `Mod N | \`obj path\`:` headers,
    # S_LDATA32 records with an `addr =` continuation line (real storage) or
    # without one (register/local -- skipped).  addr is section:offset,
    # both DECIMAL.
    DUMP_TEXT = (
        "Mod 1 | `C:\\build\\CSwitchCDStatus.obj`:\n"
        "    12 | S_LDATA32 [size = 20] `s_nPanelX`\n"
        "             addr = 0003:5544\n"
        "Mod 2 | `C:\\build\\nameMangler.obj`:\n"
        "    13 | S_LDATA32 [size = 4] `s_count`\n"
        "             addr = 0003:100\n"
        "Mod 3 | `C:\\build\\other.obj`:\n"
        "    14 | S_LDATA32 [size = 4] `s_count`\n"
        "             addr = 0004:200\n"
        "    15 | S_LDATA32 [size = 4] `s_reg`\n"
        "             kind: register, flags: none\n"
    )

    def _load(self, tmp):
        """load_pdb_data_symbols with the dump stubbed; returns (syms, ran)."""
        with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
            pdb = Path(tmp) / 'fake.pdb'
            pdb.write_bytes(b'x')
            done = subprocess.CompletedProcess([], 0, stdout=self.DUMP_TEXT)
            with mock.patch.object(layout.subprocess, 'run',
                                   mock.Mock(return_value=done)) as ran:
                syms = layout.load_pdb_data_symbols(pdb)
                layout.load_pdb_data_symbols(pdb)   # second: served from cache
            return syms, ran

    def test_parse_decimal_addr_tu_local_keying(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            syms, ran = self._load(tmp)
            self.assertEqual(ran.call_count, 1)     # cache hit on the second
            # DECIMAL, not hex: 0003:5544 is 5544, never 0x5544 -- the
            # s_nPanelX VA 0xEA55A8 was verified against compiled code.
            self.assertEqual(
                syms,
                {('CSwitchCDStatus', 's_nPanelX'): (3, 5544),
                 ('nameMangler', 's_count'): (3, 100),
                 ('other', 's_count'): (4, 200)})
            # key check: TU-local names collide under one key only when the
            # SAME TU's linker-folded duplicate records collapse.
            self.assertNotIn('s_reg', {n for _m, n in syms})

    def test_identical_duplicate_storage_collapses(self):
        """The same TU listed twice with the same storage (a linker-folded
        section keeps both records) collapses to one entry under its
        (stem, name) key; a DIFFERENT TU's same-named static is a separate
        TU-local record and must NOT collapse."""
        import tempfile
        dup = ("Mod 1 | `C:\\a\\twin.obj`:\n"
               "     1 | S_LDATA32 [size = 4] `s_two`\n"
               "             addr = 0003:40\n"
               "     2 | S_LDATA32 [size = 4] `s_two`\n"
               "             addr = 0003:40\n"
               "Mod 2 | `C:\\a\\twin2.obj`:\n"
               "     3 | S_LDATA32 [size = 4] `s_two`\n"
               "             addr = 0003:40\n")
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
                pdb = Path(tmp) / 'fake.pdb'
                pdb.write_bytes(b'x')
                done = subprocess.CompletedProcess([], 0, stdout=dup)
                with mock.patch.object(layout.subprocess, 'run',
                                       mock.Mock(return_value=done)):
                    syms = layout.load_pdb_data_symbols(pdb)
            self.assertEqual(sorted(syms), [('twin', 's_two'),
                                            ('twin2', 's_two')])

    # Section numbering is 1-based over the section table; the real build's
    # .data sits at index 3, rva 0xEA4000 (s_nPanelX = 0x400000 + 0xEA4000
    # + 0x15A8, verified against the compiled Init).
    FAKE_PE_SECTIONS = [('.text', 0x1000), ('.rdata', 0x8C7000),
                        ('.data', 0xEA4000), ('.idata', 0xF10000)]

    def _our(self, tmp, names, module=None):
        class FakePe:
            image_base = 0x400000
            sections = DataSymbolTests.FAKE_PE_SECTIONS
        with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
            with mock.patch.object(layout, 'load_pdb_data_symbols',
                                   mock.Mock(return_value={
                                       ('CSwitchCDStatus', 's_nPanelX'):
                                           (3, 5544),
                                       ('nameMangler', 's_count'): (3, 100),
                                       ('other', 's_count'): (4, 200)})):
                return layout.our_data_symbols(Path(tmp) / 'fake.pdb',
                                               FakePe(), names, module=module)

    def test_our_data_symbols_resolves_va(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            va = self._our(tmp, 's_nPanelX')
            # image_base 0x400000 + .data rva 0xEA4000 + offset 5544.
            self.assertEqual(va, 0x400000 + 0xEA4000 + 5544)
            both = self._our(tmp, ['s_nPanelX'])
            self.assertEqual(both, {'s_nPanelX': va})

    def test_our_data_symbols_module_tiebreak(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self._our(tmp, 's_count', module='nameMangler'),
                             0x400000 + 0xEA4000 + 100)
            self.assertEqual(self._our(tmp, 's_count', module='other'),
                             0x400000 + 0xF10000 + 200)

    def test_our_data_symbols_ambiguous_bare_name_raises(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError) as cm:
                self._our(tmp, 's_count')
            self.assertIn('pass module=', str(cm.exception))
            with self.assertRaises(KeyError) as cm2:
                self._our(tmp, 's_count', module='nowhere')
            self.assertIn('no S_LDATA32 storage record', str(cm2.exception))

    def test_our_data_symbols_section_out_of_range(self):
        import tempfile
        bad = {('x', 's_bad'): (9, 0)}
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict('os.environ', {'XDG_CACHE_HOME': tmp}):
                with mock.patch.object(layout, 'load_pdb_data_symbols',
                                       mock.Mock(return_value=bad)):
                    with self.assertRaises(KeyError) as cm:
                        layout.our_data_symbols(Path(tmp) / 'fake.pdb',
                                                mock.Mock(sections=[],
                                                          image_base=0),
                                                's_bad')
            self.assertIn('out of range', str(cm.exception))


class CaseContractTests(unittest.TestCase):
    """every tools/emu/cases/c*.py honors the runner's module contract.
    Needs no Unicorn: case modules import machine only inside build()."""

    REQUIRED = ('name', 'short', 'exe', 'ours', 'convention',
                'this_class', 'this_size', 'members', 'field_mapped',
                'extra', 'returns')
    BANNED = ('expect_rva', 'resolve')   # fix 2: resolution is by name, never pinned

    def _valid_spec(self, spec, name, key):
        """Address-spec shape (fix 2): int (vanilla literal / shared constant)
        | str (map name) | ('map'|'map?'|'import', name) | non-empty list of
        specs.  'map?' is the optional form for a header inline the build may
        not emit out of line: it resolves to None and the case skips the
        stub, so it is a legal spec wherever the case can handle None."""
        if isinstance(spec, (int, str)):
            return
        if (isinstance(spec, tuple) and len(spec) == 2
                and spec[0] in ('map', 'map?', 'import')
                and isinstance(spec[1], str)):
            return
        if isinstance(spec, list) and spec:
            for s in spec:
                self._valid_spec(s, name, key)
            return
        self.fail(f"{name}: {key}: bad address spec {spec!r}: int | str | "
                  '("map"|"map?"|"import", name) | [spec, ...]')

    # Cases named by the evidence row's address that enter somewhere else:
    # an arm inside a function, an SEH entry chunk, a vtable slot.
    ENTRY_ELSEWHERE = {
        'c4525cc': 0x44DC10,
        'c7a6895': 0x7A6840,
        'c848f48': 0x4536E0,
    }

    def test_case_file_names(self):
        """One lower-case c<address>.py per function: discover() reads the
        address in any case, but a file system may not."""
        for path in sorted((EMU / 'cases').glob('c*.py')):
            with self.subTest(case=path.name):
                self.assertRegex(path.name, r'^c[1-9a-f][0-9a-f]{5}\.py$')

    def test_case_modules(self):
        import run                                                   # tools/emu
        cases = run.discover(EMU / 'cases')
        self.assertGreaterEqual(len(cases), 3)
        # Blocked even under the emulation venv: a case that imports machine
        # at its top would otherwise pass there and fail in CI.
        no_machine = mock.patch.dict(sys.modules,
                                     {'machine': None, 'unicorn': None})
        for addr, name, path in cases:
            # A subTest each: one drifted case must not hide the others.
            with self.subTest(case=name):
                with no_machine:
                    mod = run.load_case(name, path)
                self._check_case(mod, name, addr)

    def _check_case(self, mod, name, addr):
        for key in self.REQUIRED:
            self.assertIn(key, mod.CASE, f'{name}: CASE[{key!r}]')
        for key in self.BANNED:
            self.assertNotIn(key, mod.CASE,
                             f'{name}: CASE[{key!r}] dropped by fix 2')
        self.assertEqual(mod.CASE['exe'], self.ENTRY_ELSEWHERE.get(name, addr),
                         f"{name}: CASE['exe'] is not the address in the file name")
        self._valid_spec(mod.CASE['ours'], name, "CASE['ours']")
        self.assertNotIsInstance(
            mod.CASE['ours'], int,
            f"{name}: CASE['ours'] must be a map name, not a build-pinned "
            'RVA (fix 2)')
        self.assertIn(mod.CASE['returns'], ('void', 'u8', 'u16', 'u32', 'ptr'),
                      f"{name}: CASE['returns'] must declare the EAX contract")
        self.assertIn(mod.CASE['convention'], ('thiscall', 'cdecl', 'stdcall'))
        self.assertIsInstance(mod.CASE['this_size'], int)
        if mod.CASE['convention'] == 'thiscall':
            self.assertGreater(mod.CASE['this_size'], 0)
        else:
            # cdecl and stdcall free-function cases pass no this at all (this_addr 0):
            # this_size 0 is the honest shape (c428ad0, c4ec350, c5844e0).
            self.assertGreaterEqual(mod.CASE['this_size'], 0)
        self.assertIsInstance(mod.CASE['members'], tuple)
        self.assertTrue(all(isinstance(m, str) for m in mod.CASE['members']))
        for key, spec in mod.CASE['extra'].items():
            self._valid_spec(spec, name, f'extra[{key!r}]')
            if key.endswith('_ours'):
                self.assertNotIsInstance(
                    spec, int,
                    f"{name}: extra[{key!r}]: ours-side addresses must be "
                    '("map"|"import", name) specs, not build-pinned literals '
                    '(fix 2)')
        self.assertIsInstance(mod.CASE.get('strings', []), list,
                              f"{name}: CASE['strings'] must be a list")
        for i, s in enumerate(mod.CASE.get('strings', ())):
            where = f"{name}: CASE['strings'][{i}]"
            self.assertIsInstance(s, dict, where)
            # The runner's contract (machine.py run_case validation):
            # {'orig', 'ours'} required, optional (lo, hi)
            # 'orig_span'/'ours_span' this-offset spans, and the
            # per-entry 'ours_shape' option (machine.py TSTRING_HDR) and the
            # per-entry bool 'keep_refcount' (the refcount byte ahead of the
            # chars stays in the compared write lists).
            self.assertTrue({'orig', 'ours'} <= set(s)
                            and set(s) <= {'orig', 'ours', 'orig_span',
                                           'ours_span', 'ours_shape',
                                           'keep_refcount'},
                            f'{where}: keys')
            self.assertIsInstance(s.get('keep_refcount', False), bool,
                                  f'{where}[keep_refcount]: bool')
            for k in ('orig', 'ours'):
                self.assertIsInstance(s[k], int, f'{where}[{k!r}]: this-offset')
                self.assertGreaterEqual(s[k], 4 if k == 'orig' else 0,
                                        f'{where}[{k!r}]: this-offset')   # m_pData >= +4
            for k in ('orig_span', 'ours_span'):
                if k in s:
                    self.assertEqual(len(s[k]), 2, f'{where}[{k!r}]: span')
                    self.assertTrue(all(isinstance(x, int) for x in s[k]),
                                    f'{where}[{k!r}]: span')
            self.assertLess(s['orig'] + 12, mod.CASE['this_size'],
                            f'{where}: the 16-byte TString must lie inside this')
        self.assertTrue(mod.SETS, f'{name}: SETS empty')
        self.assertTrue(callable(mod.build), f'{name}: build')


class MapMatchesTests(unittest.TestCase):
    """truth._map_matches resolves MSVC anonymous-namespace symbols by SHAPE:
    the per-build hash in ?A0x<8hex> must never be hard-coded in a case
    (c7c1d70 died on the next rebuild with a stale ?A0x578baf65).  Decorated
    requests wildcard every hash segment; friendly names optionally match the
    qualifier on the public.  Zero or several matches come back as found --
    run.py's map_addr turns either into a loud CaseError."""

    PUBLICS = {
        '??0CVidPolyEdgeCache@?A0x93688776@@QAE@XZ': 0x4467A0,
        '??0CVidPolyEdgeCacheEntry@?A0x93688776@@QAE@XZ': 0x4468B0,
        '??1CVidPolyEdgeCache@?A0x93688776@@UAE@XZ': 0x4468E0,
        '??_GCVidPolyEdgeCache@?A0x93688776@@UAEPAXI@Z': 0x446A40,
        '??_GCVidPolyEdgeCacheEntry@?A0x93688776@@UAEPAXI@Z': 0x446A70,
        '?Lock@CCriticalSection@@UAEHI@Z': 0x1234,
        '??0CCriticalSection@@QAE@XZ': 0x1200,
        '??1CCriticalSection@@UAE@XZ': 0x1210,
        '?GetFileName@CResFile@@UAE?AVCString@@XZ': 0x78A0F0,
    }

    def found(self, name):
        import truth
        return truth._map_matches(name, self.PUBLICS)

    def assert_one(self, name, rva):
        found = self.found(name)
        self.assertEqual({rva}, set(found), f'{name}: got {found}')

    def test_friendly_names_carrying_anon_qualifier(self):
        self.assert_one('CVidPolyEdgeCache::CVidPolyEdgeCache', 0x4467A0)
        self.assert_one('CVidPolyEdgeCache::~CVidPolyEdgeCache', 0x4468E0)
        self.assert_one('CVidPolyEdgeCacheEntry::CVidPolyEdgeCacheEntry',
                        0x4468B0)

    def test_stale_hash_decorated_requests_resolve(self):
        # hashes from two older builds; the current build carries 93688776
        self.assert_one('??0CVidPolyEdgeCache@?A0x578baf65@@QAE@XZ', 0x4467A0)
        self.assert_one('??1CVidPolyEdgeCache@?A0x80692f3d@@UAE@XZ', 0x4468E0)
        self.assert_one('??0CVidPolyEdgeCache@?A0x93688776@@QAE@XZ', 0x4467A0)

    def test_plain_names(self):
        self.assert_one('CCriticalSection::Lock', 0x1234)
        self.assert_one('CCriticalSection::CCriticalSection', 0x1200)
        self.assert_one('CCriticalSection::~CCriticalSection', 0x1210)
        self.assert_one('CResFile::GetFileName', 0x78A0F0)

    def test_unresolvable_shapes_return_empty(self):
        # a raw ??_G name without its hash clause matches nothing: the scalar
        # deleting destructor is a separate symbol and the hash-free shape is
        # not a friendly name -- such cases keep a current-build literal
        # (c7c0cf0's entrydtor_ours)
        self.assertEqual({}, self.found('??_GCVidPolyEdgeCache@@UAEPAXI@Z'))
        # no ??1 CVidPolyEdgeCacheEntry public exists (only its ??_G), so the
        # friendly destructor request of that class finds nothing
        self.assertEqual({}, self.found(
            'CVidPolyEdgeCacheEntry::~CVidPolyEdgeCacheEntry'))
        self.assertEqual({}, self.found('NoSuchClass::NoSuchMethod'))
        # a mismatching return/args clause must not leak in through the
        # wildcard: ?Lock has an H (u8) argument, not a full CString return
        self.assertEqual({}, self.found('CCriticalSection::~CVidPolyEdgeCache'))


class UnicornGatedTests(unittest.TestCase):
    """machine.py needs Unicorn, which lives only in the emulation venv: run
    with ~/.local/share/iwd2r/emu-venv/bin/python -I tests/test_emu.py.
    Skips cleanly otherwise."""

    def setUp(self):
        try:
            import unicorn                                        # noqa: F401
        except ImportError:
            self.skipTest('unicorn only in the emulation venv')

    def test_machine_imports_and_unicorn_runs(self):
        import machine
        for name in ('IMAGE_BASE', 'STACK_LO', 'BLK_LO', 'RET_MAGIC'):
            self.assertIsInstance(getattr(machine, name), int)
        # Restated by the cases that name their stub pockets at module level.
        for path in (EMU / 'cases').glob('c*.py'):
            m = re.search(r'^STUB_PAGE = (0x[0-9A-Fa-f]+)', path.read_text(), re.M)
            if m:
                self.assertEqual(int(m.group(1), 16), machine.STUB_PAGE, path.name)
        self.assertEqual(set(machine.SENT), {'anim', 'shadow', 'vidcell'})
        from unicorn import Uc, UC_ARCH_X86, UC_MODE_32
        from unicorn.x86_const import UC_X86_REG_EAX
        base = machine.RET_MAGIC + 0x100000      # spare page, same machine map
        uc = Uc(UC_ARCH_X86, UC_MODE_32)
        uc.mem_map(base, 0x1000)
        uc.mem_write(base, b'\xb8\x05\x00\x00\x00')          # mov eax, 5
        uc.emu_start(base, base + 5)
        self.assertEqual(uc.reg_read(UC_X86_REG_EAX), 5)

    ORIG = Path.home() / '.local' / 'share' / 'iwd2r' / 'vanilla' / 'iwd2.exe'

    def test_stub_ret_ecx_and_rets_sequence(self):
        """ret:'ecx' hands back the caller's this; 'rets' scripts a per-call
        return sequence that exhausts to 0.  Drives _apply_stub directly."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EAX
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        esp = machine.ESP0 - 0x10
        m.uc.mem_write(esp, struct.pack('<I', machine.RET_MAGIC))
        m.uc.reg_write(UC_X86_REG_ESP, esp)
        m.uc.reg_write(UC_X86_REG_ECX, 0x1234)
        m.add_stub({'name': 'ctor', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'ret': 'ecx'})
        spec = m.stubs[machine.STUB_PAGE]
        m._apply_stub(spec)
        self.assertEqual(m.calls[-1][2], '0x00001234')       # logged ret = ECX
        self.assertEqual(m.uc.reg_read(UC_X86_REG_EAX), 0x1234)
        m.add_stub({'name': 'get', 'kind': 'code', 'addr': machine.STUB_PAGE + 0x10,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'rets': [7, 8]})
        spec2 = m.stubs[machine.STUB_PAGE + 0x10]
        rets = []
        for _ in range(3):
            m._apply_stub(spec2)
            rets.append(m.calls[-1][2])
        self.assertEqual(rets, ['0x00000007', '0x00000008', '0x00000000'])

    def test_stub_python_action_and_file_model(self):
        """A stub whose action is a Python function (lib_model.py): it does
        the work, records by content, or not at all when it returns None."""
        import struct
        import lib_model
        import machine
        from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        lib = lib_model.Lib(m, 'orig', {f'{k}_orig': lib_model.extra('cstring', 'cfile')[f'{k}_orig']
                                        for k in ('s_append_lit', 'f_open', 'f_read')},
                            files={'T\\a.are': b'hello'})
        m.entry_esp = machine.ESP0
        cell, obj, buf = (lib.frame_block(16) for _ in range(3))

        def call(name, ecx, *args):
            esp = machine.ESP0 - 0x40
            m.uc.mem_write(esp, struct.pack(f'<{len(args) + 1}I', machine.RET_MAGIC, *args))
            m.uc.reg_write(UC_X86_REG_ESP, esp)
            m.uc.reg_write(UC_X86_REG_ECX, ecx)
            m._apply_stub(m.stubs[lib_model.HELPERS[name][1][0]])
            self.assertEqual(m.uc.reg_read(UC_X86_REG_ESP), esp + 4 + 4 * len(args))
            return m.uc.reg_read(UC_X86_REG_EAX)

        lib.put(cell, b'T\\')
        call('s_append_lit', cell, lib.new_chars(b'A.ARE'))
        self.assertEqual(lib.get(cell), b'T\\A.ARE')
        self.assertTrue(m.calls[-1][3])                       # no effect: not compared
        self.assertEqual(call('f_open', obj, lib.u32(cell), 0x8000, 0), 1)
        self.assertEqual(m.calls[-1], ['f_open', [b'T\\A.ARE', '0x8000'], None, False])
        self.assertEqual(call('f_read', obj, buf, 8), 5)
        self.assertEqual(bytes(m.uc.mem_read(buf, 5)), b'hello')
        self.assertEqual(call('f_open', obj, lib.new_chars(b'T\\b.are'), 0, 0), 0)

    def test_stub_sized_writes(self):
        """'writes' / 'rets_writes' items may be (value, nbytes) for a
        sub-dword store: only the low nbytes land in memory and the
        recorded size is nbytes, so a short& out-param whose exe-side
        neighbours share the dword keeps them (the real callee's
        mov WORD PTR).  Plain ints stay 4-byte stores.  Drives
        _apply_stub directly, like the rets-sequence test."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        m.entry_esp = machine.ESP0            # start() sets it; needed for
        buf = machine.ESP0 - 0x100            # scratch below the entry frame
        m.add_stub({'name': 'shortout', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'writes': [(0, [(0xAABB, 2)])]}})
        m.add_stub({'name': 'dwordout', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x10,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'default': {'writes': [(0, [0x44332211])]}})
        m.add_stub({'name': 'seqout', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x20,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'rets': [1, 2],
                    'rets_writes': [[(0, [(0xBEEF, 2)])], [(0, [0xCAFED00D])]]})

        def call(addr):
            m.uc.mem_write(buf, b'\x11\x22\x33\x44\x55\x66\x77\x88')
            esp = machine.ESP0 - 0x10
            m.uc.mem_write(esp, struct.pack('<II', machine.RET_MAGIC, buf))
            m.uc.reg_write(UC_X86_REG_ESP, esp)
            m._apply_stub(m.stubs[addr])
            return bytes(m.uc.mem_read(buf, 8))

        self.assertEqual(call(machine.STUB_PAGE),
                         b'\xbb\xaa\x33\x44\x55\x66\x77\x88')     # low word only
        self.assertEqual(m.writes[-1], ('stack', -0x100, 2, 0xAABB))
        self.assertEqual(call(machine.STUB_PAGE + 0x10),
                         b'\x11\x22\x33\x44\x55\x66\x77\x88')     # full dword
        self.assertEqual(m.writes[-1], ('stack', -0x100, 4, 0x44332211))
        self.assertEqual(call(machine.STUB_PAGE + 0x20),          # rets_writes 1
                         b'\xef\xbe\x33\x44\x55\x66\x77\x88')
        self.assertEqual(m.writes[-1], ('stack', -0x100, 2, 0xBEEF))
        self.assertEqual(call(machine.STUB_PAGE + 0x20),          # call 2: dword
                         b'\x0d\xd0\xfe\xca\x55\x66\x77\x88')
        self.assertEqual(m.writes[-1], ('stack', -0x100, 4, 0xCAFED00D))

    def test_stub_arg_masks(self):
        """arg_masks compares a recorded call argument at its declared
        parameter width: a BYTE parameter pushed with garbage upper bits
        (the x86 ABI leaves them unspecified -- ours' `mov cl, [flag]` into
        an ECX that still holds a pointer, then `push ecx`) records as the
        byte.  Drives _apply_stub directly, like the ret:'ecx' test."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ECX, UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        esp = machine.ESP0 - 0x10
        m.uc.mem_write(esp, struct.pack('<III', machine.RET_MAGIC,
                                        0xDEADBEEF, 0x12001D00))
        m.uc.reg_write(UC_X86_REG_ESP, esp)
        m.uc.reg_write(UC_X86_REG_ECX, 0x1234)
        m.add_stub({'name': 'GetShare', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'arg_masks': [None, None, 0xFF], 'default': {'ret': 0}})
        m._apply_stub(m.stubs[machine.STUB_PAGE])
        self.assertEqual(m.calls[-1][1],
                         ['0x00001234', '0xdeadbeef', '0x00000000'])
        m.add_stub({'name': 'Assert', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x10,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'noreturn': True,
                    'arg_masks': [0xFF]})
        m.uc.mem_write(esp, struct.pack('<II', machine.RET_MAGIC, 0x12001D00))
        m._apply_stub(m.stubs[machine.STUB_PAGE + 0x10])
        self.assertEqual(m.terminated, ('Assert', ['0x00000000']))

    def test_stub_arg_dwords(self):
        """arg_dwords records what a pointer argument POINTS AT -- the dwords
        at [arg+off] -- after the pointer's own token or its arg_cstr text:
        the CVariable& of CNamedCreatureVariableHash::AddKey is a stack
        temp whose address says nothing, its name and value do (c4ec390).
        The pointee is recorded, so a differing one is a call DIFF."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'thiscall', machine.BLK_LO, 0x40, [])
        node = machine.ESP0 - 0x100            # scratch below the entry frame
        m.uc.mem_write(node, struct.pack('<40sI', b'JEFFK', 0x11223344))
        esp = machine.ESP0 - 0x10
        m.uc.mem_write(esp, struct.pack('<II', machine.RET_MAGIC, node))
        m.uc.reg_write(UC_X86_REG_ESP, esp)
        m.add_stub({'name': 'AddKey', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_cstr': [None, True], 'arg_dwords': {1: [0x28]},
                    'default': {'ret': 1}})
        m._apply_stub(m.stubs[machine.STUB_PAGE])
        self.assertEqual(m.calls[-1][1],
                         ['0x00000000', 'cstr:JEFFK->11223344'])

    def test_stub_strncpy_action(self):
        """action 'strncpy' copies the source up to its NUL and NUL-pads the
        rest of n, like the CRT, and returns dst: 'copy' would drag all n
        bytes of image past a short literal (c4ec390: ours' CVariable ctor
        strncpy(m_name, "", 0x20) beside a pointer table)."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_EAX, UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        m.entry_esp = machine.ESP0            # start() sets it; needed for
        buf = machine.ESP0 - 0x100            # scratch below the entry frame
        src = machine.ESP0 - 0x80
        m.uc.mem_write(src, b'ab\0\xff\xff')
        m.add_stub({'name': 'strncpy', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'strncpy'})
        esp = machine.ESP0 - 0x10
        m.uc.mem_write(esp, struct.pack('<IIII', machine.RET_MAGIC, buf, src, 8))
        m.uc.reg_write(UC_X86_REG_ESP, esp)
        m.uc.mem_write(buf, b'\x11' * 8)
        m._apply_stub(m.stubs[machine.STUB_PAGE])
        self.assertEqual(bytes(m.uc.mem_read(buf, 8)), b'ab\0\0\0\0\0\0')
        self.assertEqual(m.uc.reg_read(UC_X86_REG_EAX), buf)

    def test_stub_list_init_by_value_sentinel(self):
        """'list_init' builds the std::list a by-value callee returns: a
        sentinel node self-linked through its _Next/_Prev plus one linked
        node per planted value, with the list object's head/size dwords
        written at the side's own offsets.  The caller's end() test is
        `head->next == head`, which a zeroed or literal head can never
        satisfy -- 0x4A5C50/0x56A730/0x4C21E0 all walk the list 0x586220
        returns this way.  Drives _apply_stub directly, like the
        ret:'ecx' test."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ESP
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        m.entry_esp = machine.ESP0
        buf = machine.ESP0 - 0x100            # the caller's sret buffer
        m.uc.mem_write(buf, b'\xee' * 0x10)
        m.add_stub({'name': 'GetSpellResrefEffects', 'kind': 'code',
                    'addr': machine.STUB_PAGE, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': 'list_init',
                    'head_off': 4, 'size_off': 8,
                    'values': [0xAABBCCDD, 0x11223344]})
        m.add_stub({'name': 'GetSpellResrefEffects', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x10, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'action': 'list_init',
                    'head_off': 4, 'size_off': 8})

        def call(addr):
            esp = machine.ESP0 - 0x10
            m.uc.mem_write(esp, struct.pack('<II', machine.RET_MAGIC, buf))
            m.uc.reg_write(UC_X86_REG_ESP, esp)
            m._apply_stub(m.stubs[addr])
            head, size = struct.unpack('<II', m.uc.mem_read(buf + 4, 8))
            return head, size

        sent, size = call(machine.STUB_PAGE)
        first, last, _ = struct.unpack('<III', m.uc.mem_read(sent, 12))
        n0 = struct.unpack('<III', m.uc.mem_read(first, 12))
        n1 = struct.unpack('<III', m.uc.mem_read(last, 12))
        self.assertEqual(size, 2)
        self.assertEqual(n0, (last, sent, 0xAABBCCDD))     # sentinel <-> tail
        self.assertEqual(n1, (sent, first, 0x11223344))
        empty, esize = call(machine.STUB_PAGE + 0x10)
        self.assertEqual(esize, 0)
        self.assertEqual(struct.unpack('<II', m.uc.mem_read(empty, 8)),
                         (empty, empty))                      # self-referential

    def test_stub_live_string_scan_actions(self):
        """'strlen' / 'strchr' / 'strrchr' run the CRT scan over the LIVE
        emulated bytes: strlen hands back the length, strchr the FIRST
        match pointer, strrchr the LAST match pointer, both scanners 0 on
        no match.  A scripted ret could never serve -- the caller consumes
        the returned pointer (index = ret - buffer), and each side's CRT
        would return a pointer into its own buffer, so the scan must
        actually walk the bytes (c5efb60: exe in-image CRT vs ours' ucrt
        strchr/strrchr imports over the same fetched text).  Drives
        _apply_stub directly, like the ret:'ecx' test."""
        import struct
        import machine
        from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EAX
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        buf = machine.ESP0 - 0x200          # scratch below the entry frame
        m.uc.mem_write(buf, b'one.two.three\0')
        m.add_stub({'name': 'lstrlenA', 'kind': 'code', 'addr': machine.STUB_PAGE,
                    'conv': 'stdcall', 'nargs': 1, 'pop': 4, 'action': 'strlen'})
        m.add_stub({'name': 'strchr', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x10,
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'strchr'})
        m.add_stub({'name': 'strrchr', 'kind': 'code',
                    'addr': machine.STUB_PAGE + 0x20,
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'strrchr'})

        def call(addr, *args):
            esp = machine.ESP0 - 0x20
            m.uc.mem_write(esp, struct.pack('<I', machine.RET_MAGIC))
            for i, a in enumerate(args):
                m.uc.mem_write(esp + 4 + 4 * i, struct.pack('<I', a))
            m.uc.reg_write(UC_X86_REG_ESP, esp)
            m._apply_stub(m.stubs[addr])
            return m.uc.reg_read(UC_X86_REG_EAX)

        self.assertEqual(call(machine.STUB_PAGE, buf), 13)
        self.assertEqual(call(machine.STUB_PAGE + 0x10, buf, ord('.')), buf + 3)
        self.assertEqual(call(machine.STUB_PAGE + 0x20, buf, ord('.')), buf + 7)
        self.assertEqual(call(machine.STUB_PAGE + 0x10, buf, ord('z')), 0)
        self.assertEqual(call(machine.STUB_PAGE + 0x20, buf, ord('z')), 0)

    def test_preseed_heap_full_size_blob_survives_next_preseed(self):
        """A preseed_heap blob with len(content) == size keeps its LAST
        content byte once the next blob is preseeded: the refcount byte
        lives inside the reservation and the write pads to size+1, so the
        neighbour's refcount slot can never land on this block's final
        byte (previously _bump reserved exactly `size`, the size+1 write
        spilled the last byte onto the next 8-aligned block, and that
        block's refcount zeroed it -- c45c030's [objvt+0x1c] GetPos
        pointer lost its high byte exactly this way)."""
        import machine
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        m = machine.Machine('orig', machine.PeImage(self.ORIG), machine.STUB_PAGE,
                            'cdecl', machine.BLK_LO, 0x40, [])
        p1 = m.preseed_heap(8, b'\x11' * 8, 0)
        self.assertEqual(bytes(m.uc.mem_read(p1 + 7, 1)), b'\x11')
        p2 = m.preseed_heap(8, b'\x22' * 8, 0)
        self.assertEqual(bytes(m.uc.mem_read(p1 + 7, 1)), b'\x11')
        self.assertEqual(bytes(m.uc.mem_read(p2 - 1, 1)), b'\x00')
        self.assertEqual(bytes(m.uc.mem_read(p2, 8)), b'\x22' * 8)

    # ---- negative controls (task-73 fix 4) -----------------------------
    # Each control copies the i077 build's iwd2r.exe/iwd2r.map into a temp
    # dir (pdb symlinked), flips ONE byte inside a map-resolved function
    # body -- located by byte pattern, never by build-pinned offset -- and
    # expects the comparison component that byte feeds to go DIFF.  The
    # vanilla side always runs unpatched, so a control failing to DIFF
    # means the harness would miss real code drift.

    I077 = Path(winhome.WIN_HOME) / 'iwd2r-build-p3-wso-i077/build/windows-msvc-x86/RelWithDebInfo'

    def patched_ours(self, symbol, pattern, patch_off, new_byte, window):
        """Copy i077's iwd2r.exe/.map to a temp dir (pdb symlinked), find
        `pattern` in the map-resolved `symbol` body (exactly one hit within
        `window` bytes required) and overwrite byte `patch_off` of the hit."""
        import os
        import shutil
        import tempfile
        import machine
        if str(ROOT / 'tools') not in sys.path:
            sys.path.insert(0, str(ROOT / 'tools'))
        import truth
        if not (self.I077 / 'iwd2r.exe').is_file():
            self.skipTest(f'i077 build dir absent: {self.I077}')
        tmp = Path(tempfile.mkdtemp(prefix='emu-negctl-'))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        shutil.copy2(self.I077 / 'iwd2r.exe', tmp / 'iwd2r.exe')
        shutil.copy2(self.I077 / 'iwd2r.map', tmp / 'iwd2r.map')
        os.symlink(self.I077 / 'iwd2r.pdb', tmp / 'iwd2r.pdb')
        exe = tmp / 'iwd2r.exe'
        pe = machine.PeImage(exe)
        publics = truth.parse_map((tmp / 'iwd2r.map').read_text(errors='replace'))
        body_off = pe.foff(sorted(truth._map_matches(symbol, publics))[0])
        body = pe.data[body_off:body_off + window]
        hits, i = [], body.find(pattern)
        while i != -1:
            hits.append(i)
            i = body.find(pattern, i + 1)
        self.assertEqual(len(hits), 1,
                         f'{symbol}: expected one {pattern.hex()!r} hit in the '
                         f'body, got {[hex(body_off + h) for h in hits]}')
        data = bytearray(exe.read_bytes())
        data[body_off + hits[0] + patch_off] = new_byte
        exe.write_bytes(bytes(data))
        return tmp

    def run_patched(self, addr, tmp):
        """Run one case against the temp ours-dir; returns (exit, stdout)."""
        import run
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = run.main([addr, '--ours', str(tmp)])
        return rc, buf.getvalue()

    def test_negctl_ret_immediate(self):
        """(a) a return immediate feeds the ret component: ours' MaxSize is
        `mov eax, -3; ret` -- patch the immediate to -4 and the u32 return
        comparison must go DIFF."""
        tmp = self.patched_ours('?MaxSize@TString@@IBEIXZ',
                                b'\xb8\xfd\xff\xff\xff', 1, 0xFC, 0x10)
        rc, out = self.run_patched('45ea70', tmp)
        self.assertEqual(rc, 1, out)
        self.assertIn('ret orig=0xfffffffd ours=0xfffffffc (u32)', out)

    def test_negctl_this_store_offset(self):
        """(b) a this-store's displacement in a void function feeds the state
        component: retarget ours' Grow m_nRes store (mov [esi+0xC], edi)
        at +8 (m_nLen; the later m_nLen store wins there) so m_nRes is never
        written on ours.  The write-seq component fires too -- moving a
        store changes the sequence -- but the state comparison is the one
        under test."""
        tmp = self.patched_ours('?Grow@TString@@IAEXI@Z',
                                b'\x89\x7e\x0c', 2, 0x08, 0x100)
        rc, out = self.run_patched('44be10', tmp)
        self.assertEqual(rc, 1, out)
        self.assertIn('final-state diff', out)

    def test_negctl_pushed_call_arg(self):
        """(c) a pushed call argument feeds the calls component: ours'
        SetVidCell pushes 0 as CVidCell::CVidCell's third argument; patch
        the push immediate to 1.  The ctor stub is ret:'ecx' with no
        action, so the recorded argument is the ONLY thing that changes."""
        tmp = self.patched_ours('?SetVidCell@CProjectileBAM@@QAEXVCResRef@@@Z',
                                b'\x6a\x00', 1, 0x01, 0xD0)
        rc, out = self.run_patched('5295d0', tmp)
        self.assertEqual(rc, 1, out)
        self.assertIn('call diff', out)

    # ---- string lane (CASE['strings']) -----------------------------------
    # Two hand-assembled thiscall "ctors" stand in for the two builds.  Each
    # stores `text` into a string member in its own representation, then a
    # plain DWORD member at this+0x40, and returns this:
    #   orig  the exe's 16-byte TString at this+0x10: operator new[] (stubbed
    #         with the bump allocator, as the cases do) yields the block, the
    #         chars go behind its one refcount byte (0x44BE4B `lea eax,[esi+2]`
    #         = new char[nRes + 2]) and m_pData / m_nLen / m_nRes name it
    #         (0x5734C5 `mov edi,[ebx+4]`)
    #   ours  the 24-byte std::string at this+0x20, chars inline (_Myres 15),
    #         or on the heap behind ptr with _Myres 15 (the 0x573460 shape: a
    #         string first assigned into zeroed memory) or 31 (a long literal)

    STR_ORIG, STR_OURS, STR_FIELD = 0x14, 0x20, 0x40
    STR_LANE = [{'orig': STR_ORIG, 'ours': STR_OURS}]
    _pe = None

    def pe(self):
        import machine
        if not self.ORIG.exists():
            self.skipTest('original exe not present')
        if UnicornGatedTests._pe is None:
            UnicornGatedTests._pe = machine.PeImage(self.ORIG)
        return UnicornGatedTests._pe

    def string_ctor(self, side, text, field, shape='inline', nul=True, skip=False):
        import struct
        import machine
        STR_ORIG, STR_OURS, STR_FIELD = self.STR_ORIG, self.STR_OURS, self.STR_FIELD
        entry, new = machine.STUB_PAGE + 0x800, machine.STUB_PAGE
        m = machine.Machine(side, self.pe(), entry, 'thiscall', machine.BLK_LO, 0x80, [])
        mov_dword = lambda d, v: bytes([0xC7, 0x41, d]) + struct.pack('<I', v)   # [ecx+d8]
        eax_dword = lambda d, v: bytes([0xC7, 0x40, d]) + struct.pack('<I', v)    # [eax+d8]
        eax_byte = lambda d, v: bytes([0xC6, 0x40, d, v])
        le32 = lambda b: int.from_bytes(b, 'little')
        raw = text + (b'\0' if nul else b'')
        code = bytearray()
        if skip:                              # the "ctor" never touches the member
            m.uc.mem_write(entry, mov_dword(STR_FIELD, field) + b'\x8b\xc1\xc3')
            return m
        if side == 'orig':
            if not nul:                       # no NUL anywhere near: the scan must give up
                m.uc.mem_write(machine.HEAP_LO, b'\x7f' * 0x3000)
            m.add_stub({'name': 'operator new[]', 'kind': 'code', 'addr': new, 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'action': 'bump_new', 'inline_ok': True})
            code += b'\x68' + struct.pack('<I', 33)                     # push nRes + 2
            code += b'\xe8' + struct.pack('<i', new - (entry + len(code) + 5))
            code += b'\x83\xc4\x04\x40'                                # add esp,4; inc eax
            code += bytes([0x89, 0x41, STR_ORIG])                      # mov [ecx+14h], eax
            code += mov_dword(STR_ORIG + 4, len(text)) + mov_dword(STR_ORIG + 8, 31)
            whole = len(raw) - len(raw) % 4
            for i in range(0, whole, 4):                               # rep movsd
                code += eax_dword(i, le32(raw[i:i + 4]))
            for i in range(whole, len(raw)):                           # rep movsb tail
                code += eax_byte(i, raw[i])
        else:
            res = 31 if shape == 'heap31' else 15
            if shape != 'inline':
                m._bump(res + 1)                                       # operator new(res + 1)
            chars = machine.HEAP_LO + 0x1000 if shape != 'inline' else machine.BLK_LO + STR_OURS
            code += b'\xb8' + struct.pack('<I', chars)                 # mov eax, chars
            for i in range(0, len(raw), 4):                            # memcpy / inline fill
                code += eax_dword(i, le32(raw[i:i + 4].ljust(4, b'\0')))
            if shape != 'inline':
                code += bytes([0x89, 0x41, STR_OURS])                  # mov [ecx+20h], eax
            code += mov_dword(STR_OURS + 16, len(text)) + mov_dword(STR_OURS + 20, res)
        code += mov_dword(STR_FIELD, field) + b'\x8b\xc1\xc3'         # mov eax,ecx; ret
        m.uc.mem_write(entry, bytes(code))
        return m

    def run_string_lane(self, text_o=b'IStormX', text_u=b'IStormX', field_o=5, field_u=5,
                        shape='inline', nul=True, lane=True, skip_o=False, skip_u=False):
        import machine

        def build(side, _inp, _pe):
            if side == 'orig':
                return self.string_ctor(side, text_o, field_o, nul=nul, skip=skip_o)
            return self.string_ctor(side, text_u, field_u, shape, skip=skip_u)
        buf = io.StringIO()
        with redirect_stdout(buf):
            verdict = machine.run_case('string-lane', build, None, self.pe(), self.pe(),
                                       returns='ptr', strings=self.STR_LANE if lane else None)
        return verdict, buf.getvalue()

    def test_string_lane_equal_content_is_equal(self):
        """Same chars, different shape: EQUAL for every representation ours
        can hold -- inline, and on the heap behind ptr with _Myres 15 or 31
        (the bump_new zeroing of the TString block is logged in whole dwords
        past the block's end, and must drop with it).  Without the lane the
        very same runs are DIFF, so the lane is what reconciles them."""
        for shape, text in (('inline', b'IStormX'), ('heap15', b'IStormX'),
                            ('heap31', b'ARE_M04_' + b'x' * 12)):
            with self.subTest(shape=shape):
                verdict, out = self.run_string_lane(text_o=text, text_u=text, shape=shape)
                self.assertEqual(verdict, 'EQUAL', out)
                self.assertIn('(kept 1/1)', out)               # only the plain field is left
                bare, _ = self.run_string_lane(text_o=text, text_u=text, shape=shape, lane=False)
                self.assertEqual(bare, 'DIFF')

    def test_string_lane_content_differs_is_diff(self):
        """Different chars: DIFF, and the line names the lane and both
        contents.  A TString with no NUL within the bound cannot be decoded
        and is a DIFF too (orig=None), never a crash."""
        verdict, out = self.run_string_lane(text_u=b'IStormY')
        self.assertEqual(verdict, 'DIFF', out)
        self.assertIn("string 0x14/0x20: orig=b'IStormX' ours=b'IStormY'", out)
        verdict, out = self.run_string_lane(text_o=b'A' * 32, text_u=b'A' * 32,
                                            shape='heap31', nul=False)
        self.assertEqual(verdict, 'DIFF', out)
        self.assertIn("string 0x14/0x20: orig=None ours=b'" + 'A' * 32 + "'", out)

    def test_string_lane_other_field_still_differs(self):
        """The lane is not a mask: equal strings and a plain member that
        differs is still a DIFF, on the write-seq and final-state components."""
        verdict, out = self.run_string_lane(field_u=6)
        self.assertEqual(verdict, 'DIFF', out)
        self.assertIn('write-seq diff', out)
        self.assertIn('final-state diff', out)
        self.assertNotIn('string 0x14/0x20', out)

    def test_string_lane_one_side_never_constructs_is_diff(self):
        """Both sides decode as b'' when one of them never stored into the
        member at all (the emu `this` starts zeroed): that is not "equal
        content", it is a missing construction -- DIFF, and the line names
        the store counts.  Neither side storing (a set whose branch leaves
        the member alone on both) stays EQUAL."""
        verdict, out = self.run_string_lane(text_o=b'', text_u=b'', skip_u=True)
        self.assertEqual(verdict, 'DIFF', out)
        self.assertIn('string 0x14/0x20: stores into the object orig=3 ours=0', out)
        verdict, out = self.run_string_lane(text_o=b'', text_u=b'', skip_o=True, skip_u=True)
        self.assertEqual(verdict, 'EQUAL', out)

    # -- image watch -------------------------------------------------------

    IMG_ADDR = 0x3000          # inside the mapped image, past the headers

    def image_writer(self, side, byte, off):
        """A minimal 'function' storing one byte into the image and
        returning: the smallest body that drives an image-watch set."""
        import struct
        import machine
        entry = machine.STUB_PAGE + 0x400
        m = machine.Machine(side, self.pe(), entry, 'thiscall',
                            machine.BLK_LO, 0x10, [])
        addr = machine.IMAGE_BASE + self.IMG_ADDR
        m.uc.mem_write(addr, b'\x00' * 16)          # deterministic baseline
        code = (b'\xc6\x05' + struct.pack('<I', addr + off) + bytes([byte])
                + b'\xc3')                          # mov byte [addr+off], imm8; ret
        m.uc.mem_write(entry, code)
        return m

    def watch(self):
        import machine
        return [{'name': 'wx', 'orig': machine.IMAGE_BASE + self.IMG_ADDR,
                 'ours': machine.IMAGE_BASE + self.IMG_ADDR, 'size': 16,
                 'mask': [8]}]

    def test_image_watch_masked_divergence_is_kept(self):
        """A byte offset named in the watch's mask is a kept divergence:
        the note carries the offsets and both values, the verdict stays
        EQUAL(state) (the write ledgers differ but state_diff replays
        this/arg/heap only -- image globals are outside it), and an
        unmasked offset differing is still a hard DIFF (c43a910: the exe
        writes LOBYTE(return address) into the packet tail where ours
        writes the intended id; the mask reaches exactly those bytes)."""
        import io
        import machine
        from contextlib import redirect_stdout

        def build(side, _inp, _pe):
            return self.image_writer(side, 0x5A if side == 'ours' else 0x00,
                                     off=8)
        buf = io.StringIO()
        with redirect_stdout(buf):
            verdict = machine.run_case('imgmask', build, None, self.pe(),
                                       self.pe(), returns='void',
                                       image_watch=self.watch())
        self.assertEqual(verdict, 'EQUAL(state)', buf.getvalue())
        self.assertIn('kept-divergence mask: offsets [8]', buf.getvalue())
        self.assertIn('orig=[0] ours=[90]', buf.getvalue())

        def build_outside(side, _inp, _pe):
            return self.image_writer(side, 0x5A if side == 'ours' else 0x00,
                                     off=3)
        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            verdict2 = machine.run_case('imgmask', build_outside, None,
                                        self.pe(), self.pe(), returns='void',
                                        image_watch=self.watch())
        self.assertEqual(verdict2, 'DIFF', buf2.getvalue())
        self.assertIn('image wx:', buf2.getvalue())


class SweepTests(unittest.TestCase):
    """tools/emu/sweep.py: evidence-row discovery and verdict parsing.

    The regression sweep re-runs every `kind: trace` row whose
    trace_source is an emu measurement; both halves of that contract
    are pure text parsing and run on the stdlib alone.
    """

    def _evidence(self, rows):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name, text in rows.items():
            (Path(tmp.name) / name).write_text(text)
        return tmp.name

    def test_parse_trace_sources_picks_only_emu_traces(self):
        """kind: trace + a conforming emu trace_source qualifies; frida
        traces, unmeasured rows and a sets!=equal "measurement" (which
        evidence.trace_source() cannot produce) do not."""
        orig, ours = 'a' * 64, 'b' * 64
        rows = {
            '571B30.md':
                '---\naddress: 0x571B30\nname: CoD::ApplyToTargets\n'
                'kind: trace\ntrace_source: emu c571b30 orig:%s ours:%s '
                'at:1ee789268 sets=16 equal=16\nghidra_version: 12.1.4\n'
                '---\n\n# 0x571B30 body\n' % (orig, ours),
            '407FC0.md':                    # another harness's measurement
                '---\naddress: 0x407FC0\nkind: trace\ntrace_source: frida '
                'i003-first_fight orig:%s\n---\n\n' % ('c' * 32),
            '40CB20.md':                    # never measured by the emu
                '---\naddress: 0x40CB20\nkind: exempt\nexemption: '
                'unmeasured WSO import\n---\n\n',
            '4029F0.md':                    # fabricated: sets != equal
                '---\naddress: 0x4029F0\nkind: trace\ntrace_source: emu '
                'c4029f0 orig:%s ours:%s at:c24698d5c sets=4 equal=3\n'
                '---\n\n' % (orig, ours),
            '401B60.md':                    # trace_source but kind missing
                '---\naddress: 0x401B60\ntrace_source: emu c401b60 '
                'orig:%s ours:%s at:c24698d5c sets=2 equal=2\n---\n\n'
                % (orig, ours),
        }
        traced = sweep.parse_trace_sources(self._evidence(rows))
        self.assertEqual(sorted(traced), ['c571b30'])
        addrs, files = zip(*traced['c571b30'])
        self.assertEqual(list(addrs), [0x571B30])
        self.assertEqual([f.name for f in files], ['571B30.md'])

    def test_parse_trace_sources_no_front_matter(self):
        """A body-only file and an unterminated front matter are skipped,
        not errors (the dir also holds non-evidence markdown)."""
        d = self._evidence({
            'PLAIN.md': '# just a body\n',
            'HANGING.md': '---\naddress: 0x1\nkind: trace\n',
        })
        self.assertEqual(sweep.parse_trace_sources(d), {})

    RUN_SAMPLE = '\n'.join([
        # clean per-set lines, EQUAL and the EQUAL(state) variant
        '0x571B30 CoD::ApplyToTargets set1-empty: EQUAL',
        '0x4029F0 ProjArrow::ctor set2: EQUAL(state)',
        # machine.py's own log is relayed INDENTED for non-EQUAL sets and
        # must not parse as verdicts ...
        '  --- CProjectileCircleOfDeath::ApplyToTargets set9-break-mid ---',
        '    verdict: DIFF   writes orig=104 ours=158 (kept 0/0)   '
        'calls 8/14   icount 336/475',
        '    call diff (first 6):',
        "      [7] orig ['CProjectileArea::ApplyToTargets', "
        "['0x00000000'], '0x00000000', False]",
        "          ours ['CGameObjectArray::GetShare', ['0x00000000'], "
        "'0x00000000', False]",
        # ... while the unindented per-set line right after it does
        '0x571B30 CoD::ApplyToTargets set9-break-mid: DIFF inline-ok '
        "one-sided (ignored): ['VC6 std::list NewNode'] ; call diff "
        '(first 6):',
        # a case whose SETUP failed: no set name at all
        '0x7B0B20 CVidMosaic::dtor: ERROR RuntimeError: pdb gone',
        # oracle's own chatter and the closing summary
        'emu: wrote /tmp/emu.json',
        'emu: 3 cases, 3 sets: 1 EQUAL, 1 DIFF, 1 ERROR',
    ])

    def test_parse_verdicts(self):
        verdicts, summary = sweep.parse_verdicts(self.RUN_SAMPLE)
        self.assertEqual(verdicts, {
            0x571B30: [
                ('set1-empty', 'EQUAL', ''),
                ('set9-break-mid', 'DIFF',
                 "inline-ok one-sided (ignored): ['VC6 std::list NewNode']"
                 ' ; call diff (first 6):'),
            ],
            0x4029F0: [('set2', 'EQUAL(state)', '')],
            0x7B0B20: [('', 'ERROR', 'RuntimeError: pdb gone')],
        })
        self.assertEqual(summary, {'cases': 3, 'sets': 3, 'EQUAL': 1,
                                   'DIFF': 1, 'ERROR': 1})

    def test_parse_verdicts_clean_run(self):
        out = ('\n'.join([
            '0x7B0B20 CVidMosaic::dtor set1-null-res: EQUAL',
            '0x7B0B20 CVidMosaic::dtor set2-full-release: EQUAL',
            'emu: 1 cases, 2 sets: 2 EQUAL, 0 DIFF, 0 ERROR',
        ]) + '\n')
        verdicts, summary = sweep.parse_verdicts(out)
        self.assertEqual(verdicts,
                         {0x7B0B20: [('set1-null-res', 'EQUAL', ''),
                                     ('set2-full-release', 'EQUAL', '')]})
        self.assertEqual(summary['EQUAL'], 2)
        self.assertTrue(all(v.startswith('EQUAL')
                            for sets in verdicts.values()
                            for _, v, _ in sets))

    def test_parse_verdicts_no_summary(self):
        """A run.py that died before its summary parses as no verdicts:
        sweep treats that as a setup failure (exit 2), not a pass."""
        verdicts, summary = sweep.parse_verdicts(
            'Traceback (most recent call last):\n  ...\nModuleNotFoundError')
        self.assertEqual(verdicts, {})
        self.assertIsNone(summary)


class LintAddressesTests(unittest.TestCase):
    def lint(self, src):
        return lint_addresses.lint_source(src, 'c.py')

    def test_stub_of_the_original_on_both_sides(self):
        stub = "for s in ({'name': 'f', 'addr': 0x7FCC1A%s},):\n    m.add_stub(s)\n"
        self.assertEqual(len(self.lint(stub % '')), 1)
        self.assertEqual(self.lint(stub % ", 'side': 'orig'"), [])
        self.assertEqual(self.lint("if side == 'orig':\n    m.add_stub({'name': 'f', 'addr': 0x7FCC1A})\n"), [])

    def test_ours_image_literal_flagged(self):
        self.assertEqual(len(self.lint("G = 0xEC715C\n")), 1)

    def test_exe_literal_and_scratch_allowed(self):
        self.assertEqual(self.lint("A = 0x8CF6DC\nB = 0x10050000\nC = 0x1200000\n"), [])

    def test_sentinel_allowed(self):
        self.assertEqual(self.lint("X = 0xFFFFFF\n"), [])

    def test_ours_key_literal_flagged(self):
        out = self.lint("ADDRS = {'f': 0x5017E0, 'f_ours': 0x6017E0, 'g_ours': ('map', 'x')}\n")
        self.assertEqual(len(out), 1)
        self.assertIn("f_ours", out[0])

    def test_ours_branch_literal_flagged(self):
        src = ("def build(side):\n"
               "    a = 0x500960 if side == 'orig' else 0x69380C\n"
               "    if side == 'ours':\n"
               "        b = 0x40C6E9\n"
               "    else:\n"
               "        b = 0x40C6E9\n"
               "    if side != 'ours':\n"
               "        c = 0x8474C0\n")
        out = self.lint(src)
        self.assertEqual([o.split(':')[1] for o in out], ['2', '4'])

    def test_exemption_comment(self):
        self.assertEqual(self.lint("G = 0xEC715C  # lint: ok not an address\n"), [])

    def test_tree_cases_clean(self):
        cases = sorted((EMU / 'cases').glob('*.py'))
        out = []
        for p in cases:
            out += lint_addresses.lint_source(p.read_text(encoding='utf-8'), p.name)
        self.assertEqual(out, [])


class FakeUc:
    """records mem_write calls; plant_g2 needs only this much of Unicorn."""

    def __init__(self):
        self.writes = {}

    def mem_write(self, addr, data):
        self.writes[addr] = bytes(data)


class G2SeamTests(unittest.TestCase):
    """tools/emu/g2.py: aux arena bump + dual-side G2 seam planting.

    Pure fixture logic (no Unicorn): a FakeUc records the plants, and the
    ours side passes an explicit offs dict so no PDB is needed."""

    def setUp(self):
        g2.AUX_PTR[0] = g2.AUX_LO

    def test_aux_alloc_alignment_and_exhaustion(self):
        a = g2.aux_alloc(1)                    # rounds up to 16
        self.assertEqual(a, g2.AUX_LO)
        self.assertEqual(g2.AUX_PTR[0], g2.AUX_LO + 0x10)
        b = g2.aux_alloc(0x11)                 # rounds up to 0x20
        self.assertEqual(b, g2.AUX_LO + 0x10)
        self.assertEqual(g2.AUX_PTR[0], g2.AUX_LO + 0x30)
        g2.AUX_PTR[0] = g2.AUX_LO + g2.AUX_SZ - 8
        with self.assertRaises(AssertionError):
            g2.aux_alloc(0x10)

    def test_orig_side_plants_exe_literals(self):
        uc = FakeUc()
        game, chitin = 0x1400000, 0x1410000
        addrs = {'chitin_orig': 0x8CF6DC}
        pad, arrobj = g2.plant_g2(mock.Mock(uc=uc), 'orig', addrs,
                                  game, chitin, {'tstop': 7, 'tcast': 0x1234})
        self.assertEqual(pad, 0)
        self.assertEqual(arrobj, game + g2.EXE_ARRAY_OFF)
        self.assertEqual(uc.writes[addrs['chitin_orig']],
                         struct.pack('<I', chitin))
        self.assertEqual(uc.writes[chitin + g2.EXE_G_GAME_MEMBER],
                         struct.pack('<I', game))
        self.assertEqual(uc.writes[game + g2.EXE_TIMESTOP],
                         struct.pack('<i', 7))
        self.assertEqual(uc.writes[game + g2.EXE_TIMESTOP_CASTER],
                         struct.pack('<I', 0x1234))
        # self-referential array object: load or lea agree
        self.assertEqual(uc.writes[arrobj], struct.pack('<I', arrobj))

    def test_ours_side_plants_padded_game_and_live_offsets(self):
        uc = FakeUc()
        game, chitin = 0x1400000, 0x1410000
        addrs = {'chitin_ours': 0xEC9154}
        offs = {'ch': 0x1C54, 'arr': 0x36DC, 'ts': 0x4AF0, 'tsc': 0x4AF4}
        pad, arrobj = g2.plant_g2(mock.Mock(uc=uc), 'ours', addrs,
                                  game, chitin, {'tstop': -1, 'tcast': 3},
                                  offs=offs)
        # game_pad makes ours' native `lea [reg+arr]` land at exe's 0x372C
        self.assertEqual(pad, g2.EXE_ARRAY_OFF - offs['arr'])
        self.assertEqual(pad, 0x50)
        self.assertEqual(arrobj, game + g2.EXE_ARRAY_OFF)
        self.assertEqual(uc.writes[addrs['chitin_ours']],
                         struct.pack('<I', chitin))
        self.assertEqual(uc.writes[chitin + offs['ch']],
                         struct.pack('<I', game + pad))
        self.assertEqual(uc.writes[game + pad + offs['ts']],
                         struct.pack('<i', -1))
        self.assertEqual(uc.writes[game + pad + offs['tsc']],
                         struct.pack('<I', 3))
        self.assertEqual(uc.writes[arrobj], struct.pack('<I', arrobj))

    def test_ours_side_requires_offs_and_bounds_checks(self):
        uc = FakeUc()
        with self.assertRaises(AssertionError):
            g2.plant_g2(mock.Mock(uc=uc), 'ours', {'chitin_ours': 1},
                        0x1400000, 0x1410000, {'tstop': 0, 'tcast': 0})
        bad_ch = {'ch': g2.CHITIN_SZ, 'arr': 0x36DC,
                  'ts': 0x10, 'tsc': 0x14}
        with self.assertRaises(AssertionError):
            g2.plant_g2(mock.Mock(uc=uc), 'ours', {'chitin_ours': 1},
                        0x1400000, 0x1410000, {'tstop': 0, 'tcast': 0},
                        offs=bad_ch)
        bad_ts = {'ch': 0x1C50, 'arr': 0x36DC,
                  'ts': 0x4B10, 'tsc': 0x14}    # pad 0x50 + 0x4B10 + 4 > GAME_SZ
        with self.assertRaises(AssertionError):
            g2.plant_g2(mock.Mock(uc=uc), 'ours', {'chitin_ours': 1},
                        0x1400000, 0x1410000, {'tstop': 0, 'tcast': 0},
                        offs=bad_ts)

    def test_ours_g2_offsets_reads_layout_live(self):
        """offsets come from layout.our_offsets on the build PDB, never
        hard-coded (the layout-move rot)."""
        with tempfile.TemporaryDirectory() as tmp:
            def fake_offsets(pdb, cls):
                self.assertEqual(Path(pdb).suffix, '.pdb')
                return {'CBaldurChitin': {'m_pObjectGame': (0x1C54, 4)},
                        'CInfGame': {'m_cObjectArray': (0x36DC, 4),
                                     'm_nTimeStop': (0x4AF0, 4),
                                     'm_nTimeStopCaster': (0x4AF4, 4)}}[cls]
            with mock.patch.object(layout, 'our_offsets',
                                   mock.Mock(side_effect=fake_offsets)):
                offs = g2.ours_g2_offsets(Path(tmp) / 'fake.pdb')
        self.assertEqual(offs, {'ch': 0x1C54, 'arr': 0x36DC,
                                'ts': 0x4AF0, 'tsc': 0x4AF4})


if __name__ == '__main__':
    unittest.main()
