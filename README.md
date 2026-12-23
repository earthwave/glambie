![example workflow](https://github.com/earthwave/glambie/actions/workflows/glambie_test.yml/badge.svg)
![example workflow](https://github.com/earthwave/glambie/actions/workflows/glambie_deploy.yml/badge.svg)
# glambie
Public repository for the [Glacier Mass Balance Intercomparison Exercise (GlaMBIE)](https://glambie.org/).

## Installation
GLAMBIE requires Python 3.11 or newer.

### Installation For Use (requires Google Cloud authentication)
If you are willing to authenticate with the Google Cloud Platform, you can install this package without
having to clone this repository. This is a better option for those looking to simply use the software rather than develop it.
Note that you will need to authenticate with the Google Cloud anyway in order to access the submissions made to the GlaMBIE Submission System.

If you want to develop (i.e. change) this package, or you are unable to authenticate with the Google Cloud,
please read the "Installation For Development" section instead.

To work with the Google Cloud, first ensure that you have installed the [Google Cloud command line interface](https://cloud.google.com/sdk/docs/install).

Next, install the pip keyring backend necessary to authenticate with Google Cloud:
```
pip install keyrings.google-artifactregistry-auth
```

Authenticate with the google cloud in such a manner as to provide access to the GlaMBIE Submission System.
One means of doing this that works well in the terminal is:
```
gcloud auth application-default login
```

After that, you'll need to run:
```
gcloud auth application-default set-quota-project glambie
```

If you still experience access permissions errors when trying to load data from the GlaMBIE Submission System,
it is likely that you either intentionally do not have access (i.e. you are not a member of the GlaMBIE consortium),
or you have not yet requested access from [support@earthwave.co.uk](mailto:support@earthwave.co.uk).
When requesting access, please quote your full google email address.

The package can now be installed from the GlaMBIE Python Artifact repository: 
```
pip install glambie --extra-index-url https://europe-west1-python.pkg.dev/glambie/pr/simple
```

### Installation For Development (or when Google Cloud authentication is not possible)
To develop this package and/or install it without using the Google Cloud, clone this repository locally.
To do this, you'll need to authenticate with GitHub either using a [public / private key pair](https://docs.github.com/en/authentication/connecting-to-github-with-ssh):
```
git clone git@github.com:earthwave/glambie.git
```

Or using a [personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token) in place of a password:
```
git clone https://github.com/earthwave/glambie.git
```

After cloning the repository, change directories into the newly created glambie folder. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and sync the development environment:
```
uv sync --locked --dev
```

This creates the project environment in `.venv`, which VS Code can use as its Python interpreter. Run the tests with:
```
uv run --locked pytest
```

### Code-quality checks

The checks below also run in CI. Run them from the repository root.

#### Git hooks
Install [prek](https://prek.j178.dev/installation/) and the repository's pre-commit hooks:
```
uv tool install prek
prek install
```

The hooks run on applicable staged files when committing. Ruff's hooks format
files and apply available lint fixes, so review and stage any changes before
committing again. The other checks generally run against the whole project.
To run all pre-commit hooks against all tracked files:
```
prek run --all-files
```

Pytest is skipped by default at commit time. To include it for a commit, set
`RUN_TESTS_WITH_PREK=1`:
```
RUN_TESTS_WITH_PREK=1 git commit
```

You can also run the checks individually:

#### Lint
Ruff checks the Python code for lint errors:
```
uv run --locked ruff check glambie tests .github/scripts
```

#### Formatting
Check whether the Python code matches Ruff's formatting rules. This check reports
files that need formatting but does not modify them:
```
uv run --locked ruff format --check glambie tests .github/scripts
```

#### Docstrings
Pydoclint checks that docstrings follow the project's NumPy-style conventions:
```
uv run --locked pydoclint --skip-checking-short-docstrings=False --style=numpy glambie/ tests/ .github/scripts/
```

#### Code duplication
Arid checks for duplicated code:
```
uv run --locked arid .
```

#### Import contracts
Import Linter checks the dependency rules between project modules:
```
uv run --locked lint-imports
```

#### Dependencies
Deptry checks for dependency issues, such as missing or unused dependencies:
```
uv run --locked deptry .
```

#### Unused code
Vulture looks for potentially unused code:
```
uv run --locked vulture glambie tests
```

#### Type checking
Ty checks the code for type errors:
```
uv run --locked ty check
```

The type checker uses `ty-baseline.json` to record pre-existing diagnostics.
If you make a type fix that removes a pre-existing diagnostic, or intentionally
change the project's type-checking scope, update the baseline and review the
result:

```
uv run --locked ty check --update-baseline
git diff -- ty-baseline.json
```

Commit the baseline changes only after reviewing them. CI runs the baseline
update in the checkout and fails if `ty-baseline.json` would change, ensuring
new findings are not silently added to the baseline.

The ty baseline hook compares `ty-baseline.json` with a temporary regenerated baseline without modifying the
working file. If it is outdated, run `uv run --locked ty check --update-baseline`, then review and commit
the changes. The regular ty hook separately reports new findings.

Note that you will still need to complete the `gcloud auth` steps described in the previous section
to use data from the GLaMBIE Submission System. 

Pushing directly to main is prohibited. If you wish your work to be included, first push a separate branch to
the repository and then open a Pull Request. All branches that have not received a commit for more than 30 days
will be automatically deleted.

Note that for security reasons related to Earthwave's servers, only approved contributors may push to this repository.
If you wish to make a contribution but find that you are unable to push, please email livia@earthwave.co.uk in order to request access.

## Running GlaMBIE

After completing the Installation instructions above, you can use this package as follows:
```
uv run --locked python -m glambie <config_file>
```

e.g. 

For GlaMBIE-1:
```
uv run --locked python -m glambie configuration/0_parent_config_glambie_1.yaml
```

For GlaMBIE-2:
```
uv run --locked python -m glambie configuration/0_parent_config_glambie_2.yaml
```

## Versioning and releases
Versioning follows a simple model featuring three integers known as the major version, minor version and build number.
For example, in package version "v3.5.7", the major version is 3, the minor version is 5 and the build number is 7.

New versions of this package are automatically tagged and pushed to the Google Cloud Artifact Repo
when code is merged to main (i.e. when a Pull Request is closed). We also generate a GitHub release, although this is not otherwise used. Each new version will increment the build number
automatically. To change the major or minor build numbers, please change the contents of major_minor_version.txt.
Please also add a line in CHANGELOG.md (at the top of the file, so that reading down the file has the reader moving
backwards in time) at the same time describing what has been changed in the new major or minor version.

* The Major version should change when the package is entirely or almost entirely re-written.
This should happen every few years for a well-maintained package.
* The Minor version should change when new user-facing functionality is added to the package.
* The Build number should change whenever a bug is fixed or a small tweak is made to the package.

The deployment workflow generates `full_version.txt` and updates the project version with uv before building; the generated file is not committed.

New releases are assigned a DOI via Zenodo.