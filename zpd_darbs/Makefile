# Komandas palaiž no zpd_darbs. PY var norādīt uz projekta virtuālo vidi.
PY ?= $(shell if test -x ../.venv-newclid/bin/python; then echo ../.venv-newclid/bin/python; else echo python3; fi)
LATEXMK ?= latexmk

.PHONY: all figures english-figures latvian-figures paper paper-review paper-english paper-latvian paper-school-english preliminary draft presentation poster template publication submission submission-preview check check-school-papers check-defense clean
all: paper check-defense

# Ātra gatavo failu pārbaude bez apmācības vai jaunas PDF salikšanas.
check: check-school-papers check-defense
	$(PY) scripts/check_materials.py

check-school-papers:
	$(PY) scripts/check_materials.py --school-papers

check-defense:
	$(PY) scripts/check_materials.py --defense

figures:
	$(PY) scripts/make_figures.py

english-figures:
	$(PY) scripts/make_english_figures.py

latvian-figures:
	$(PY) scripts/make_english_figures.py --latvian

# Salikšanas starpfaili paliek pagaidu mapē. Esošo PDF aizstāj tikai pēc sekmīgas salikšanas.
define compile_tex
	@set -eu; work=$$(mktemp -d); trap 'rm -rf -- "$$work"' EXIT; \
	cd $(1); $(LATEXMK) $(3) -outdir="$$work" -interaction=nonstopmode -halt-on-error $(2).tex; \
	cp "$$work/$(2).pdf" $(or $(4),$(2).pdf)
endef

preliminary: paper

paper: paper-review paper-school-english

paper-review: figures
	$(call compile_tex,darbs,zpd,-lualatex,zpd-review.pdf)

paper-english: english-figures
	$(call compile_tex,arhivs,zpd-en,-lualatex)

paper-latvian: latvian-figures
	$(call compile_tex,arhivs,zpd-lv,-lualatex)

paper-school-english: figures english-figures
	$(call compile_tex,darbs,zpd-school-en,-lualatex)

draft: figures
	$(call compile_tex,arhivs/melnraksti,darbs,-lualatex)

template:
	$(call compile_tex,template,template,-pdf)

presentation:
	@set -eu; work=$$(mktemp -d); trap 'rm -rf -- "$$work"' EXIT; \
	libreoffice "-env:UserInstallation=file://$$work/profils" --headless --convert-to pdf \
	  --outdir "$$work" prezentacija/zpd-aizstavesana-*.pptx; \
	cp "$$work"/zpd-aizstavesana-*.pdf prezentacija/
	$(PY) scripts/build_web_slides.py

poster:
	$(PY) scripts/build_poster.py plakats

publication:
	PYTHONPATH=.. $(PY) -m bench.publish

submission: figures
	bash scripts/build_submission.sh

submission-preview:
	bash scripts/build_submission.sh preview

clean:
	@for ext in aux log out toc fls fdb_latexmk synctex.gz; do \
	  rm -f -- template/template.$$ext darbs/zpd.$$ext arhivs/melnraksti/darbs.$$ext; \
	done
