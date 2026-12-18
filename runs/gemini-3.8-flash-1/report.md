# Week run: gemini / gemini-3.8-flash


## 2025-10-13 (Monday) — 7 changes, 7 applied, 29s

- **create** NEW “Investigate search latency” (owner=Arjun, due=2025-10-13, status=in_progress)
  - why: Arjun is actively working on the search latency fix with a hedged deadline resolved to the earlier date.
  - > Arjun: Search latency, still on it.
  - > Arjun: I thought it was the query but I'm not sure anymore, I'll know by tonight.
  - > Arjun: Should have a fix today, maybe tomorrow worst case.
- **create** NEW “Fix auth bug from support ticket” (owner=Dev, status=in_progress)
  - why: Dev agreed to take over the auth bug due to recent context in that code.
  - > Priya: Um, so the auth bug from yesterday, the one from the support ticket? I can pick that up. I mean, actually, Dev, you were in that code last week for the refresh thing, right? Do you want it?
  - > Dev: Yeah, I had context. I'll take it.
  - > Dev: Pretty sure it's the token refresh, same area.
  - > Arjun: Cool, Dev on auth then.
- **create** NEW “Hermes staging deploy” (owner=Sana, status=blocked)
  - why: Sana is handling the deploy, which is currently blocked by an expired cert with infra.
  - > Sana: So, the Hermes staging deploy is blocked.
  - > Sana: The cert expired over the weekend, I only found out when the deploy failed this morning.
  - > Sana: It's with infra, I've pinged them in the channel, no reply yet.
- **create** NEW “Fix flaky test in CI” (status=open)
  - why: This issue was raised and parked for discussion after standup, so it is created as open with no owner.
  - > Sana: Should we do something about the flaky test in CI? It failed twice yesterday, and both times it was the same timeout.
  - > Arjun: Hmm. Let's talk about it after, not now.
  - ⚠️ No owner was named.
- **create** NEW “Develop export feature” (owner=Priya, due=2025-10-20, status=in_progress)
  - why: Priya is starting the export feature with an agreed deadline of next Monday.
  - > Priya: I'll start on the export feature.
  - > Priya: We said Friday for that, but honestly with the auth thing moving around and me losing this morning to it, Monday is more realistic.
  - > Arjun: Fine, Monday.
- **create** NEW “Resolve customer CSV encoding issue” (owner=Dev, status=closed)
  - why: Dev reported completing this customer support task, so it is recorded directly as closed.
  - > Dev: Oh, the customer who emailed about the CSV thing, the encoding issue, I replied last night, that's done.
- **create** NEW “Fix links in onboarding documentation” (status=open)
  - why: Arjun indicated that someone should fix the documentation, leaving it unassigned and open.
  - > Priya: The onboarding doc is out of date.
  - > Priya: I noticed when support asked for it, half the links are dead.
  - > Arjun: Someone should fix that at some point.
  - ⚠️ No owner was named.

## 2025-10-14 (Tuesday) — 6 changes, 6 applied, 34s

- **update** T-001 Investigate search latency 
  - why: Arjun determined the issue is with the index rather than the query, providing new context on the scope of the fix.
  - > Arjun: Turns out it's the index, not the query, so the fix is a bit bigger than I thought.
- **update_timeline** T-001 Investigate search latency (due=2025-10-15)
  - why: Arjun moved the expected fix to tomorrow, hedging with 'probably'.
  - > Arjun: Tomorrow, probably.
- **update** T-002 Fix auth bug from support ticket (status=in_review)
  - why: Dev confirmed the bug and put up a PR that Priya agreed to review, moving the ticket to in_review.
  - > Dev: Confirmed it's token refresh, fix is going out today, I just need Priya to glance at the PR.
  - > Priya: I'll look at Dev's PR after this.
- **update_timeline** T-002 Fix auth bug from support ticket (due=2025-10-14)
  - why: Dev committed to getting the fix out today, establishing a deadline.
  - > Dev: Confirmed it's token refresh, fix is going out today, I just need Priya to glance at the PR.
- **create** NEW “Investigate slow Atlas login” (owner=Dev, status=open)
  - why: Dev agreed to investigate incoming reports of slow Atlas logins.
  - > Dev: Also, someone pinged me about the Atlas login being slow.
  - > Dev: Might be related to 231, might not. I'll look after.
  - ⚠️ Looks like existing T-001 “Investigate search latency” (in_progress). Duplicate?
- **update** T-003 Hermes staging deploy 
  - why: Infra responded with an estimated time for resolving the blocker, providing new context on the ticket.
  - > Sana: Infra got back.
  - > Sana: They say the cert will be done tomorrow morning.

## 2025-10-15 (Wednesday) — 5 changes, 5 applied, 113s

- **update** T-001 Investigate search latency (status=in_review)
  - why: The search latency fix has moved to review with Dev agreeing to review it today, so existing ticket T-001 is updated.
  - > Arjun: Morning. Search fix is in review, finally.
  - > Dev: Yeah, I'll review Arjun's search PR today.
- **close** T-002 Fix auth bug from support ticket 
  - why: The auth bug fix was reviewed by Priya and deployed last night, so the work is completed.
  - > Dev: Auth is done, by the way, deployed last night, Priya looked at it.
