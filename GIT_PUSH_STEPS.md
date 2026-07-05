# Pushing branches & merging pull requests

Run `setup_git_history.sh` first (see that file's header comment). This
builds five feature branches locally: `feature/crud-routes`,
`feature/openfoodfacts-integration`, `feature/cli-client`,
`feature/test-suite`, `docs/readme` — each stacked on the previous one.

## 0. Create the GitHub repo

On github.com, create a **new, empty** repository — do **not** check
"Add a README" or "Add .gitignore" (that would create a commit that
conflicts with the history you just built locally). Copy its URL.

```bash
git remote add origin <your-repo-url>
```

## 1. Push and merge each branch, in order

Do this one branch at a time, in the order below — each branch depends on
the previous one already being merged into `main`.

**Important:** when merging on GitHub, use **"Create a merge commit"**
(not "Squash and merge" or "Rebase and merge"). Squashing rewrites history
and will make the next branch's pull request show every earlier commit
again as "new," since it no longer recognizes the squashed commit as an
ancestor.

For each branch, you have two options — pick whichever you're comfortable
with:

### Option A: GitHub CLI (`gh`) — faster, all from the terminal
Install from https://cli.github.com if you don't have it, then `gh auth login` once.

### Option B: GitHub's web UI
Push the branch, then GitHub shows a "Compare & pull request" button on
the repo page — click it, then "Merge pull request" (choosing "Create a
merge commit"), then "Delete branch" on the confirmation screen.

---

### main
```bash
git checkout main
git push -u origin main
```

### 1) feature/crud-routes
```bash
git push -u origin feature/crud-routes
# Option A:
gh pr create --base main --head feature/crud-routes \
  --title "Add CRUD routes for inventory items" \
  --body "Implements GET/POST/PATCH/DELETE for /items, with validation and 404/409 handling."
gh pr merge feature/crud-routes --merge --delete-branch
```

### 2) feature/openfoodfacts-integration
```bash
git push -u origin feature/openfoodfacts-integration
gh pr create --base main --head feature/openfoodfacts-integration \
  --title "Integrate OpenFoodFacts API" \
  --body "Adds /items/lookup (preview) and /items/import (fetch + save) backed by the OpenFoodFacts API."
gh pr merge feature/openfoodfacts-integration --merge --delete-branch
```

### 3) feature/cli-client
```bash
git push -u origin feature/cli-client
gh pr create --base main --head feature/cli-client \
  --title "Add CLI client" \
  --body "Command-line client (list/view/add/update/delete/lookup/import) that talks to the API over HTTP."
gh pr merge feature/cli-client --merge --delete-branch
```

### 4) feature/test-suite
```bash
git push -u origin feature/test-suite
gh pr create --base main --head feature/test-suite \
  --title "Add pytest suite" \
  --body "26 tests covering CRUD routes, the OpenFoodFacts integration (mocked), and the lookup/import routes."
gh pr merge feature/test-suite --merge --delete-branch
```

### 5) docs/readme
```bash
git push -u origin docs/readme
gh pr create --base main --head docs/readme \
  --title "Add project documentation" \
  --body "README with setup, API reference, CLI usage, and design notes."
gh pr merge docs/readme --merge --delete-branch
```

## 2. Verify

```bash
git checkout main
git pull
ls   # should show the full project
```

On GitHub: the repo's **Pull requests → Closed** tab should show all five,
merged; **Branches** should show only `main` left.

## 3. Submit

Copy the repo URL (`https://github.com/<you>/<repo>`) into the assignment's
submission field.
