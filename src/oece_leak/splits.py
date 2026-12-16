"""Rolling-origin por cohorte (año de convocatoria)."""


def split_fijo(d, train=(2019, 2020), val=(2021,), test=(2022, 2023)):
    c = d["cohorte"]
    return d[c.isin(train)], d[c.isin(val)], d[c.isin(test)]


def rolling_origin(d, primer_train=2019, anios_prueba=range(2021, 2026)):
    """Para cada año de prueba t: entrena con cohortes [primer_train, t-1]."""
    for t in anios_prueba:
        tr = d[(d["cohorte"] >= primer_train) & (d["cohorte"] < t)]
        te = d[d["cohorte"] == t]
        if len(tr) and len(te):
            yield t, tr, te
