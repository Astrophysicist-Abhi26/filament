# Runbook

## Before it goes public

The page shows a cartoon avatar and Riya's first name, no photo. To hide the avatar, set `portrait: ""` in `scraper/site.yaml`. Search engines are asked not to index the page, but anyone with the link can open it.

## 1. First deployment (about 15 minutes)

1. GitHub, **+ → New repository**, name `filament`, Public, without a README.
   (GitHub Pages on a free account needs a public repository.)
2. Push the folder:
   ```bash
   cd filament
   git init -b main
   git add -A
   git commit -m "Filament: openings and events for Riya"
   git remote add origin https://github.com/Astrophysicist-Abhi26/filament.git
   git push -u origin main
   ```
   A *workflow* scope error means the access token needs the `repo` and `workflow` scopes.
3. **Settings → Pages → Source: GitHub Actions.**
4. **Actions → "Update and publish" → Run workflow.** The first run takes 10 to 15 minutes. The site appears at
   `https://astrophysicist-abhi26.github.io/filament/`.
5. **Actions → "Build Android app" → Run workflow.** It puts `Filament.apk` on the Releases page, which the site's *Android app* button opens.

If the repository has another name, everything adapts, because the workflows read the name from GitHub.

## 2. After the first run

Open the **Sources** tab. Green is fine. Amber "unconfirmed address failing" means a page whose address was not tested:
ESO workshops, jobs.ac.uk, some AI lab boards. Find the right address, change the YAML entry, and check it with
`python scraper/doctor.py --only "<name>"`.

AAS, EURAXESS, Academic Positions, LinkedIn and X are not read automatically: they forbid or refuse it. The *Search elsewhere* tab opens them.
Worth a look by hand once a week, AAS above all. Pin a good find with **Add an opening or event**.

## 3. On her phone

Open the site, tap **Android app**, download, and allow installing from the browser when Android asks. iPhone: no `.apk` there. Tap **Get the app** on the page and follow the four steps.

## 4. Looking after it

* A failing source keeps its last good entries for 10 days.
* **Add an opening or event** in the footer opens a short form on GitHub. The entry appears after a few minutes and stays until the issue is closed.
* The **digest** issue gets a comment each day with the new matches. Watch the repository to receive it by e-mail.
* Check the dates in `programmes.yaml` and the curated list in `events.yaml` twice a year. Passed dates disappear by themselves.
* GitHub pauses scheduled runs in a repository without commits for 60 days and sends an e-mail. One click turns them on again.
