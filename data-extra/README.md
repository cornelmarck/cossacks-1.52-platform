# data-extra

Game files this repository adds on top of the original game data. The layout mirrors the
unpacked data folder (`<lang>/...`, matching `web/data/<lang>/`).

- `<lang>/TEXT/EXTRA.TXT`: text strings for options added in this repository, for example the
  "No Mortars" choice of the Cannons setting. The engine loads every `TEXT/*.TXT` file of the
  current language and looks strings up by key, so new keys go here instead of into the
  original `START.TXT`. Use the same format and encoding as the game's own text files:
  `KEY text` per line, CRLF line endings, English in ASCII and Russian in Windows-1251.

CI copies these files into the game data while packaging (`ci/apply_data_extra.py`). To use
them in a local build, run:

```sh
python3 ci/apply_data_extra.py web/data
```
