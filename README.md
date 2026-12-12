# bijasa/.github

The organisation profile shown at [github.com/bijasa](https://github.com/bijasa).

- `profile/README.md` is the page itself.
- `profile/assets/` holds its animated SVGs, each in a dark and a light version. Fonts are subset and embedded, so nothing loads from a third party.
- `src/build.py` draws the SVGs; `src/readme.py` writes the README.

```sh
pip install fonttools brotli
python3 src/build.py     # add --offline to reuse src/languages.json
python3 src/readme.py
```

Colours come only from the Bijasa logo: ink `#18130e`, bone `#f4f0e7`, copper `#c3773e`.
