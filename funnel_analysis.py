"""
Signup/Checkout Funnel Drop-off Analysis
=========================================
Input : funnel_events_sample.csv  (columns: user_id, step, timestamp)
Output: funnel_summary.csv, funnel_chart.png, printed report

Methodology
-----------
- Fixed funnel order is defined explicitly (steps are not alphabetically
  or numerically sortable).
- Duplicate (user_id, step) events are dropped before counting.
- Many users skip logging intermediate steps (e.g. go straight from
  visited_site -> signup_started -> purchase_completed with no
  details_filled/email_verified row). To avoid undercounting these users,
  a user is counted as having "reached" stage N if their furthest logged
  stage is >= N, not only if stage N itself was explicitly logged.
- Conversion rate at each stage = users at stage N / users at stage N-1
  (stage-to-stage, NOT stage-to-start).
- Drop-off is reported both as absolute users lost and as conversion %,
  since they can disagree on which stage looks "worst".
"""

import pandas as pd
import matplotlib.pyplot as plt

INPUT_CSV = "/mnt/user-data/uploads/funnel_events_sample.csv"

FUNNEL_ORDER = [
    "visited_site",
    "signup_started",
    "details_filled",
    "email_verified",
    "purchase_completed",
]


def load_and_clean(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["timestamp"])
    before = len(df)
    df = df.drop_duplicates(subset=["user_id", "step"])
    dropped = before - len(df)
    if dropped:
        print(f"Dropped {dropped} duplicate (user_id, step) rows")
    return df


def build_funnel(df: pd.DataFrame) -> pd.DataFrame:
    stage_rank = {s: i for i, s in enumerate(FUNNEL_ORDER)}
    df = df.copy()
    df["stage_rank"] = df["step"].map(stage_rank)

    furthest = df.groupby("user_id")["stage_rank"].max()
    stage_counts = {
        stage: int((furthest >= rank).sum())
        for stage, rank in stage_rank.items()
    }

    funnel = pd.DataFrame(
        {"stage": FUNNEL_ORDER, "users": [stage_counts[s] for s in FUNNEL_ORDER]}
    )
    funnel["conversion_pct"] = (
        funnel["users"] / funnel["users"].shift(1) * 100
    ).round(1)
    funnel.loc[0, "conversion_pct"] = 100.0
    funnel["users_lost"] = (
        (funnel["users"].shift(1) - funnel["users"]).fillna(0).astype(int)
    )
    return funnel


def time_to_convert(df: pd.DataFrame) -> None:
    first_ts = df.groupby(["user_id", "step"])["timestamp"].min().unstack()
    print("\nTime-to-convert (median minutes, consecutive stage pairs)")
    for a, b in zip(FUNNEL_ORDER[:-1], FUNNEL_ORDER[1:]):
        if a in first_ts.columns and b in first_ts.columns:
            delta = (first_ts[b] - first_ts[a]).dropna()
            delta = delta[delta.dt.total_seconds() >= 0]
            if len(delta):
                mins = delta.dt.total_seconds() / 60
                print(f"  {a} -> {b}: median {mins.median():.1f} min (n={len(mins)})")
            else:
                print(f"  {a} -> {b}: not enough paired events to compute")


def plot_funnel(funnel: pd.DataFrame, worst_stage: str, out_path: str) -> None:
    colors = ["#2a78d6" if s != worst_stage else "#eb6834" for s in funnel["stage"]]
    plt.figure(figsize=(8, 5))
    bars = plt.bar(funnel["stage"], funnel["users"], color=colors)
    for bar, users in zip(bars, funnel["users"]):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2,
            str(users),
            ha="center",
            fontsize=10,
        )
    plt.title("Signup/checkout funnel — users reaching each stage")
    plt.ylabel("Unique users")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def main():
    df = load_and_clean(INPUT_CSV)
    funnel = build_funnel(df)

    print("\nFUNNEL TABLE")
    print(funnel.to_string(index=False))

    worst = funnel.iloc[1:].loc[funnel["users_lost"].idxmax()]
    print(
        f"\nBiggest drop-off (by users lost): {worst['stage']} "
        f"(-{int(worst['users_lost'])} users, {worst['conversion_pct']}% conversion)"
    )

    time_to_convert(df)

    funnel.to_csv("/mnt/user-data/outputs/funnel_summary.csv", index=False)
    plot_funnel(funnel, worst["stage"], "/mnt/user-data/outputs/funnel_chart.png")
    print("\nSaved funnel_summary.csv and funnel_chart.png")


if __name__ == "__main__":
    main()
