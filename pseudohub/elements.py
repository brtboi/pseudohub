"""Minimal embedded periodic table so we don't need a heavy dependency
(mendeleev / ase / pymatgen) just to resolve 'Si' <-> 14.

Index 0 is a dummy placeholder so atomic number Z can be used directly
as the list index (1-indexed, like the periodic table itself).
"""
from __future__ import annotations

SYMBOLS = [
    "X",
    "H", "He",
    "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar",
    "K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr",
    "Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd",
    "In", "Sn", "Sb", "Te", "I", "Xe",
    "Cs", "Ba",
    "La", "Ce", "Pr", "Nd", "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er",
    "Tm", "Yb", "Lu",
    "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn",
    "Fr", "Ra",
    "Ac", "Th", "Pa", "U", "Np", "Pu", "Am", "Cm", "Bk", "Cf", "Es", "Fm",
    "Md", "No", "Lr",
    "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn",
    "Nh", "Fl", "Mc", "Lv", "Ts", "Og",
]

_SYMBOL_TO_Z = {sym: z for z, sym in enumerate(SYMBOLS) if sym != "X"}

LANTHANIDES = frozenset(SYMBOLS[57:72])  # La(57) .. Lu(71)
ACTINIDES = frozenset(SYMBOLS[89:104])  # Ac(89) .. Lr(103)


def normalize_element(element: str | int) -> str:
    """Accepts 'Si', 'si', 14, or '14' and returns the canonical symbol
    ('Si'). Raises ValueError on anything unrecognized."""
    if isinstance(element, int):
        z = element
    else:
        s = str(element).strip()
        if s.isdigit():
            z = int(s)
        else:
            symbol = s.capitalize()
            if symbol not in _SYMBOL_TO_Z:
                raise ValueError(f"Unknown element symbol: {element!r}")
            return symbol
    if not (1 <= z < len(SYMBOLS)):
        raise ValueError(f"Unknown atomic number: {element!r}")
    return SYMBOLS[z]


def atomic_number(element: str | int) -> int:
    return _SYMBOL_TO_Z[normalize_element(element)]


def is_lanthanide(symbol: str) -> bool:
    return symbol in LANTHANIDES


def is_actinide(symbol: str) -> bool:
    return symbol in ACTINIDES
