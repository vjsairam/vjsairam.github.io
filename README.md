# Sai Ram's portfolio

[Consulting services](https://vjsairam.com/services/) · [Tools](https://vjsairam.com/tools/) · [Engineering notes](https://vjsairam.com/notes/)

Sai Ram maintains this static site on GitHub Pages. HTML, CSS and JavaScript run directly in the browser. The explorer and dashboard use published lab data and a pinned Chart.js build from cdnjs. The EKS calculator runs locally in the browser. Contact links open the visitor's email application.

## Preview and check

Use Python 3.12. Install Playwright in a virtual environment outside the site directory, then run these commands from the repository root.

```sh
python3 -m pip install playwright==1.58.0
python3 -m playwright install chromium
python3 tests/check_site.py
python3 -m http.server 8765 --bind 127.0.0.1
```

In a second terminal with the same environment, run the browser checks.

```sh
python3 tests/browser_check.py http://127.0.0.1:8765
```

The charts require internet access. Check links, phone layouts and both color schemes before opening a PR. GitHub Pages publishes the approved changes from `master` to the domain in `CNAME`.

## Keep the evidence current

* For a new article, add its page under `notes/`, link it from the index and update `notes/feed.xml` and `sitemap.xml`. Use the public canonical URL with a trailing slash. Check the source links and describe the limits of each measurement.
* When [EKS pricing](https://aws.amazon.com/eks/pricing/) changes, update the dated example, the cents per cluster hour in `eks-cost/cost.js`, and the independent expectations in the browser checks.
* To rebuild the inference data, install PyYAML 6.0.2 and run both Python scripts in `tools/` with the path to a checkout of [the inference benchmark](https://github.com/vjsairam/ai-inference-cost-optimization) as their argument. CI checks the committed data against the published benchmark.
* Keep customer records, unpublished results, credentials, personal contact lists and website traffic reports out of this public repository.
