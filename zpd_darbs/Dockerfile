FROM python:3.13-slim
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends latexmk texlive-latex-extra texlive-lang-european texlive-fonts-recommended lmodern && rm -rf /var/lib/apt/lists/*
# LuaLaTeX un fonti latviešu rakstiskā darba salikšanai.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends texlive-luatex fonts-liberation fonts-texgyre poppler-utils && rm -rf /var/lib/apt/lists/*
