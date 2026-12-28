# Install your SharpNetOps profile

1. Create a **public** GitHub repository called `SharpNetOps` under the
   `SharpNetOps` account, or open the existing profile repository:
   https://github.com/SharpNetOps/SharpNetOps
2. Extract this ZIP and copy its contents into the repository root.
   Include the hidden `.github` directory. Do not copy an enclosing folder.
3. Commit and push to the default branch. The root README becomes your profile.
4. Open **Actions → Refresh profile statistics → Run workflow** and select
   the default branch. The workflow also runs daily (03:17 UTC).
5. If Actions cannot push, check whether Settings → Actions → General allows
   the requested workflow write permission, and whether your branch rules permit
   workflow commits. Do not disable existing security policies solely for this profile;
   adapt the workflow to your repository rules if needed.

The SVGs are stored in the repository; only the activity panel is regenerated.
The initial card deliberately contains no invented numbers.
The automatic workflow uses GitHub's built-in token, with repository contents
write access. No external service or additional secret is configured.

The metrics count owned public non-fork repositories and their stars, public
followers, and GitHub's returned contribution calendar for the past year.
The contribution calendar reflects what GitHub allows the workflow token to see;
it may differ from the signed-in profile view. A failed API call leaves the previous
activity image untouched.

## Local development

Requires Python 3 (standard library only).

```sh
python3 -m unittest discover -s tests -v
python3 scripts/update_stats.py --placeholder
```

To generate actual stats locally, provide an authorized GitHub token in the
`GH_TOKEN` environment variable using your shell or secret manager, then run
`python3 scripts/update_stats.py`. Never commit credentials.

Edit the copy and original pixel-style mascot drawings in `assets/system.svg`,
the project directory in `assets/projects.svg`, and the links in the README.
The cursor uses SVG animation; static renderers show a normal block cursor.

RepoRadar is intentionally not linked because its public repository URL was
not supplied. Add its link when it is available.
