import os
import unittest

here = os.path.dirname(os.path.abspath(__file__))
start_dir = os.path.join(here, "sw_tests")

loader = unittest.TestLoader()
suite = loader.discover(start_dir=start_dir, pattern="test*.py", top_level_dir=here)

runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)

raise SystemExit(0 if result.wasSuccessful() else 1)
