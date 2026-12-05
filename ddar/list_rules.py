"""Atjauno Newclid likumu katalogu. Ar --print tabulu izvada terminālī."""

from __future__ import annotations

import argparse
from pathlib import Path

import ddar  # noqa: F401  (puts the yuclid binary on PATH)
from newclid.all_rules import ALL_RULES, DEACTIVATED_RULES, DEFAULT_RULES
from py_yuclid.yuclid_adapter import YUCLID_RULES

ROOT = Path(__file__).resolve().parents[1]


def render() -> str:
    default = {r.id for r in DEFAULT_RULES}
    yuclid = {r.id for r in YUCLID_RULES}
    off = {r.id for r in DEACTIVATED_RULES}
    lines = [
        "# Ģeometrijas secinājumu likumi",
        "",
        "Komanda `python -m ddar.list_rules` nolasa uzstādītās Newclid pakotnes "
        "likumu definīcijas un atjauno šo tabulu. Likumu identifikatori, nosaukumi un "
        "simboliskais pieraksts saglabāti avota formā, lai tos varētu atrast izdrukātajos pierādījumos.",
        "",
        "Lai izlasītu vienu rindu, vispirms apskata nosacījumus pa kreisi no `=>`, tad secinājumus "
        "pa labi. Piemēram, `r03` izmanto četru punktu atrašanos uz vienas riņķa līnijas, "
        "lai secinātu ievilktu leņķu vienādību. [Likumu kopu izvēle skenerī](domains.md)",
        "",
        "| Kas noteikts | Kur to atrast |",
        "|---|---|",
        "| Priekšnosacījumi un secinājumi | `newclid/all_rules.py`, katram likumam atsevišķs objekts `Rule`. |",
        "| Noklusējuma kopa | `DEFAULT_RULES` tajā pašā modulī. |",
        "| Yuclid likumi | Iebūvēti izpildprogrammā. To identifikatorus uzskaita `YUCLID_RULES` modulī `py_yuclid/yuclid_adapter.py`. |",
        "| Pētījumā izvēlētie likumi | Lauki `enabled_rules` un `disabled_rules` [konfigurācijās](../ddar/configs/). |",
        "",
        "Identifikatori `r00`–`r42` nāk no AlphaGeometry, vēlākos pievienoja Newclid. "
        "Identifikatori `r32`, `r33` un `r38`–`r40` avota pakotnē vairs netiek izmantoti.",
        "",
        f"Pavisam ir {len(ALL_RULES)} likumi, Python noklusējuma kopā ir {len(default)}, Yuclid kopā — {len(yuclid)}.",
        "",
        "| Identifikators | Nosaukums Newclid pakotnē | Noklusējuma kopā | Yuclid kopā | Priekšnosacījumi => secinājumi |",
        "|---|---|---|---|---|",
    ]
    for rule in sorted(ALL_RULES, key=lambda r: r.id):
        flag_default = "izslēgts" if rule.id in off else ("jā" if rule.id in default else "")
        flag_yuclid = "jā" if rule.id in yuclid else ""
        body = f"{', '.join(rule.premises_txt)} => {', '.join(rule.conclusions_txt)}"
        lines.append(f"| {rule.id} | {rule.description} | {flag_default} | {flag_yuclid} | `{body}` |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--print", action="store_true")
    args = ap.parse_args()
    text = render()
    if args.print:
        print(text)
    else:
        (ROOT / "docs/rules.md").write_text(text)
        print("Atjaunots docs/rules.md")


if __name__ == "__main__":
    main()
