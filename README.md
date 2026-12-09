# SpecMine Research — CS 499

## Overview

This study investigates the relationship between specification changes
and source code changes in specification-driven software development
using the SpecMine dataset.

The study combines dataset-level pull request analysis, data quality
assessment, stratified validation, and verified GitHub commit analysis.

## Research Questions

- RQ1a: How often do specification-related pull requests also modify
  source code within the same pull request?

- RQ1b: When verified commit histories are available, do specification
  changes occur before, alongside, or after source code changes?

The original research question concerning specification-to-code
references was removed to prioritize commit membership verification
and classification validation.

## Dataset

Official SpecMine repository:
https://github.com/shyamagarwal13/specmine-official

Dataset archive:
https://doi.org/10.5281/zenodo.22102779

Dataset repository revision used:

    9fbb61541046cb2fb770fa944192a3fc0b64a9b1

The exact local dataset files are identified by their SHA-256
checksums in:

    results/dataset_sha256.csv

The dataset release label could not be independently confirmed.
The repository revision and file checksums are provided to identify
the analyzed snapshot precisely.

Raw dataset files are not redistributed in this repository.

## Research Environment

The analysis was performed on Linux using:

- Python 3.12.3
- GitHub CLI 2.45.0
- NumPy 2.5.5
- pandas 3.1.2
- PyArrow 26.0.1
- python-dateutil 4.0.0
- tzdata 2026.6

Python dependencies are pinned in requirements.txt.

## Installation

Clone the research repository:

    git clone https://github.com/Btavares64/specmine-research.git
    cd specmine-research

Create and activate a Python virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Clone the official dataset repository alongside this repository:

    git clone https://github.com/shyamagarwal13/specmine-official.git ../specmine-official
    git -C ../specmine-official checkout 9fbb61541046cb2fb770fa944192a3fc0b64a9b1

Follow the official SpecMine instructions to obtain the dataset.

The expected dataset directory is:

    ../specmine-official/data/

Verify that the dataset files match the checksums recorded in
results/dataset_sha256.csv before running the analysis.

## Reproducing the Analysis

Run the following commands from the research repository root.

### 1. Data Quality Analysis

    python3 analysis/final_data_quality.py

This script examines duplicate records, missing keys, referential
integrity, timestamp validity, and consistency between dataset tables.

### 2. Co-change Analysis

    python3 analysis/final_cochange.py

Pull requests are deduplicated using the combination of repository
name and pull request number.

A unique PR is classified as containing co-change when at least one
associated tool-specific record reports both specification and
source code changes.

### 3. Stratified Validation Sample

    python3 analysis/final_validation.py

The validation sample uses random seed 42.

| Stratum | Population | Sample |
|---|---:|---:|
| Single-tool co-change | 4292 | 20 |
| Single-tool non-co-change | 1022 | 20 |
| Multi-tool PRs | 8 | 8 |
| Total | 5322 | 48 |

All eight multi-tool PRs were included to investigate classification
behavior across overlapping specification tools.

### 4. GitHub Evidence Collection

The collected GitHub evidence is stored in:

    results/github_evidence/
    results/commit_evidence/

Cached evidence should be used when reproducing the reported results,
because live GitHub repository information may change over time.

To retrieve evidence again, install GitHub CLI and authenticate:

    gh auth login

Then execute:

    python3 analysis/final_fetch_evidence.py
    python3 analysis/final_fetch_commits.py

These scripts retrieve changed file paths, PR commit membership,
commit identifiers, parent relationships, and associated metadata.

GitHub API retrieval failures are recorded rather than interpreted
as an absence of changes.

### 5. Classification and Timing Analysis

    python3 analysis/final_classify.py

This script applies an independently defined path-based classification
rubric to the collected GitHub evidence.

Specification files are distinguished from general documentation,
configuration files, specification templates, and AI tool instructions.

Source code includes recognized programming-language source files
and test code.

Commit timing is evaluated using verified PR commit membership and
commit ancestry rather than repository-level timestamp overlap alone.

## Results

### Dataset-Level Co-change

| Metric | Result |
|---|---:|
| PR records | 5335 |
| Unique PRs | 5322 |
| Repositories | 229 |
| Unique PRs containing co-change | 4300 |
| Unique PRs without co-change | 1022 |
| Co-change rate | 80.8% |
| Multi-tool PRs | 8 |

The official loader's separate row-level touches_code measure was
4294 of 5335 records (80.5%).

The two measures use different counting bases and classification
definitions and should not be treated as identical.

### Data Quality

The analysis identified:

- 13 additional PR records associated with repeated PR keys.
- No fully identical PR records.
- 1150 additional file-change records associated with repeated
  repository, PR number, and file-path keys.
- 880 distinct repeated file-change keys.
- All repeated file-change keys occurred across tool associations.
- No repeated file-change keys within the same tool.
- 22 repeated file-change keys with conflicting specification flags.
- 27 disagreements between the row-level touches_code measure
  and the specification/code count-based classification.

