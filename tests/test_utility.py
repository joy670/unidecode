# vim:ts=4 sw=4 expandtab softtabstop=4
import os
import locale
import unittest
import subprocess
import sys
import tempfile
import re


here = os.path.dirname(__file__)

def get_cmd():
    sys_path = os.path.join(here, "..")

    return [sys.executable, "-c",
            "import sys; sys.path.insert(0, '%s'); from unidecode.util import main; main()" % (sys_path,)]

def run(argv, stdin=b''):
    cmd = get_cmd()
    p = subprocess.Popen(cmd + argv, stdin=subprocess.PIPE,
                         stderr=subprocess.PIPE, stdout=subprocess.PIPE)

    out, err = p.communicate(stdin)

    return out.decode('ascii'), err.decode('ascii'), p.returncode

def temp(content):
    f = tempfile.NamedTemporaryFile()
    f.write(content)
    f.flush()
    return f

class TestUnidecodeUtility(unittest.TestCase):

    TEST_UNICODE = u'\u9769'
    TEST_ASCII = 'Ge '

    def test_encoding_error(self):
        f = temp(self.TEST_UNICODE.encode('sjis'))
        out, err, rc = run(['-e', 'utf8', f.name])

        # Text after : ... can differ between Python versions
        r = re.compile(r'^Unable to decode input line 0, bytes 0-1 \(8a\): ', re.M)
        self.assertRegex(err, r)
        self.assertEqual(rc, 1)

    def test_file_and_commandline(self):
        out, err, rc = run(['-c', 'foo', 'bar'])

        r = re.compile(r"^Can't use both FILE and -c option$", re.M)
        self.assertRegex(err, r)
        self.assertEqual(rc, 1)

    def test_file_specified_encoding(self):
        f = temp(self.TEST_UNICODE.encode('sjis'))

        out, err, rc = run(['-e', 'sjis', f.name])
        self.assertEqual(out, self.TEST_ASCII)
        self.assertEqual(rc, 0)

    def test_file_default_encoding(self):
        f = temp(self.TEST_UNICODE.encode(locale.getpreferredencoding()))
        out, err, rc = run([f.name])
        self.assertEqual(out, self.TEST_ASCII)
        self.assertEqual(rc, 0)

    def test_file_stdin(self):
        cmd = get_cmd()
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

        out, err = p.communicate(self.TEST_UNICODE.encode(locale.getpreferredencoding()))
        self.assertEqual(out.decode('ascii'), self.TEST_ASCII)

    def test_commandline(self):
        out, err, rc = run(['-e', 'sjis', '-c', self.TEST_UNICODE.encode('sjis')])
        self.assertEqual(out, self.TEST_ASCII + '\n')
        self.assertEqual(rc, 0)

    def test_commandline_empty(self):
        # An empty -c argument is still -c: it must not fall back to stdin.
        out, err, rc = run(['-c', ''], stdin=b'hello\n')
        self.assertEqual(out, '\n')
        self.assertEqual(rc, 0)

    def test_file_and_empty_commandline(self):
        out, err, rc = run(['-c', '', 'bar'])

        r = re.compile(r"^Can't use both FILE and -c option$", re.M)
        self.assertRegex(err, r)
        self.assertEqual(rc, 1)
