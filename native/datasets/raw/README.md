# Raw dataset intake

Place candidate source records in this directory only after checking the source's collection terms. Use JSONL: one object per line with:

- `text`
- `source_id`
- `license`
- `rights_confirmed`
- optional `source_url` and `attribution`

During intake, set `rights_confirmed` to `false` until a human reviewer has verified that the specific source permits model training. Records with unverified rights are deliberately rejected by the preparation pipeline.

Never add passwords, API keys, private conversations, confidential material, or personal contact details. Keep this directory private and untracked when it contains source text that is not approved for public redistribution.
