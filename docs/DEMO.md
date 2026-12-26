# Demo checklist

Use two PDFs the app was not tuned on, one with a revenue and expenses table. Tick only what you see work.

- [ ] Backend `/health` shows the expected Gemini and semantic state
- [ ] Upload both PDFs one at a time; both become ready and survive a page refresh
- [ ] Uploading one again reports a duplicate
- [ ] Open a PDF and move between pages
- [ ] Ask a factual question; the answer is correct and cites the right page
- [ ] Click the citation; the page opens with the correct highlight
- [ ] Ask which month has the largest revenue-expense gap; check by hand
- [ ] Ask for the smallest gap; it must not return the largest
- [ ] Ask something absent from the documents; the app abstains
- [ ] Ask with only one document selected; no evidence from the other appears
- [ ] Remove the Gemini key in a copy of the project; factual questions abstain
- [ ] In AI Research, select both PDFs, ask a shared question and open a cited page
- [ ] Analytics shows the queries you just ran
- [ ] Delete a test upload
- [ ] Check the layout at a narrow window width
