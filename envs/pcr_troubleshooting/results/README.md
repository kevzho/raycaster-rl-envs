# Results

Each `run_eval.py` run creates `<agent>_<timestamp>/`:
- `summary.json`: case accuracy, pair accuracy, pass^k (cases and pairs), pair flags, failure types
- `episodes/<case>_r<n>.json`: gold, grade, the full action/observation trajectory, any model
  text, and `served_model` (the model id the server reported)

The scripted baselines (oracle, keyword, always_reprepare_template) are already here.
