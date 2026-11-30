# ZPD darbs

Everything for the written ZPD paper: the official guidelines, a LaTeX
template that follows them, the written research paper, and the scripts that build its figures and tables from `results/`.

| path | what |
|---|---|
| `vadlinijas/vadlinijas_zpd_2026_2027.pdf` | official VIAA guidelines (2026), the source of every formatting rule |
| `vadlinijas/example_rtu_izv.pdf` | example RTU IZV paper, the source of the look (logo, title page, captions) |
| `template/zpd.cls` | document class for A4, 2.5 cm margins, 12 pt body text, single spacing, 16/14 pt bold headings, justified paragraphs and page numbers from the introduction |
| `template/template.tex` | empty template in the structure of guidelines section 2 (title page, both abstracts, contents, introduction, chapters, conclusions, sources, appendices) |
| `template/logo_rtu_izv.png` | RTU Inženierzinātņu vidusskola logo, taken from `zpd_darbs/vadlinijas/example_rtu_izv.pdf` (the reference for the look: title page, captions); change with `\logotips{...}` |
| `preliminary/template_preliminary.tex` | research paper source, shared by the public and submission builds |
| `preliminary/tituldati.example.tex` | blank metadata example for the private submission build |
| `scripts/make_figures.py` | builds `figures/*.pdf` and `tables/*.tex` from `results/` |
| [prezentacija/](prezentacija/) | eight-slide Latvian talk, timed notes, editable diagrams and generated data |
| `figures/`, `tables/` | generated; rebuild with `make figures` |

[Read the published paper](https://zpd.aniwe.me/paper.pdf) or open the [archived public edition](preliminary/template_preliminary.pdf). The named submission edition is built locally.

## Build

```bash
cd zpd_darbs
make            # figures + template.pdf + template_preliminary.pdf
make preliminary
make presentation  # LuaLaTeX and Liberation Sans
```

Needs TeX Live (`pdflatex` for the blank template, `lualatex` for the paper and slides, `latexmk`, and `texlive-lang-european` for Latvian)
and `../.venv-newclid` with matplotlib. The public LuaLaTeX build uses Times New Roman when available. Its fallbacks are [TeX Gyre Termes](https://ctan.org/pkg/tex-gyre-termes) and Liberation Serif.

To use an activated local Python environment, pass `make PY="$(command -v python)" preliminary`. For a host without TeX, rebuild the tables and HTML with that interpreter, then compile the existing TeX source in a container. From this directory:

```sh
make PY="$(command -v python)" figures publication
docker build -t zpd-paper-local - < Dockerfile
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e SOURCE_DATE_EPOCH=1795989600 -e FORCE_SOURCE_DATE=1 \
  -v "$PWD:/paper" -w /paper/preliminary zpd-paper-local \
  latexmk -lualatex -interaction=nonstopmode -halt-on-error template_preliminary.tex
```

To build the presentation with the same image, run these commands from `zpd_darbs/` with the project environment activated:

```sh
make PY="$(command -v python)" publication
python scripts/presentation_data.py
docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e SOURCE_DATE_EPOCH=1795305600 -e FORCE_SOURCE_DATE=1 \
  -v "$PWD:/paper" -w /paper/prezentacija zpd-paper-local \
  latexmk -lualatex -interaction=nonstopmode -halt-on-error prezentacija.tex
```

## Public research draft

The 30 November public release has 19 A4 pages, with 16 pages through the bibliography and three one-page appendices, and embeds TeX Gyre Termes. The public title page credits Aleksandrs Adrians Bičkovs as author and Artūrs Ķempelis as supervisor. The second appendix works through the perpendicular foot recovered on the 2021 Baltic Way selection problem and draws the geometry of its source-compatible replay. The third appendix lists all 13 native deduction saturations with their midpoint counts, winning ranks and a construction or signed-area proof for each case. The local replication paragraph comes from `tables/local_eval.tex`. Regenerate it with `python -m bench.publish` at the repository root before rebuilding the PDF after changes to the archived results.

## Submission PDF

From `zpd_darbs/`, copy the blank example to your local title file. Enter the confirmed institution, scientific field, author, supervisor, city and year. The example also accepts a consultant and alternative Latvian role labels. The build uses the author name on the title page and both abstracts. The local file and generated PDF are ignored by Git.

```sh
cp -n preliminary/tituldati.example.tex preliminary/tituldati.local.tex
# Fill in preliminary/tituldati.local.tex before building.
make submission
```

The target uses the existing figures and tables. Run `make figures publication` first if you changed the research records. It requires LuaLaTeX, `latexmk`, Poppler (`pdffonts`) and licensed Times New Roman regular, bold, italic and bold italic faces available to LuaLaTeX. Times New Roman comes with supported Microsoft products under their license terms. A local TeX tree is another way to make licensed font files available to LuaLaTeX. Put the files under the tree's `fonts/truetype/` directory and use the same `TEXMFHOME` for `luaotfload-tool --update` and `make submission`. [Microsoft font information and licensing](https://learn.microsoft.com/en-us/typography/font-list/times-new-roman)

On success, the checked copy is `preliminary/submission-build/submission.pdf`. The target checks that both abstracts fit on page 2, counts up to 16 pages through the bibliography, checks the appendix allowance and verifies the font embedded on the title and abstract pages. The mathematical symbols and literal code use their existing TeX fonts. `make submission-preview` builds a labeled one-page cover preview at `preliminary/submission-build/title-preview.pdf` using the public font selection. Review the final rendered submission PDF, research conclusions and identifying details before handing it to the school’s designated coordinator. [VIAA guidelines, pp. 12–13, 16–17 and appendix 3](https://www.viaa.gov.lv/lv/media/51750/download?attachment=) · [Conference rules, §18.5](https://www.viaa.gov.lv/lv/media/51747/download?attachment=)

## What the class implements

| guideline | class |
|---|---|
| title page (appendix 3) | `\titullapa` with `\skola`, `\nosaukums`, `\nozaru`, `\autors`, `\vaditajs`, `\konsultants`, `\pilseta`, `\gads` |
| both abstracts on one page, at most 5 keywords | `\anotacijulapa`, `anotacija` environment, `\atslegvardi` |
| unnumbered introduction, conclusions and sources, all in the contents | `\nenumuretanodala{...}`, `\saturs` |
| page numbers visible from the introduction | `\pamatteksts` |
| figure captions below, table titles above, numbered | `1. attēls.` / `1. tabula.` via `caption` |
| conclusions as numbered theses | `secinajumi` environment |
| in-text references, variant 1 (appendix 4) | `\atsauce{Trinh u.c., 2024, 478}` → (Trinh u.c., 2024, 478) |
| sources list, alphabetical, not justified (appendix 5) | `avoti` environment with `\avots` |
| appendices numbered, in the contents | `\pielikums{Title}` |
