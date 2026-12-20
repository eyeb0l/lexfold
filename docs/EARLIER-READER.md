# Reading the earlier decision

Agree the question IDs and record the assignment before starting. The questions arose from later cases. Their wording can suggest an answer. Record anything you already know or encounter about a later view, including a search preview. Do not consult later judgments or other readers’ answers to fill a gap.

Read the assigned entries in **questions.md**. The separate **sources.md** offers routes to the earlier decisions. Its coverage is uneven. Use it to reduce incidental exposure when looking for the text. Check identity, date, court and stage of proceedings for yourself. If the premise is wrong, explain why.

## Make your own record

Copy **blank.json** to a private location outside the project. Keep every row and its ID in order. Leave unassigned entries untouched. Fill the assigned entries with short text in your own words. Leave unknown details as JSON null. Do not include personal contact information, credentials, private links or copies of judgments.

Choose one finding for the **exact point**.

* **applied** means the court used its answer to dispose of a live issue. A second sufficient ground can qualify. Identify the issue it disposed of.
* **aside** covers an observation the court did not use to dispose of a live issue, including a hypothetical or a point expressly left open.
* **unclear** means you have read the reasons but cannot establish the role of the proposition. Explain the difficulty.
* **unseen** means you could not verify the earlier reasons. A headnote, a quotation elsewhere or a report of an order alone is insufficient.

For each assigned entry give the best identification in **authority** including case, citation and court, and the decision **date** in YYYY-MM-DD if verified. Record the **finding** and explain it in **reason**. Include a bibliographical **lead** if useful.

For a decision you read, give a **source** you consulted (public address or full library reference), **judge** or judges, and **pin** to pages or paragraphs. Distinguish submission from finding and majority from separate opinions. Set out the **answer** on this point, the **order**, and the strongest **challenge** to your account. Explain an unknown order or an unresolved answer explicitly. If unseen, leave all six fields null and give the search limitation in **reason**.

For **exposure** use **none known**, **prior**, **during**, **both** or **unsure**. Unless none is known, give a short **exposure_detail** describing what you encountered and when. This field includes accidental exposure as well as prior knowledge.

## Preserve the return

The optional local checker needs Python 3.11 or later. Run it in the extracted folder with the assigned IDs. This example checks two questions. Omit the IDs for all 47.

```sh
python3 -BS check.py /private/directory/reading.json ash-2 oak-3
```

Keep the unmodified pack, assignment, original return and printed receipt together. A change to the file, even to its spacing, gives a different receipt. The check records consistency. It cannot authenticate the reader, verify the text consulted or establish the right answer. Preserve any correction as a new record.