### Co-change by Tool

| Tool | Co-change PRs | PRs | Rate |
|---|---:|---:|---:|
| agent_os | 3 | 4 | 75.0% |
| claude_code | 52 | 67 | 77.6% |
| codex | 15 | 15 | 100.0% |
| conductor | 36 | 49 | 73.5% |
| cursor | 2 | 2 | 100.0% |
| moai | 84 | 187 | 44.9% |
| opencode | 3 | 3 | 100.0% |
| openspec | 2922 | 3523 | 82.9% |
| speckit | 1193 | 1482 | 80.5% |
| trae | 3 | 3 | 100.0% |

Tool-specific groups overlap because some PRs are associated with
multiple tools. Small tool populations should be interpreted
cautiously.

### Classification Validation

| Metric | Result |
|---|---:|
| Sampled PRs | 48 |
| Available PRs | 47 |
| Unresolved PRs | 1 |
| Classification agreements | 39 |
| Classification disagreements | 8 |
| Raw disagreement rate | 17.02% |
| Weighted estimated disagreement rate | 2.13% |

The weighted estimate accounts for the unequal sampling fractions
across strata and assumes the unavailable PR is comparable to the
available PRs in its stratum.

The disagreement rate measures differences between the original
dataset-derived classification and the independent path-based rubric.
It is not a definitive estimate of dataset labeling errors.

Six of the eight disagreements occurred among multi-tool PRs.

One sampled PR, carverauto/serviceradar #2519, remained unresolved
because GitHub returned HTTP 422 when generating its diff.

### Verified Commit Timing

The GitHub evidence contained 194 unique repository/commit pairs
associated with 47 available sampled PRs.

| Timing classification | PRs |
|---|---:|
| Specification before code | 1 |
| Same commit only | 7 |
| Specification after code | 1 |
| Mixed ordering | 15 |
| No net co-change under independent rubric | 23 |
| Unresolved | 1 |
| Total | 48 |

Among the 24 PRs classified as containing net co-change under the
independent rubric, mixed ordering was the most frequent outcome.

These results describe the sampled PRs and should not be interpreted
as population-wide commit timing estimates.

## Replication Materials

### Analysis Scripts

| Script | Purpose |
|---|---|
| final_data_quality.py | Dataset integrity and duplicate checks |
| final_cochange.py | Unique PR and tool-specific co-change analysis |
| final_validation.py | Stratified random sampling |
| final_fetch_evidence.py | GitHub PR evidence retrieval |
| final_fetch_commits.py | Individual commit evidence retrieval |
| final_classify.py | Path classification and commit timing |
| checkpoint2_cochange.py | Earlier co-change analysis |
| checkpoint2_timing.py | Earlier exploratory time-window analysis |

The checkpoint scripts are retained for historical transparency.
The original time-window analysis does not establish commit
membership and is not used as verified timing evidence.

### Generated Results

| File | Purpose |
|---|---|
| dataset_sha256.csv | Dataset integrity checksums |
| data_quality.csv | Dataset quality measurements |
| repeated_file_keys.csv | Repeated file-change keys |
| pr_file_consistency.csv | PR and file-record consistency checks |
| cochange_summary.csv | Overall co-change measurements |
| cochange_by_tool.csv | Tool-specific measurements |
| unique_pr_classifications.csv | Deduplicated PR classifications |
| validation_sample.csv | Fixed stratified sample |
| validation_review.csv | Original review worksheet |
| path_validation.csv | PR-level classification results |
| path_audit.csv | File-level classification audit |
| verified_timing.csv | Commit timing classifications |
| github_evidence/ | Retrieved PR evidence |
| commit_evidence/ | Retrieved commit evidence |

## Limitations

- The SpecMine sample is not representative of all GitHub repositories.
- File-path classification may misidentify unconventional
  specifications or source code files.
- Classification disagreements do not necessarily indicate
  incorrect original dataset labels.
- Validation was AI-assisted and path-based rather than a fully
  independent human content-level review.
- One sampled PR could not be retrieved from GitHub.
- Commit timing was investigated only within the stratified sample.
- Commit ordering does not establish when requirements were
  originally conceived or whether specifications caused code changes.
- Live GitHub evidence may change after collection.
- The analysis was reproduced in the original research environment.
  Independent reproduction by another research group was not conducted.

## Ethical Considerations and AI Assistance

This study uses publicly available software repository metadata.

The analysis focuses on aggregate development practices rather than
evaluating individual developers.

Generative AI was used to assist with Python script development,
data analysis, classification of GitHub evidence, and manuscript
preparation. Reported quantitative results were derived from the
SpecMine dataset and GitHub REST API.

Scripts, classification rules, cached evidence, and generated
results are provided to support transparency and reproducibility.

