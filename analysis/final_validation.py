"""Generate a reproducible stratified PR validation sample."""
from pathlib import Path
import pandas as pd

DATA = Path("../specmine-official/data")
OUT = Path("results")
SEED = 42

prs = pd.read_parquet(DATA / "pull_requests.parquet")

prs["cochange"] = (
    prs["n_spec_files"].gt(0)
    & prs["n_code_files"].gt(0)
)

unique = (
    prs.groupby(["repo_name", "pr_number"])
    .agg(
        predicted_cochange=("cochange", "any"),
        n_tools=("tool", "nunique"),
        tools=("tool", lambda x: ";".join(sorted(set(x))))
    )
    .reset_index()
    .sort_values(["repo_name", "pr_number"])
)

unique["stratum"] = "single_tool_negative"

unique.loc[
    unique["predicted_cochange"],
    "stratum"
] = "single_tool_positive"

unique.loc[
    unique["n_tools"].gt(1),
    "stratum"
] = "multi_tool"

samples = []

for stratum, group in unique.groupby("stratum"):
    if stratum == "multi_tool":
        selected = group.copy()
    else:
        selected = group.sample(
            n=min(20, len(group)),
            random_state=SEED
        ).copy()

    selected["population_size"] = len(group)
    selected["sample_size"] = len(selected)
    selected["sampling_weight"] = len(group) / len(selected)

    samples.append(selected)

sample = pd.concat(samples, ignore_index=True)

sample = sample.sample(
    frac=1,
    random_state=SEED
).reset_index(drop=True)

sample.insert(0, "sample_id", range(1, len(sample) + 1))

sample["github_url"] = (
    "https://github.com/"
    + sample["repo_name"]
    + "/pull/"
    + sample["pr_number"].astype(str)
    + "/files"
)

OUT.mkdir(exist_ok=True)

sample.to_csv(
    OUT / "validation_sample.csv",
    index=False
)

# Separate review sheet hides the predicted classification.
review = sample[
    ["sample_id", "github_url", "tools"]
].copy()

review["observed_spec"] = ""
review["observed_code"] = ""
review["review_status"] = ""
review["notes"] = ""

review.to_csv(
    OUT / "validation_review.csv",
    index=False
)

print(sample.groupby("stratum").size())
print(f"\nTotal sampled PRs: {len(sample)}")
print("Random seed:", SEED)
print("\nCreated:")
print("results/validation_sample.csv")
print("results/validation_review.csv")
