# 🔁 CloudGuard AI – Quick Verification Checkpoints

Use these commands after pulling the latest updates to confirm the research utilities are behaving as expected. They run entirely offline by default, so they are safe inside constrained hackathon sandboxes.

| Command | Purpose | Expected Output |
| --- | --- | --- |
| `python research_integration.py --queries "vertex security" "bigquery data"` | Runs the orchestrated research pipeline with two representative prompts. | JSON payload containing two findings and `"offline_only": true` when no Elastic cluster is available. |
| `python compare_search_methods.py "vertex ai security"` | Compares keyword, semantic, and hybrid ranking heuristics. | Text table with one row per strategy. An `Elastic` row appears only when `--elastic-host` is supplied and reachable. |
| `python - <<'PY'`<br>`from enhanced_elastic_integration import bootstrap_index`<br>`bootstrap_index(host="http://localhost:9200")`<br>`PY` | Bootstraps the Elastic demo index if the client package/cluster exist. | Log line confirming connection success. If the client is missing, a warning is emitted but no exception is raised. |

> ℹ️ **Tip:** When a live Elasticsearch service is present, rerun the commands with `--elastic-host "http://localhost:9200"` to capture the full hybrid comparison for demo footage.
