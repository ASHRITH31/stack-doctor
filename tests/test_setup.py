import sys


def test_supported_python_version():
    assert sys.version_info >= (3, 11)
