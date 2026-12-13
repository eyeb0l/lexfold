# Does a check card prevent wrong payment instructions?

**Facilitator protocol · unadministered pilot · version 1**

A file shows £900 of income tax left after deductions. Is that enough to rule out payments on account? It matters which year the figure belongs to and how it got into the file.

This pilot tests the narrower proposal in the December review of **TX-01**. Give UK Self Assessment practitioners the same dated source sheet. Randomly give half of them an extra card that orders the checks. Does that group issue fewer wrong payment instructions, including when the evidence runs out? The secondary question is how long safe decisions take.

The material is ready for independent review. Nobody has taken the test. There are no responses, timings, estimates of savings or findings about HMRC's systems. All cases are fictional.

## Prepare one packet per reader

Use [the source sheet](sources.md) and either [Form A](form-a.md) or [Form B](form-b.md). Add [the check card](card.md) only in the card group. Print the form introduction separately or cover the cases. Cut the six numbered cases apart, keeping each prompt with its writing space. Stack them in the assigned order. Supply the same basic calculator and blank paper to everyone. Offer large print, accessible offline text in reading order and a keyboard or neutral scribe on the same terms. Check the format with the reader before starting.

Keep the [assessor guide](assessor.md) and [structured key](keys.json) away from readers. Use standalone copies without links to the rest of the study. Both groups use a prepared digest. The pilot cannot measure how well readers find the right edition unaided. The proposed regulations in TX-D1 have no legal role here.

## Before recruiting

- Ask a UK tax practitioner independent of the authors to solve both forms from the dated primary texts before seeing the key. Settle disagreements and check the accessible versions against the print copy. Freeze the packets, instructions, scoring rules and schedule before anyone takes part. If a defensible answer remains disputed, remove or rewrite that pair and review the new version.
- Seek adult volunteers who routinely calculate or check UK Self Assessment payments on account. Invite through more than one practice or professional group. Avoid supervisory pressure. Exclude anyone who has seen the cases, card or key. Ask eligible readers to work alone and defer discussion until recruitment closes. Do not pool trainees, officials or taxpayers into this sample.
- Agree oversight, privacy arrangements and any required approvals locally first. Tell volunteers the purpose, tasks, time limit, material retained, who can see it, disposal date and withdrawal procedure. Obtain explicit opt-in. Anyone can skip or stop without giving a reason. At debrief offer deletion before records are pooled and explain when withdrawal will cease to be possible.
- Use a random packet code and fictional facts only. Keep contact and consent arrangements separate. No names, client records, employer identifiers, audio, screen recording or online tracking. Restrict paper or offline records to the study team. Destroy individual material after checking, within 30 days, and release only aggregates that cannot identify a reader or practice.

## Allocate and counterbalance

Plan **24 places** to exercise each combination once. This is a practical rehearsal, with no statistical power claim. Randomly shuffle the six rows below. For each row prepare four opaque packets, one each for A alone, A with card, B alone and B with card. Shuffle within each block of four. Someone outside recruitment prepares the sequence. After consent, issue the next packet without choosing or swapping. A reader sees one form and one presentation only.

| Row | Case order for all four packets |
| --- | --- |
| 1 | 1 2 6 3 5 4 |
| 2 | 2 3 1 4 6 5 |
| 3 | 3 4 2 5 1 6 |
| 4 | 4 5 3 6 2 1 |
| 5 | 5 6 4 1 3 2 |
| 6 | 6 1 5 2 4 3 |

Across all six complete blocks, each case occupies every position once per form and presentation. Each possible ordered pair of different neighbours occurs once. This spreads immediate practice effects. It cannot remove learning across the six cases. Inspect first answers separately. Keep incomplete blocks visible and never reassign a packet to conceal a withdrawal.

## Run a session

Allow about **20 minutes** including consent and debrief. Familiarise the reader with the format using the form introduction only. Give no worked example. Read the following words in both groups.

> These are separate fictional files. Use only your packet and calculator. The law is fixed at 1 January 2025. Show what you would tell the person checking each file. Say when you have finished it or wish to pass. You cannot return to an earlier answer. You can stop at any time. We will discuss the exercise only after the session.

1. Start timing when the reference material and first case are revealed together. Count reading the card and sources. The references stay available. Give no hints, feedback or confirmation.
2. At each finish or pass, note cumulative seconds, take the answer and reveal the next case. Clear loose working between cases. Pause only for facilitator handling, requested breaks or access problems. Record interruptions separately. Never penalise time needed to set up access.
3. Stop at six responses or **15 minutes** of task time. Keep any partial answer and distinguish a pass, a timeout and a case never reached. Agree any necessary timing adjustment in advance. Keep that reader in the decision analysis and describe the different time allowance separately.
4. Offer withdrawal and debrief privately. Explain the boundaries of the exercise. Give no personal tax advice. Delay answer discussion until every session has closed. If readers share answers, record the breach, suspend affected packets and review before continuing.

Use the assessor guide for the recording sheet, blind marking, stopping rules and interpretation. In the project archive, run `python3 research/fieldwork/verify.py` from the repository root. It checks the two forms, key arithmetic, counterbalancing and selected source passages offline. It cannot validate the law or measure comprehension.
