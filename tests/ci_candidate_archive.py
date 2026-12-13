"""Run the complete suite from the extracted candidate archive."""
import os
from pathlib import Path
import runpy

root = Path(os.environ['OPEN3D_ARCHIVE_ADDON']).resolve()
assert (root/'__init__.py').is_file()
assert (root/'json_examples').is_dir()
assert (root/'icons').is_dir()
runpy.run_path(str(root/'tests'/'ci_smoke.py'),run_name='__main__')
import sverchok_open3d
assert Path(sverchok_open3d.__file__).resolve().parent == root, sverchok_open3d.__file__
print('Candidate ZIP: full smoke suite passed from isolated extracted archive')
