# Sammelstelle fuer alle Aufgaben (v0.3)
from aufgaben_basis import AUFGABEN as _BASIS

STUFEN = {1: "Grundkenntnisse", 2: "Fortgeschritten", 3: "Expert"}

_THEMA = {"G01": "Select und Sortieren", "G02": "Select und Sortieren", "G03": "Select und Sortieren", "G04": "Select und Sortieren"}
for _i in ("G05", "G06", "G07", "G08", "G09"):
    _THEMA[_i] = "Filtern und NULL"


def _basis():
    out = []
    for a in _BASIS:
        a = dict(a)
        a["stufe"] = 1
        if a["id"] in _THEMA:
            a["thema"] = _THEMA[a["id"]]
        elif a["id"].startswith("A"):
            a["thema"] = "Gruppieren und Aggregieren"
        else:
            a["thema"] = "Joins (inner, left, right)"
        out.append(a)
    return out


def alle():
    from aufgaben_grund import AUFGABEN as G
    from aufgaben_fortg import AUFGABEN as F
    from aufgaben_expert import AUFGABEN as E
    from aufgaben_case import AUFGABEN as C
    from aufgaben_write import AUFGABEN as W
    liste = _basis() + G + C + F + E + W
    # Themen zusammenhaengend anordnen (Reihenfolge des ersten Auftretens, innerhalb stabil)
    reihenfolge = {}
    for a in liste:
        reihenfolge.setdefault((a["stufe"], a["thema"]), len(reihenfolge))
    return sorted(liste, key=lambda a: reihenfolge[(a["stufe"], a["thema"])])
