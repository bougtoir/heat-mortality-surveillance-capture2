import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fit_weekly_model as M


def test_ns_basis_linear_beyond_boundary():
    k = (10, 50, 90)
    x = np.array([100.0, 110.0, 120.0])
    B = M.ns_basis(x, k)
    assert B.shape == (3, 4)
    np.testing.assert_allclose(B[2] - B[1], B[1] - B[0], rtol=1e-9)


def test_ns_basis_continuous_at_knots():
    for kn in (10, 50, 90):
        lo, hi = M.ns_basis([kn - 1e-7], (10, 50, 90)), M.ns_basis([kn + 1e-7], (10, 50, 90))
        np.testing.assert_allclose(lo, hi, atol=1e-5)


def test_regions_cover_conus():
    import wonder_ui as U
    assert sorted(M.REGION) == sorted(U.CONUS)
