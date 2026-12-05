"""Public theorem domains for the scanner. The historical configurations stay frozen."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


# Only these three rule sets have measurements in the original 18-run grid.
_FROZEN = Path(__file__).resolve().parent / "configs/domains"
_HISTORICAL = {
    "full": ("Pilnā teorēmu kopa", "Visi 70 sākotnējā eksperimentā ieslēgtie noteikumi."),
    "circles": ("Riņķa līnijas un leņķi", "Riņķa līniju teorēmas, vienādsānu trijstūri un palīglikumi."),
    "no_similarity": ("Bez daļas līdzības likumu", "Pilnā kopa bez 11 trijstūru līdzības likumiem."),
}

# Each list is an exact allowance. No common background theorems are added.
# Facts given in the setup and the engine's incidence/numerical checks remain available.
_TOPICS = {
    "midpoints": (
        "Nogriežņi", "Viduspunkts",
        "No viduspunkta iegūst piederību nogrieznim un vienādus attālumus; pēc tiem atpazīst viduspunktu.",
        "r51 r54 r55 r56"),
    "midlines": (
        "Nogriežņi", "Trijstūra viduslīnija",
        "No divu malu viduspunktiem iegūst viduslīnijas paralelitāti trešajai malai.",
        "r06 r28 r54 r55 r56 r82"),
    "incidence": (
        "Nogriežņi", "Punkti uz vienas taisnes",
        "Pāriet starp punktu kolinearitāti un vienas taisnes nogriežņu paralelitāti.",
        "r28 r82"),
    "parallelograms": (
        "Četrstūri", "Paralelograma diagonāles",
        "Saista diagonāļu kopīgo viduspunktu ar pretējo malu paralelitāti.",
        "r06 r25 r26 r54 r55 r56"),
    "proportional_segments": (
        "Nogriežņi", "Paralēles un proporcionāli nogriežņi",
        "Izmanto Talēsa teorēmu un tās apgrieztos virzienus paralēlēm un nogriežņu attiecībām.",
        "r07 r27 r41 r42 r71"),
    "isosceles": (
        "Trijstūri", "Vienādsānu trijstūris",
        "Pāriet no vienādām malām uz vienādiem pamata leņķiem un otrādi. Papildus drīkst izmantot punktu piederību taisnei.",
        "r13 r14 r28 r82"),
    "angle_bisectors": (
        "Trijstūri", "Leņķa bisektrise",
        "Saista trijstūra bisektrisi ar pretējās malas dalījuma attiecību un iekšējo bisektrišu krustpunktu.",
        "r11 r12 r46"),
    "altitudes": (
        "Trijstūri", "Trijstūra augstumi",
        "No divu augstumu krustpunkta secina trešā augstuma perpendikularitāti.",
        "r43"),
    "triangle_similarity_aa": (
        "Trijstūri", "Līdzība pēc leņķiem",
        "Atpazīst līdzību pēc diviem leņķu pāriem un izmanto atbilstošo leņķu un malu sakarības.",
        "r34 r35 r52 r53"),
    "triangle_similarity_sides": (
        "Trijstūri", "Līdzība pēc malu attiecībām",
        "Atpazīst līdzību pēc trim proporcionālām malām vai divu malu attiecībām un ietvertā leņķa.",
        "r52 r53 r60 r61 r62 r63"),
    "triangle_congruence_angles": (
        "Trijstūri", "Vienādība pēc leņķiem un malas",
        "Atpazīst trijstūru vienādību pēc diviem leņķiem un malas; izmanto atbilstošo malu vienādību.",
        "r36 r37 r77 r78"),
    "triangle_congruence_sides": (
        "Trijstūri", "Vienādība pēc malām",
        "Atpazīst vienādību pēc trim malām vai divām malām un ietvertā leņķa; salīdzina atbilstošās malas.",
        "r64 r65 r66 r67 r77 r78"),
    "circle_radii": (
        "Riņķa līnijas", "Riņķa līnijas centrs un rādiusi",
        "Atpazīst centru pēc vienādiem attālumiem; vienādi rādiusi veido vienādsānu trijstūrus.",
        "r13 r14 r49 r50 r72 r73"),
    "inscribed_angles": (
        "Riņķa līnijas", "Ievilktie leņķi",
        "Saista ievilktos leņķus, kas balstās uz vienu loku, un atpazīst punktus uz vienas riņķa līnijas.",
        "r03 r04 r28 r82"),
    "chords": (
        "Riņķa līnijas", "Vienādas hordas",
        "No vienādām hordām ar atbilstošu punktu novietojumu iegūst vienādus ievilktos leņķus.",
        "r58 r59 r80 r81"),
    "tangents": (
        "Riņķa līnijas", "Pieskare un horda",
        "Saista leņķi starp pieskari un hordu ar ievilkto leņķi; lieto pieskares perpendikularitāti rādiusam.",
        "r15 r16"),
    "central_angles": (
        "Riņķa līnijas", "Centra leņķis un hordas viduspunkts",
        "Saista centra un ievilkto leņķi ar hordas viduspunktu un tā īpašībām.",
        "r17 r18 r54 r55 r56"),
    "circle_angle_method": (
        "Riņķa līnijas", "Leņķu metode riņķa līnijā",
        "Apvieno ievilktos leņķus ar hordu viduspunktiem, vienādiem rādiusiem un vienādsānu trijstūru leņķiem.",
        "r03 r04 r13 r14 r17 r18 r28 r54 r55 r56 r72 r73 r82"),
    "diameters": (
        "Riņķa līnijas", "Diametrs un taisns leņķis",
        "Izmanto sakarību starp diametru un taisnu ievilktu leņķi un atpazīst centru uz diametra.",
        "r19 r20 r92"),
    "cyclic_quadrilaterals": (
        "Četrstūri", "Ievilkti četrstūri",
        "Izmanto ievilkta četrstūra pazīmi, loka leņķus un ievilktu trapeču un deltoīdu īpašības.",
        "r03 r04 r21 r24 r91"),
}

_ALGEBRA = {
    "none": ("Bez algebras", "Secinājumiem izmanto izvēlētās teorēmas un figūrā jau dotās sakarības."),
    "angles": ("Tikai leņķu algebra", "Kombinē taisņu virzienu un leņķu sakarības. Garumu attiecību tabula ir izslēgta."),
    "ratios": ("Tikai garumu attiecību algebra", "Kombinē garumu un to attiecību sakarības. Leņķu tabula ir izslēgta."),
    "all": ("Leņķu un attiecību algebra", "Izmanto abas algebras tabulas."),
}

DOMAIN_IDS = (*_HISTORICAL, *_TOPICS)
ALGEBRA_IDS = tuple(_ALGEBRA)


def algebra_mode(value):
    """Normalize legacy boolean switches and named modes without coercing numbers."""
    if value is True:
        return "all"
    if value is False:
        return "none"
    if not isinstance(value, str) or value not in _ALGEBRA:
        raise ValueError("Izvēlies algebras režīmu: " + ", ".join(_ALGEBRA) + ".")
    return value


def rule_ids(domain):
    if isinstance(domain, str) and domain in _HISTORICAL:
        return json.loads((_FROZEN / (domain + ".json")).read_text())["enabled_rules"]
    if isinstance(domain, str) and domain in _TOPICS:
        return _TOPICS[domain][3].split()
    raise ValueError("Izvēlies skenera katalogā pieejamo teorēmu kopu.")


def domain_config(domain, ar=True):
    """Produce a standalone DDARConfig JSON object, ready for the Python engine."""
    mode = algebra_mode(ar)
    switch = {"all": True, "none": False}.get(mode, mode)
    rules = rule_ids(domain)
    suffix = {"all": "", "none": "_no_ar", "angles": "_angles", "ratios": "_ratios"}[mode]
    return dict(name=domain + suffix, engine="python", enabled_rules=rules, ar=switch)


def catalog():
    """The same rule IDs and AR choices drive the publisher, API and solver."""
    domains = [dict(id=key, label=label, description=description, group="Arhīva eksperiments",
                    rules=rule_ids(key), archived=True)
               for key, (label, description) in _HISTORICAL.items()]
    for key, (group, label, description, _) in _TOPICS.items():
        domains.append(dict(id=key, label=label, description=description, group=group,
                            rules=rule_ids(key), archived=False))
    algebra = [dict(id=key, label=label, description=description)
               for key, (label, description) in _ALGEBRA.items()]
    return {"domains": domains, "algebra": algebra}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parāda skenera katalogu vai vienu lietojamu dzinēja konfigurāciju.")
    parser.add_argument("--domain", choices=DOMAIN_IDS)
    parser.add_argument("--ar", choices=ALGEBRA_IDS, default="all")
    args = parser.parse_args()
    output = domain_config(args.domain, args.ar) if args.domain else catalog()
    print(json.dumps(output, ensure_ascii=False, indent=2))
