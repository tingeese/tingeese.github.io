"""The skin's tests' runner (#31), shared by test_skin.py and each part's tests (test_fuselage.py
and so on), which run headless in Blender with plain asserts:

    blender -b --factory-startup --python-exit-code 1 --python blender/skin/test_NAME.py
"""

import sys
import traceback


def run(tests):
    """Runs each test, a function of no arguments, in order: prints 'ok <name>' as one passes, and
    'FAIL <name>' with its traceback as one fails, and goes on. Exits 1 if any failed."""
    failed = []
    for test in tests:
        try:
            test()
        except Exception:  # an assert or an error: either fails the test
            failed.append(test.__name__)
            print(f'FAIL {test.__name__}')
            traceback.print_exc()
        else:
            print(f'ok {test.__name__}')
    print(f'{len(tests) - len(failed)} of {len(tests)} passed')
    sys.stdout.flush()
    if failed:
        sys.exit(1)
