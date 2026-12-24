# New grad CS roles

A dashboard of new grad computer science roles at well-known employers. It deals 20 roles a day, tracks each application by stage, and shows typical pay where a source has it.

- `pull.py` downloads the public lists, filters them and writes `jobs.json`. The employer list is at the top of the file (`TIER1`, `TIER2`).
- `index.html` is the whole site.
- `.github/workflows/daily.yml` pulls the roles and deploys to GitHub Pages every day at 10:41 UTC, and on every push to `main`.

## Run it locally

```bash
python3 pull.py jobs.json && python3 -m http.server 8000
```

## Turn on GitHub Pages

In the repository, open Settings, then Pages, and set Source to **GitHub Actions**. Then run the workflow from the Actions tab.

A Pages site is public on the web even when its repository is private. Applications, notes and pay you enter are saved only in your own browser, never in the repository or the site. Use **Backup** in the tracker to move them to another browser.

Data: [SimplifyJobs](https://github.com/SimplifyJobs/New-Grad-Positions), [vanshb03](https://github.com/vanshb03/New-Grad-2027), [speedyapply](https://github.com/speedyapply/2027-SWE-College-Jobs).
