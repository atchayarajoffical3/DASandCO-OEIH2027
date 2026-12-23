import numpy as np
import pandas as pd
import pytest

from grie import features as F
from grie import store
from grie.data import load
from grie.synth import generate


@pytest.fixture(scope="module")
def df(tmp_path_factory):
    p = tmp_path_factory.mktemp("d") / "c.csv"
    generate(seed=1, days=120, per_day=20, n_spikes=3)[0].to_csv(p, index=False)
    return load(p)[0]


def test_features_ignore_the_future(df):
    """Changing anything that happens after t must not change the features at t."""
    t = df.created_at.quantile(0.6)
    rows = np.flatnonzero((df.created_at <= t) & ((df.closed_at > t) | df.closed_at.isna()))[:50]
    times = np.repeat(np.datetime64(t, "ns"), len(rows))
    full = F.delay_features(df, rows, times)
    cut = df[df.created_at <= t].copy()
    cut.loc[cut.closed_at > t, "closed_at"] = pd.NaT
    cut.attrs["extract"] = t
    pd.testing.assert_frame_equal(full, F.delay_features(cut, rows, times))


def test_unobservable_outcomes_are_not_labelled(df):
    label, _ = F.breach_outcomes(df)
    pending = df.closed_at.isna() & (df.deadline >= df.attrs["extract"])
    assert (label[pending.to_numpy()] == -1).all()


def test_roles_override_reason_and_audit_chain(tmp_path):
    con = store.connect(tmp_path / "t.db")
    store.add_user(con, "a", "long-password-1", "auditor")
    assert store.verify(con, "a", "long-password-1") == "auditor"
    assert store.verify(con, "a", "wrong-password") is None
    with pytest.raises(PermissionError):
        store.record_action(con, "a", "auditor", "X", 0.5, "Accept", "")
    with pytest.raises(ValueError):
        store.record_action(con, "o", "officer", "X", 0.5, "Override", " ")
    store.record_action(con, "o", "officer", "X", 0.5, "Accept", "")
    store.log(con, "o", "login")
    assert store.verify_chain(con)
    con.execute("UPDATE audit SET user='z' WHERE id=1")
    assert not store.verify_chain(con)


def test_missing_required_column(tmp_path):
    (tmp_path / "bad.csv").write_text("complaint_id,created_at\n1,2026-01-01\n")
    with pytest.raises(ValueError):
        load(tmp_path / "bad.csv")
