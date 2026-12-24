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

## Privacy

- There are no accounts, no server and no analytics. The repository and the site hold only public job listings.
- Each visitor's settings, applications, notes and pay stay in that visitor's own browser (`localStorage`). Two people using the same site never see each other's data, and neither does the site's owner.
- On a shared computer, use **Backup**, then **Erase my data** in the tracker when finished.
- Never commit a backup: it holds your applications and notes. `.gitignore` skips files named `backup*`, resumes and `.env` files as a safety net.

## Make it your own

Anyone can use the site as it is: open **Match settings** and choose role types, locations, degree, work authorization and favorite companies. To run your own copy, fork the repository, enable workflows in the Actions tab, turn on Pages as above, and edit the employer lists in `pull.py`.

Data: [SimplifyJobs](https://github.com/SimplifyJobs/New-Grad-Positions), [vanshb03](https://github.com/vanshb03/New-Grad-2027), [speedyapply](https://github.com/speedyapply/2027-SWE-College-Jobs).
