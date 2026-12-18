# outfmur.github.io

Source of https://outfmur.github.io/, notes on practical AI agent workflows and engineering discipline.

- `src/*.md`: post sources with front matter (`title`, `date`, `author`, `slug`).
- `build.py`: generates `index.html`, `posts/<slug>/index.html` and `feed.xml`. Needs Python 3 and the `markdown` package.
- `.nojekyll`: GitHub Pages serves the generated files as they are.

Add a post: put a Markdown file in `src/`, run `python3 build.py`, commit and push to `main`.
