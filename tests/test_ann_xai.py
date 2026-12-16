import numpy as np
import pandas as pd
import pytest
from amr_discovery.ann_xai import grouped_shapley_values, lime_local_explanation, _groups
from amr_discovery.data import IntegrityError


def test_grouped_shapley_additive_values_reconstruct_prediction():
    background = pd.DataFrame({"drug_a__x":[0., 0., 0.], "drug_b__x":[0., 0., 0.]})
    row = pd.DataFrame([{"drug_a__x":1., "drug_b__x":2.}])
    groups = {"drug_a":["drug_a__x"], "drug_b":["drug_b__x"]}
    predict = lambda frame: 0.2 + 0.1*frame["drug_a__x"].to_numpy() + 0.2*frame["drug_b__x"].to_numpy()
    base, phi = grouped_shapley_values(predict, row, background, groups)
    assert base == pytest.approx(0.2)
    assert phi["drug_a"] == pytest.approx(0.1)
    assert phi["drug_b"] == pytest.approx(0.4)
    assert base + sum(phi.values()) == pytest.approx(float(predict(row)[0]))


def test_grouped_shapley_symmetric_interaction_is_shared():
    background = pd.DataFrame({"a__x":[0.,0.], "b__x":[0.,0.]})
    row = pd.DataFrame([{"a__x":1., "b__x":1.}])
    groups = {"a":["a__x"], "b":["b__x"]}
    predict = lambda frame: frame["a__x"].to_numpy()*frame["b__x"].to_numpy()
    base, phi = grouped_shapley_values(predict,row,background,groups)
    assert base == pytest.approx(0.)
    assert phi["a"] == pytest.approx(.5)
    assert phi["b"] == pytest.approx(.5)


def test_lime_returns_finite_local_coefficients():
    background = pd.DataFrame({"a__x":[0.,1.,0.,1.], "b__x":[0.,0.,1.,1.]})
    row = pd.DataFrame([{"a__x":1., "b__x":1.}])
    groups = {"a":["a__x"], "b":["b__x"]}
    predict = lambda frame: 0.1 + .3*frame["a__x"].to_numpy() + .2*frame["b__x"].to_numpy()
    result = lime_local_explanation(predict,row,background,groups,seed=7,samples=150)
    assert set(result["coefficients"]) == {"a","b"}
    assert np.isfinite(list(result["coefficients"].values())).all()
    assert np.isfinite(result["local_r2"])


def test_xai_refuses_more_than_eight_feature_groups():
    with pytest.raises(IntegrityError, match="at most 8"):
        _groups([f"d{i}__x" for i in range(9)], [f"d{i}" for i in range(9)])
