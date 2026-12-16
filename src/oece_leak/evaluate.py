import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss


def captura_topk(y, s, k=0.10):
    y, s = np.asarray(y), np.asarray(s)
    o = np.argsort(-s)[: int(k * len(s))]
    return y[o].sum() / y.sum()


def carga_revision(y, s, k=0.10):
    """Procesos a revisar por cada desierto detectado (1/precisión en el top-k)."""
    y, s = np.asarray(y), np.asarray(s)
    o = np.argsort(-s)[: int(k * len(s))]
    return len(o) / max(y[o].sum(), 1)


def metricas(y, s):
    y = np.asarray(y)
    return dict(auc=roc_auc_score(y, s), ap=average_precision_score(y, s),
                captura10=captura_topk(y, s, 0.10), carga10=carga_revision(y, s, 0.10),
                brier=brier_score_loss(y, np.clip(s, 0, 1)))


def bootstrap_ic(y, s, grupos=None, B=1000, seed=0, fns=None):
    """IC 95 % percentil. Si `grupos` (p. ej. codigoentidad), remuestrea por grupo (cluster bootstrap)."""
    y, s = np.asarray(y), np.asarray(s)
    rng = np.random.default_rng(seed)
    fns = fns or {"auc": roc_auc_score, "ap": average_precision_score, "captura10": captura_topk}
    if grupos is not None:
        g = np.asarray(grupos)
        ug, inv = np.unique(g, return_inverse=True)
        idx_por_g = [np.flatnonzero(inv == i) for i in range(len(ug))]
    out = {k: [] for k in fns}
    for _ in range(B):
        if grupos is None:
            ix = rng.integers(0, len(y), len(y))
        else:
            ix = np.concatenate([idx_por_g[i] for i in rng.integers(0, len(ug), len(ug))])
        if y[ix].min() == y[ix].max():
            continue
        for k, f in fns.items():
            out[k].append(f(y[ix], s[ix]))
    return {k: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) for k, v in out.items()}


def diferencia_pareada_ic(y, s_a, s_b, grupos=None, B=1000, seed=0, fn=roc_auc_score):
    """IC 95 % de fn(y,s_a) - fn(y,s_b) con los mismos remuestreos."""
    y, s_a, s_b = map(np.asarray, (y, s_a, s_b))
    rng = np.random.default_rng(seed)
    if grupos is not None:
        ug, inv = np.unique(np.asarray(grupos), return_inverse=True)
        idx = [np.flatnonzero(inv == i) for i in range(len(ug))]
    difs = []
    for _ in range(B):
        ix = (rng.integers(0, len(y), len(y)) if grupos is None
              else np.concatenate([idx[i] for i in rng.integers(0, len(ug), len(ug))]))
        if y[ix].min() == y[ix].max():
            continue
        difs.append(fn(y[ix], s_a[ix]) - fn(y[ix], s_b[ix]))
    return float(fn(y, s_a) - fn(y, s_b)), (float(np.percentile(difs, 2.5)), float(np.percentile(difs, 97.5)))