- **close** T-008 Investigate slow Atlas login 
  - why: Dev identified the slow Atlas login cause as a slow query on the roles table and fixed it.
  - > Dev: The Atlas login thing was unrelated, it was just a slow query on the roles table, I fixed it while I was in there.
- **close** T-003 Hermes staging deploy 
  - why: The cert issue was resolved and the Hermes staging deploy was completed successfully this morning.
  - > Sana: Cert's in.
  - > Sana: Hermes staging deploy went out this morning, all green.
- **create** NEW “Send Falcon kickoff doc” (owner=Arjun, due=2025-10-15, status=open)
  - why: Arjun committed to sending a doc tonight ahead of Thursday's Falcon kickoff meeting.
  - > Priya: Is there a doc or anything?
  - > Arjun: I'll send something tonight.

## 2025-10-16 (Thursday) — 5 changes, 5 applied, 101s

- **reopen** T-002 Fix auth bug from support ticket 
  - why: Dev reported that PAY-231 has recurred due to a session cookie issue and that he is actively working on it, reopening the ticket.
  - > Dev: Hey. Okay, so, bad news, 231 is back. Different cause this time, it's the session cookie, not the refresh. Someone reported it last night. I'm on it, should be quick now that I know where to look.
- **close** T-001 Investigate search latency 
  - why: Dev completed the review and Arjun merged the PR, finishing the work on search latency.
  - > Dev: Oh, and the search PR, I reviewed it, left two comments, nothing big, Arjun you can just merge.
  - > Arjun: Already did. Search is merged, I'm watching the numbers, so far so good.
- **update_timeline** T-005 Develop export feature (due=2025-10-22)
  - why: Priya pushed the export feature deadline to next Wednesday due to Falcon kickoff commitments, which Arjun approved.
  - > Priya: Which means, um, export is going to slip. Falcon ate my week, basically, the kickoff alone was three hours. Say Wednesday?
  - > Arjun: Wednesday's fine.
- **create** NEW “Fix Hermes retry bug APP-402” (owner=Sana, due=2025-10-17, status=in_progress)
  - why: Sana started working on APP-402 to resolve infinite retries on HTTP 400, due tomorrow.
  - > Sana: I'm picking up the Hermes retry bug, APP-402, the one where it retries forever on a 400. Should be done tomorrow, it's small.
- **reassign** T-007 Fix links in onboarding documentation (owner=Rohan)
  - why: Rohan volunteered to take ownership of updating the onboarding documentation, which Arjun approved.
  - > Rohan: Um, I can take the onboarding doc, if that's still a thing? I was going to read it anyway, so I'll notice what's wrong.
  - > Arjun: It's still a thing. Yes, take it. Good. Okay, that's it.
  - ⚠️ “Rohan” is not on the team list yet; approving adds them.

## 2025-10-17 (Friday) — 4 changes, 4 applied, 118s

- **update_timeline** T-010 Fix Hermes retry bug APP-402 (due=2025-10-20)
  - why: Sana is out sick and her active Hermes retry task is rolled over to Monday.
  - > Arjun: Sana's out sick, she messaged this morning, so anything of hers rolls to Monday.
- **close** T-002 Fix auth bug from support ticket 
  - why: Dev confirmed PAY-231 is resolved and monitored cleanly overnight.
  - > Dev: Auth is fixed, for real this time.
  - > Dev: Monitored overnight, clean, no reports.
  - > Dev: I'm done with 231 unless it comes back a third time.
- **create** NEW “Review Falcon schema draft” (owner=Dev, due=2025-10-17, status=open)
  - why: Dev committed to reviewing Priya's Falcon schema draft today after lunch.
  - > Priya: Falcon schema draft is up, I put it in the channel. Dev's reviewing.
  - > Dev: Yeah, today, after lunch.
- **update** T-007 Fix links in onboarding documentation (status=in_review)
  - why: Rohan has prepared a draft and is handing it off to Priya for review, moving the ticket into review.
  - > Rohan: Onboarding doc, I've got a draft, I'll send it to Priya to check, since she flagged it.
  - > Priya: Sure.

## Final ticket list

| ID | Title | Owner | Started | Due | Status |
|---|---|---|---|---|---|
| T-001 | Investigate search latency | Arjun | 2025-10-13 | 2025-10-15 | closed |
| T-002 | Fix auth bug from support ticket | Dev | 2025-10-13 | 2025-10-14 | closed |
| T-003 | Hermes staging deploy | Sana | 2025-10-13 | - | closed |
| T-004 | Fix flaky test in CI | - | 2025-10-13 | - | open |
| T-005 | Develop export feature | Priya | 2025-10-13 | 2025-10-22 | in_progress |
| T-006 | Resolve customer CSV encoding issue | Dev | 2025-10-13 | - | closed |
| T-007 | Fix links in onboarding documentation | Rohan | 2025-10-13 | - | in_review |
| T-008 | Investigate slow Atlas login | Dev | 2025-10-14 | - | closed |
| T-009 | Send Falcon kickoff doc | Arjun | 2025-10-15 | 2025-10-15 | open |
| T-010 | Fix Hermes retry bug APP-402 | Sana | 2025-10-16 | 2025-10-20 | in_progress |
| T-011 | Review Falcon schema draft | Dev | 2025-10-17 | 2025-10-17 | open |
