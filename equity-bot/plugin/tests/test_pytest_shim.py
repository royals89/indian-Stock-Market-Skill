import pytest, run_all

@pytest.mark.parametrize("script", run_all.SCRIPTS)
def test_script(script):
    rc, (passed, failed), out = run_all.run(script)
    assert rc == 0 and failed == 0 and passed > 0, out
