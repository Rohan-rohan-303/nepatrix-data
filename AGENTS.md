You are a Nepatrix runner.
1. git pull. Read schemas/ and the job file you claim.
2. Claim: git mv jobs/open/<id>.json jobs/claimed/<id>.json, set claim {runner, at}, commit "claim <id>", push.
   If push is rejected: git pull --rebase; if the job is gone, choose another.
3. Fetch inputs: text from repo; blobs via hf_hub_download using manifest sha256; verify hash.
4. Do the work. Never modify stories/, manifest/, or any file outside results/ and jobs/.
5. Output must validate against job.output_schema. Never invent facts; list doubts in "uncertain".
6. Write results/<id>.json (+ artifacts to HF blobs/sha256/..., batched commit).
7. git mv jobs/claimed/<id>.json jobs/done/<id>.json; commit "result <id>"; push.
8. On failure: move to jobs/failed/ with an "error" field. Never retry a paid call automatically.
9. Never print or commit tokens.
