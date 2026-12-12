import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC_DIR = pathlib.Path(os.environ.get("CLINIFY_SPEC_DIR", ROOT.parent / "clinify-cleanroom-spec"))
INPUTS = SPEC_DIR / "inputs"


@pytest.fixture(scope="session")
def inputs_dir():
    if not INPUTS.is_dir():
        pytest.skip("specification inputs not found; set CLINIFY_SPEC_DIR")
    return INPUTS


@pytest.fixture(params=["numpy", "plain"])
def vec_mode(request):
    """Run a test with numpy's vectorised branch and with the plain-Python one (Q-4 answer)."""
    from clinify import _vec

    if request.param == "numpy":
        pytest.importorskip("numpy")
    before = _vec.use_numpy(request.param == "numpy")
    yield request.param
    _vec.use_numpy(before)


@pytest.fixture(autouse=True)
def _reset_options():
    import clinify

    clinify.options.reset()
    yield
    clinify.options.reset()
