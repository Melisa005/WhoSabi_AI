# Publish this project to a **private** GitHub repository

This ZIP is a **repository-ready folder**, not an already-created GitHub repository. No GitHub account connection or remote was created on your behalf.

## Option A: VS Code + Git Bash (recommended)

1. Extract the ZIP to its **own folder** (do not overlay your existing project unless you have compared the files).
2. Open that folder in VS Code and open **Terminal → New Terminal** (Git Bash).
3. Run the tests from this folder: `python -m pytest -v` (after installing requirements).
4. Visit https://github.com/new and create a repository named `whosabi-ai-profile-builder`, with **Private** visibility. Leave README/.gitignore/license initialization unchecked because these files already exist locally.
5. In the project terminal, run:

```bash
git init
git branch -M main
git add .
git status
git commit -m "Initial WhoSabi AI Profile Builder"
git remote add origin https://github.com/YOUR_USERNAME/whosabi-ai-profile-builder.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username. Sign in through the method Git requests. Never paste a personal access token into the repository or committed files.

Before `git commit`, verify `git status` does **not** include `.env`, `.venv`, credentials, survey respondent data, or caches.

## Option B: GitHub web upload

Create a **Private** repository, then use **Add file → Upload files** to add the extracted repository contents. This is possible for small repositories but may be less convenient than Git for subfolders and future changes.

## Collaborating privately

In the repository, open **Settings → Collaborators and teams** (wording may vary) and invite only the teammates who need access.

## Switching to public later

When the team has approved public release and you've reviewed the history for private information, go to repository **Settings → General → Danger Zone → Change repository visibility**. Carefully read the consequences before selecting Public. Making the repository public exposes its Git history, not just the latest files. If any secrets were ever committed, remove/rotate them first.

**Do not add an open-source license until the team clarifies ownership and permission to distribute.**

Official references:
- GitHub repository creation: https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository
- Repository visibility: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility
