# Results

Each `run_eval.py` run creates `<agent>_<timestamp>/`:
- `summary.json`: case accuracy, pair accuracy, pair flags, failure types
- `episodes/<case>_r<n>.json`: gold answer, grade, the full action/observation trajectory, and
  any model text. These are the "example episodes" to show on Friday.

The scripted baseline runs (oracle, always_retest, always_escalate, keyword) are already here.
