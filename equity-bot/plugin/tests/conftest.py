# The test_*.py files are standalone scripts (they print PASS/FAIL and call sys.exit), so pytest must not
# import them directly. test_pytest_shim.py runs each one as a subprocess instead.
collect_ignore = ["test_equity_calc.py", "test_v12.py", "test_v13.py", "test_manifest.py", "run_all.py"]
