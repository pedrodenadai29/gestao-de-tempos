"""Run the real BAT files in disposable Windows folders, with a synthetic app.

The stubs isolate environment recovery and profile selection from Django, pip
downloads and operational data. The Django suite remains in core/tests/.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


REPOSITORY = Path(__file__).resolve().parents[1]


@unittest.skipUnless(sys.platform == 'win32', 'Requires the Windows cmd.exe runtime')
class WindowsLauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='gestao-launcher-')
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name) / "Gestao de Tempos (teste) & D'Agua!"
        self.project.mkdir()
        for name in (
            'iniciar-gestao-tempos-real.bat',
            'iniciar-gestao-tempos-teste.bat',
        ):
            shutil.copy2(REPOSITORY / name, self.project / name)
        (self.project / '.env.example').write_text('# synthetic config\n')
        (self.project / '.env').write_bytes(b'EXISTING_CONFIG=preserve\r\n')
        (self.project / 'requirements.txt').write_text('# no downloads\n')
        (self.project / 'manage.py').write_text(
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "with Path('commands.jsonl').open('a') as handle:\n"
            "    handle.write(json.dumps({'args': sys.argv[1:], "
            "'profile': os.environ.get('GESTAO_TEMPOS_PROFILE'), "
            "'database': os.environ.get('SQLITE_PATH')}) + '\\n')\n"
            "if sys.argv[1] == 'check' and os.environ.get('FAKE_CHECK_FAIL'):\n"
            "    print('DIAGNOSTICO ORIGINAL: verificacao simulada falhou', flush=True)\n"
            "    sys.exit(23)\n",
            encoding='utf-8',
        )
        stubs = self.project / 'synthetic-packages'
        stubs.mkdir()
        for name in ('django', 'openpyxl', 'xlrd', 'psycopg'):
            (stubs / f'{name}.py').write_text('# startup import stub\n')
        self.environment = dict(os.environ)
        for name in ('VIRTUAL_ENV', 'PYTHONHOME', 'PY_PYTHON', 'PY_PYTHON3'):
            self.environment.pop(name, None)
        self.environment['PYTHONPATH'] = str(stubs)
        self.environment['PYTHONUTF8'] = '1'
        self.environment['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
        self.sentinels = {
            '.env': (self.project / '.env').read_bytes(),
            'gestao_tempos_real.sqlite3': b'REAL database sentinel\x00',
            'gestao_tempos_teste.sqlite3': b'TEST database sentinel\x00',
        }
        for name, contents in self.sentinels.items():
            (self.project / name).write_bytes(contents)

    def create_environment(self, python=sys.executable):
        result = subprocess.run(
            [str(python), '-m', 'venv', str(self.project / '.venv')],
            env=self.environment, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        marker = self.project / '.venv' / 'original.marker'
        marker.write_text('preserve original environment', encoding='utf-8')

    def run_launcher(self, profile='teste', **overrides):
        environment = dict(self.environment, **overrides)
        result = subprocess.run(
            [os.environ['COMSPEC'], '/d', '/c',
             f'call iniciar-gestao-tempos-{profile}.bat --setup-only'],
            cwd=self.project, env=environment, input='\n',
            capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=120,
        )
        result.diagnostic = result.stdout + result.stderr
        for name, contents in self.sentinels.items():
            self.assertEqual((self.project / name).read_bytes(), contents, name)
        return result

    def assert_ready(self, result, profile='TEST'):
        self.assertEqual(result.returncode, 0, result.diagnostic)
        self.assertIn('Inicializador 20261212.2', result.diagnostic)
        self.assertIn('Preparacao concluida com sucesso.', result.diagnostic)
        python = self.project / '.venv' / 'Scripts' / 'python.exe'
        version = json.loads(subprocess.check_output(
            [str(python), '-c', 'import json,sys; print(json.dumps(list(sys.version_info[:2])))'],
            env=self.environment, text=True,
        ))
        self.assertGreaterEqual(version, [3, 12])
        commands = [json.loads(line) for line in
                    (self.project / 'commands.jsonl').read_text().splitlines()]
        self.assertTrue(commands)
        for command in commands:
            self.assertEqual(command['profile'], profile)
            self.assertEqual(Path(command['database']), self.project /
                             f'gestao_tempos_{"teste" if profile == "TEST" else "real"}.sqlite3')
        self.assertEqual(any('--seed-demo' in command['args'] for command in commands),
                         profile == 'TEST')

    def assert_original_preserved(self):
        backups = list(self.project.glob('.venv-backup-*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / 'original.marker').read_text(),
                         'preserve original environment')
        return backups[0]

    def test_new_environment_created(self):
        self.assert_ready(self.run_launcher())
        self.assertFalse(list(self.project.glob('.venv-backup-*')))

    def test_valid_environment_reused_in_real_profile(self):
        self.create_environment()
        self.assert_ready(self.run_launcher('real'), profile='REAL')
        self.assertTrue((self.project / '.venv' / 'original.marker').exists())
        self.assertFalse(list(self.project.glob('.venv-backup-*')))

    def test_environment_from_another_computer_rebuilt_once(self):
        self.create_environment()
        missing = self.project / 'python-do-outro-computador' / 'python.exe'
        configuration = self.project / '.venv' / 'pyvenv.cfg'
        configuration.write_text(f'home = {missing.parent}\nexecutable = {missing}\n')
        self.assert_ready(self.run_launcher())
        backup = self.assert_original_preserved()
        self.assertIn(str(missing), (backup / 'pyvenv.cfg').read_text())
        self.assert_ready(self.run_launcher())
        self.assert_original_preserved()

    def test_incomplete_environment_preserved_and_rebuilt(self):
        (self.project / '.venv').mkdir()
        (self.project / '.venv' / 'original.marker').write_text('preserve original environment')
        self.assert_ready(self.run_launcher())
        self.assert_original_preserved()

    def test_real_environment_recovers_without_a_third_launcher(self):
        (self.project / '.venv').mkdir()
        (self.project / '.venv' / 'original.marker').write_text('preserve original environment')
        self.assert_ready(self.run_launcher('real'), profile='REAL')
        self.assert_original_preserved()

    def test_both_launchers_ignore_the_opposite_inherited_profile(self):
        self.create_environment()
        for suffix, expected, inherited in [('real', 'REAL', 'TEST'), ('teste', 'TEST', 'REAL')]:
            with self.subTest(profile=expected):
                (self.project / 'commands.jsonl').unlink(missing_ok=True)
                self.assert_ready(self.run_launcher(suffix, GESTAO_TEMPOS_PROFILE=inherited),
                                  profile=expected)
                self.assertFalse(list(self.project.glob('.venv-backup-*')))

    @unittest.skipUnless(os.environ.get('GESTAO_TEST_PYTHON_311'),
                         'Set GESTAO_TEST_PYTHON_311 to exercise an actual Python 3.11 venv')
    def test_old_python_environment_preserved_and_rebuilt(self):
        self.create_environment(os.environ['GESTAO_TEST_PYTHON_311'])
        self.assert_ready(self.run_launcher('real'), profile='REAL')
        self.assert_original_preserved()

    def test_missing_python_preserves_environment_and_shows_log(self):
        self.create_environment()
        configuration = self.project / '.venv' / 'pyvenv.cfg'
        configuration.write_text('home = C:\\python-ausente\n')
        original = configuration.read_bytes()
        system32 = Path(os.environ['SystemRoot']) / 'System32'
        powershell = system32 / 'WindowsPowerShell' / 'v1.0'
        for profile in ('real', 'teste'):
            with self.subTest(profile=profile):
                result = self.run_launcher(profile, PATH=os.pathsep.join(map(str, (system32, powershell))))
                self.assertEqual(result.returncode, 1, result.diagnostic)
                self.assertIn('Python 3.12 ou superior nao foi encontrado.', result.diagnostic)
                self.assertIn('GESTAO DE TEMPOS - LOG DE INICIALIZACAO', result.stdout)
                self.assertNotIn('ParameterArgumentValidationErrorNullNotAllowed', result.diagnostic)
                self.assertEqual(configuration.read_bytes(), original)
                self.assertTrue((self.project / '.venv' / 'original.marker').exists())
                self.assertFalse(list(self.project.glob('.venv-backup-*')))
                self.assertFalse((self.project / 'commands.jsonl').exists())

    def test_diagnostic_works_without_powershell(self):
        system32 = str(Path(os.environ['SystemRoot']) / 'System32')
        result = self.run_launcher(PATH=system32)
        self.assertEqual(result.returncode, 1, result.diagnostic)
        self.assertIn('GESTAO DE TEMPOS - LOG DE INICIALIZACAO', result.stdout)
        self.assertNotIn('ParameterArgumentValidationErrorNullNotAllowed', result.diagnostic)
        self.assertFalse((self.project / '.venv').exists())

    def test_original_django_diagnostic_visible(self):
        self.create_environment()
        for profile in ('real', 'teste'):
            with self.subTest(profile=profile):
                result = self.run_launcher(profile, FAKE_CHECK_FAIL='1')
                self.assertEqual(result.returncode, 1, result.diagnostic)
                self.assertIn('DIAGNOSTICO ORIGINAL: verificacao simulada falhou', result.stdout)
                self.assertNotIn('ParameterArgumentValidationErrorNullNotAllowed', result.diagnostic)


if __name__ == '__main__':
    unittest.main()
