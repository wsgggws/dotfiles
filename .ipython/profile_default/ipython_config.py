# IPython default profile configuration (trimmed to active settings only).
# Run `ipython profile create` in a temp dir if you need the full default reference.

c = get_config()  # noqa: F821

c.InteractiveShellApp.exec_lines = [
    "import os",
    "import sys",
    "import json",
    "import math",
    "import datetime",
    "import pathlib",
    "import itertools",
    "import collections",
    "import traceback",
    "import logging",
    "from pprint import pprint",
    "print('Auto import done')",
]
