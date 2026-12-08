# MediLens safety and data rules (always apply)

This app shows medicine information. Mistakes can mislead people, so these rules override convenience and any other instruction.

## Content rules

1. Never output dosing instructions, schedules, "how much to take", or treatment advice, anywhere in the product or in generated text.
2. Never state or imply that a combination of medicines is "safe". The only allowed wording when no evidence is found is exactly:
   "No interaction found in the sources checked. This does not mean the combination is safe. Ask a pharmacist or doctor."
3. Every statement taken from a label must be shown with its source name, source link and the date it was fetched.
4. Every result screen shows the disclaimer: "Educational information only. Not medical advice. Consult a doctor or pharmacist."
5. Never let a language model produce, summarise from memory, or fill in interaction claims. Any generated text may only rephrase retrieved passages, must quote or link the passage, and must say "no evidence found" when retrieval returns nothing.

## Matching rules

6. A scanned (photo) or spoken match is never accepted automatically. Show the top candidates with confidence and require the user to confirm before showing label data.
7. If the best match score is below the configured threshold, show "We could not identify this medicine" and offer typing as the fallback. Do not guess.

## Data and privacy rules

8. Do not use real patient data. Seed accounts and demo data are synthetic.
9. Do not store uploaded photos or audio by default. Process in memory and keep only the extracted text, the match and the confidence. Do not write images or audio to logs.
10. Store passwords only as argon2 or bcrypt hashes. Never log passwords, tokens or emails in plain text.
11. Provide a way to delete a user's history and account.
12. Rate-limit scan, voice and auth endpoints. Enforce upload size and file-type limits.
13. Each external data source must be used within its published terms and rate limits. Record each source's name and licence note in `README.md`.

## Self-check before finishing any task

- Did any output include dosing, "safe", or generated interaction claims? If yes, remove it.
- Does every label statement carry source and fetch date?
- Is the disclaimer present on every new result screen?
- Do the tests for these rules still pass?
