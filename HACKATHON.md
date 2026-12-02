# Before the first payment

**Opening question**

“Would you release a supplier’s first payment if one word in the bank letter differed from the company registration?”

Open the [public review desk](https://vendorproof-ai-frontend.vercel.app/demo). All exhibits are fictional. The public desk replays findings from the local extraction and verification pipeline. Visitors can browse recorded passages by topic and independently check the delivered PDF fingerprints in their browser.

| Time | Do this | What the judge can see |
| --- | --- | --- |
| 0:00–0:25 | Open **Original letter**. Invite a judge to pick a call. | The registration says **Works** and the account holder says **Trading**. Both excerpts open to page 1 of the actual PDFs. |
| 0:25–0:55 | Switch to **Scanned copy**. Ask whether the same words justify the same conclusion. Choose **Inspect the scan**. | The scan contains the same letter. OCR introduces another possible source of error, so the rule asks for inspection. |
| 0:55–1:15 | Select **Corrected letter → Names agree**. | The name check passes. The remaining supplier checks still belong to the reviewer. |
| 1:15–1:30 | Expand **How this finding was produced → Check PDF fingerprints**. | The browser computes SHA-256 over the two delivered files and compares them with the recorded run. This checks file identity. It cannot establish who issued a document. |

The **Incomplete letter** is a fourth case. Its account holder reads **TBC**. Choose **Request the missing name**, then open **Find source passages → Bank details** to inspect the exact page.

## Let a judge drive the supplier file

Open the [interactive walkthrough](https://vendorproof-ai-frontend.vercel.app/demo?step=dashboard).

1. On **Dashboard**, point out the single active fictional supplier. Its registration is already on file and the bank letter is missing.
2. In **Upload a PDF**, choose **Original letter → Use sample PDF**. To demonstrate local file selection, download a sample and drop it on the file picker. The browser checks its bytes against the published PDF fingerprint. Only the sample edition is remembered in the tab.
3. In **Inspect extraction**, expand **Inspect source · page 1** for the legal name and account holder. Open the explicit PDF download if the judge wants the exhibit. The values and excerpts came from the local extraction run.
4. In **Review findings**, point to **Works** versus **Trading**. Choose **Run live verification**, then **Download evidence note**. Repeat with **Corrected letter**. The same bank-holder check now matches. A scan and a letter with a missing name both need human follow-up.

Previous and next steps keep the sample. Refresh keeps the selected edition when tab storage is available. A fresh verification is required to download a live note after refresh. The public server receives a sample edition identifier. It does not receive the visitor’s chosen file. For the full private correction and reviewer history use the local rehearsal below.

## Run a live public check

Open the [public homepage](https://vendorproof-ai-frontend.vercel.app/), choose **Try sample dates → Check work dates**, then change the job end date. The API calculates the gap on each submission. On the review desk, choose a finding and select **Run live verification** to check both cited excerpts against a new server run on the fictional page transcripts.

## Show the real workflow on your laptop

Start the local API, frontend, PostgreSQL and OCR worker using the [local setup](README.md#run-locally). Sign in as the local demonstration administrator before you connect the projector. Keep credentials off the projected screen.

1. In **Suppliers**, open a fresh fictional supplier. Upload **registration.pdf** and **original.pdf** from the review packet, one at a time. The build generates them in `frontend/public/demo/packet/`.
2. Wait for **View extraction 1** on both documents. In **Configure requirements**, select **Require registration** and **Require bank**, then **Save policy version → Run verification**.
3. In **Findings**, expand **bank holder · conflict → Source evidence (2)**. Show the differing words and **Open cited span**. **Open exception** leads to the human review workflow.
4. To reproduce the scanned or corrected scenario as an independent case, use a fresh supplier with the registration and just that letter. Keeping all three letters active produces a different inventory.

## Rehearse without venue Wi-Fi

On the presentation laptop, build the frontend once while the existing project dependencies are available. From `frontend/`:

```sh
npm run build
npm run preview -- --host 127.0.0.1 --port 54173 --strictPort
```

Open `http://127.0.0.1:54173/demo`. This serves the production demo and every exhibit directly from the laptop. The separate private workspace runs at its usual local address. For the public replay, the local database and worker may be stopped.

## Questions judges tend to ask

**Where does AI enter the workflow?** Scanned pages go through Tesseract OCR. Extraction ties candidate fields to source spans. Versioned rules compare those fields. A reviewer handles the final decision.

**Can it prove fraud or approve payment?** It identifies a discrepancy and provides the two records to inspect. Establishing document authenticity or authorizing a payment requires further checks.

**What does the evaluation establish?** The versioned verification suite covers 41 synthetic cases. To inspect the denominators, abstentions and localization results, run the following commands from `backend/` with the project environment active, after the frontend build. The corpus does not estimate accuracy on customer documents.

```sh
python -m evaluation.verification_v1.measure
python -m evaluation.demo_packet
```

**Who would use it first?** A procurement or accounts-payable reviewer who needs to explain why a supplier file was returned. A useful first pilot would measure review time per packet, missed discrepancies and unnecessary escalations against a manual baseline. No customer impact measurement is available yet.

## Four-minute private rehearsal

Before the session, sign in to the local workspace, start its worker, and create a **fresh** supplier named Synthetic Vale. In the project's backend Python environment, generate the same fictional packet used by the end-to-end browser test. The destination must be new.

```sh
cd backend
.venv/bin/python -m evaluation.rehearsal /tmp/vale-rehearsal-1
```

| Clock | Operator action | Decision to explain |
|---|---|---|
| 0:00 | Upload registration, tax, original-bank and insurance, one at a time. For a short stage slot, do this during setup and show one upload during rehearsal. | A stored PDF has a separate processing attempt. The insurance sample includes a degraded second page. |
| 0:45 | Once extraction finishes, configure required insurance and agreement, check insurance expiry and enable legal suffix aliases. Save the policy and run verification. | A suffix variation, expired insurance, missing agreement and conflicting bank holder require different follow-ups. |
| 1:30 | Open the bank-holder conflict, open its two cited passages, and assign it to the reviewer. Prepare a clarification draft. | Show exactly which name differs. Save the draft, expand its latest revision and download the supplier correction request. Show the field and page hint. Sending it uses the buyer’s agreed secure channel. |
| 2:25 | On that exception select the original bank document, choose corrected-bank.pdf, confirm the replacement and upload. After processing, choose **Rerun and compare**. | The new document supports the name match. The original exception still needs a human decision. |
| 3:25 | As the assigned reviewer, enter a reason, confirm the evidence, record the resolution and reopen history. | The reviewer and decision are recorded. The missing agreement and insurance issue still need attention. |

For a second run, create a fresh supplier and reuse the five files. This preserves the first run's history. The public desk uses fixed exhibits. **Original letter → Flag a mismatch → Run live verification** compares the filed names; the hackathon frontend also offers **Download evidence note** after the server returns matching citations. Use **Corrected letter → Names agree** to show which value changed.

**Can it confirm an Indian bank account or GST registration?** The extractor recognizes GST registration headings, GSTIN and CIN labels. These checks compare supplied evidence. Official registration status and account ownership need an authorized independent source.

**Why use offline OCR?** The hardest measured failures involved orientation, labels and ambiguous readings. A bounded orientation retry and explicit field labels address those errors with reproducible citations. The challenge results and remaining misses are in [the evaluation](backend/evaluation/challenge_v2/final_review.json).
