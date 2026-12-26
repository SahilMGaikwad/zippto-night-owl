# Deployment and submission checklist

**Do not submit until all three URLs open without login and you have personally reproduced and reviewed the analysis.** The public repository is SahilMGaikwad/zippto-night-owl; verify the deployed app independently before submission.

## 1. Public GitHub repository

1. Extract the ZIP to a project folder. Open it in VS Code and run the local commands in README.md.
2. Verify every test passes and open the dashboard, report and SQL file.
3. Sign in to your own GitHub account. Create a NEW public repo named `zippto-night-owl`, no initial README, .gitignore or license. Confirm created after the brief unlock time.
4. In the terminal inside the extracted project (replace USER with your GitHub username):

```bash
git init -b main
git add .
git commit -m "Build Zippto Night Owl decision intelligence"
git remote add origin https://github.com/SahilMGaikwad/zippto-night-owl.git
git push -u origin main
```

Sign in to GitHub when prompted using your normal approved authentication method. Alternatively install GitHub CLI and use `gh auth login` then `gh repo create zippto-night-owl --public --source=. --remote=origin --push` after commit (instead of manually creating the repo/remote). If Git requests name/email, configure your own identity. Do not use anyone else's credentials.

Repo URL: `https://github.com/SahilMGaikwad/zippto-night-owl`. Verify incognito. Review repository contents and data-use permissions; no secrets or raw ZIP included.

## 2. Streamlit link

1. Sign in to Streamlit Community Cloud using GitHub, create/deploy a new app.
2. Choose your public repo, branch `main`, file `app.py`. Use compatible Python 3.11 or 3.12 and ensure requirements.txt is detected.
3. Choose a memorable URL if available, deploy and wait for the build. Confirm app sharing is public.
4. Test all seven pages, city/hour band/week/group/store filters, simulator and query assistant in an incognito browser. Confirm on default filters 173,726 orders and ₹77.13 overall CM/order; choose Night only and confirm 29,343 orders and ₹-21.52 CM/order. Test no-selection state.
5. Copy the actual deployment URL (do not guess it).

## 3. Report

The PDF is at `Zippto_Night_Owl_Report.pdf` in the repo. Use the public GitHub file URL:
`https://github.com/SahilMGaikwad/zippto-night-owl/blob/main/Zippto_Night_Owl_Report.pdf`
Open incognito to verify that PDF viewing works. A public Google Drive link is another option.

## 4. Suggested three-line description (edit after personally reviewing)

Zippto Night Owl analyzes 316,981 cleaned orders to evaluate midnight-delivery profitability, customer behavior and the free-delivery experiment.
Built a reproducible Pandas/SQLite pipeline, customer-level statistical tests, and a filtered Streamlit dashboard with SQL answers, forecast and fee-volume scenarios.
Next: run a city-specific paid-night pilot with pre-registered incremental-margin and retention guardrails.

## 5. Final checks

- [ ] GitHub URL public, new repo; source code and all SQL included
- [ ] Dashboard URL actual, working for logged-out users; all filters and drill-down tested
- [ ] Report public; all 12 queries/answers and page 1 CFO memo visible
- [ ] Rebuilt from official dataset; compare calculations and review AI disclosure
- [ ] Rehearse walkthrough and understand every important decision
- [ ] Enter actual URLs; do not accept contest declaration until true
- [ ] Submit before 27 Dec 2026 11:59 PM IST, then keep URLs active
