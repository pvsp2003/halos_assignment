# Week run: gemini / gemini-3.8-flash


## 2025-10-13 (Monday) — 7 changes, 7 applied, 95s

- **create** NEW “Search latency investigation” (owners=Arjun, due=2025-10-13, status=in_progress)
  - why: Arjun is actively working on search latency; the hedged deadline of today or tomorrow resolves to the earlier date of today.
  - > Arjun: Search latency, still on it.
  - > Arjun: I thought it was the query but I'm not sure anymore, I'll know by tonight.
  - > Arjun: Should have a fix today, maybe tomorrow worst case.
- **create** NEW “Fix auth bug from support ticket” (owners=Dev, status=in_progress)
  - why: Dev took ownership of the auth bug because he had recent context with token refresh code.
  - > Priya: Um, so the auth bug from yesterday, the one from the support ticket?
  - > Dev: Yeah, I had context. I'll take it.
  - > Dev: Pretty sure it's the token refresh, same area.
  - > Arjun: Cool, Dev on auth then.
- **create** NEW “Hermes staging deploy cert issue” (owners=Sana, status=blocked)
  - why: Sana owns following up on the blocked Hermes staging deploy while waiting on infra.
  - > Sana: So, the Hermes staging deploy is blocked.
  - > Sana: The cert expired over the weekend, I only found out when the deploy failed this morning.
  - > Sana: It's with infra, I've pinged them in the channel, no reply yet.
  - > Arjun: Right, that's not ours then. Just keep on them.
- **create** NEW “Investigate flaky CI test timeout” (status=open)
  - why: Sana raised the flaky test issue, but Arjun parked discussion for after standup, leaving it open without an owner.
  - > Sana: Should we do something about the flaky test in CI?
  - > Sana: It failed twice yesterday, and both times it was the same timeout.
  - > Arjun: Hmm. Let's talk about it after, not now.
  - ⚠️ No owner was named.
- **create** NEW “Export feature” (owners=Priya, due=2025-10-20, status=in_progress)
  - why: Priya started the export feature with an agreed deadline of the following Monday.
  - > Priya: I'll start on the export feature.
  - > Priya: We said Friday for that, but honestly with the auth thing moving around and me losing this morning to it, Monday is more realistic.
  - > Arjun: Fine, Monday.
- **create** NEW “Customer CSV encoding issue” (owners=Dev, status=closed)
  - why: Dev reported having already handled and closed out the customer inquiry about the CSV encoding issue.
  - > Dev: Oh, the customer who emailed about the CSV thing, the encoding issue, I replied last night, that's done.
- **create** NEW “Update onboarding documentation links” (status=open)
  - why: Priya noted the onboarding doc has dead links, and Arjun agreed it should be fixed but assigned no specific owner.
  - > Priya: The onboarding doc is out of date.
  - > Priya: I noticed when support asked for it, half the links are dead.
  - > Arjun: Noted. Someone should fix that at some point.
  - ⚠️ No owner was named.

## 2025-10-14 (Tuesday) — 7 changes, 7 applied, 402s

- **update_timeline** T-001 Search latency investigation (due=2025-10-15)
  - why: Arjun moved the deadline to tomorrow (2025-10-15), hedged with 'probably'.
  - > Arjun: Tomorrow, probably.
- **update** T-001 Search latency investigation 
  - why: Updated description with new findings that the index, not the query, is the root cause.
  - > Arjun: Turns out it's the index, not the query, so the fix is a bit bigger than I thought.
- **update** T-002 Fix auth bug from support ticket (status=in_review)
  - why: Status updated to in_review as Dev finished the fix and Priya agreed to review the PR; preferred updating existing ticket T-002 over creating a separate review task.
  - > Dev: PAY-231, the auth one.
  - > Dev: Confirmed it's token refresh, fix is going out today, I just need Priya to glance at the PR.
  - > Priya: I'll look at Dev's PR after this.
- **update_timeline** T-002 Fix auth bug from support ticket (due=2025-10-14)
  - why: Dev stated the fix is going out today, setting the deadline for today.
  - > Dev: Confirmed it's token refresh, fix is going out today, I just need Priya to glance at the PR.
- **create** NEW “Investigate slow Atlas login” (owners=Dev, status=in_progress)
  - why: Dev accepted investigation work on slow Atlas login reported to him.
  - > Dev: Also, someone pinged me about the Atlas login being slow. Might be related to 231, might not. I'll look after.
- **update** T-003 Hermes staging deploy cert issue 
  - why: Updated description with infra's response that the cert will be fixed tomorrow morning; ticket remains blocked.
  - > Sana: Infra got back. They say the cert will be done tomorrow morning.
- **update_timeline** T-003 Hermes staging deploy cert issue (due=2025-10-15)
  - why: Infra provided an expected resolution date of tomorrow morning for the certificate.
  - > Sana: Infra got back. They say the cert will be done tomorrow morning.

## 2025-10-15 (Wednesday) — 5 changes, 5 applied, 23s

- **update** T-001 Search latency investigation (status=in_review)
  - why: The search latency fix is ready and moved to review with Dev.
  - > Arjun: Search fix is in review, finally.
  - > Dev: Yeah, I'll review Arjun's search PR today.
- **close** T-002 Fix auth bug from support ticket 
  - why: The auth fix was reviewed and deployed last night, completing the task.
  - > Dev: Auth is done, by the way, deployed last night, Priya looked at it.
- **close** T-008 Investigate slow Atlas login 
  - why: Dev resolved the slow Atlas login issue by fixing the slow query on the roles table.
  - > Dev: The Atlas login thing was unrelated, it was just a slow query on the roles table, I fixed it while I was in there.
- **close** T-003 Hermes staging deploy cert issue 
  - why: The certificate arrived and the Hermes staging deploy completed successfully.
  - > Sana: Cert's in. Hermes staging deploy went out this morning, all green. All good.
- **create** NEW “Send Falcon kickoff doc” (owners=Arjun, due=2025-10-15, status=open)
  - why: Arjun committed to sending out documentation for the Falcon kickoff tonight.
  - > Priya: Is there a doc or anything?
  - > Arjun: I'll send something tonight.

## 2025-10-16 (Thursday) — 6 changes, 6 applied, 72s

- **close** T-001 Search latency investigation 
  - why: Dev reviewed the search PR and Arjun already merged it, closing out the search fix work.
  - > Dev: Oh, and the search PR, I reviewed it, left two comments, nothing big, Arjun you can just merge.
  - > Arjun: Already did.
  - > Arjun: Search is merged, I'm watching the numbers, so far so good.
- **reopen** T-002 Fix auth bug from support ticket 
  - why: PAY-231 recurred with a session cookie root cause, so Dev reopened the ticket to fix it.
  - > Dev: Okay, so, bad news, 231 is back.
  - > Dev: Different cause this time, it's the session cookie, not the refresh.
  - > Dev: Someone reported it last night.
  - > Dev: I'm on it, should be quick now that I know where to look.
- **create** NEW “Falcon payments DB migration” (owners=Priya, Dev, due=2025-10-31, status=in_progress)
  - why: Arjun assigned the two-week Falcon DB migration effort to Priya and Dev, resolving to the final working day of that two-week span.
  - > Arjun: For Rohan's benefit: Falcon is the payments DB migration, we're moving off the old schema.
  - > Arjun: Priya and Dev are on it for the next two weeks.
  - > Dev: Yeah.
  - > Priya: Yeah.
  - ⚠️ Date 2025-10-31 for “for the next two weeks” is the model's guess; please check.
- **update_timeline** T-005 Export feature (due=2025-10-22)
  - why: Priya pushed the export deadline to next Wednesday due to Falcon kickoff commitments, and Arjun approved.
  - > Priya: Which means, um, export is going to slip.
  - > Priya: Say Wednesday?
  - > Arjun: Wednesday's fine.
- **create** NEW “Fix Hermes retry bug on 400” (owners=Sana, due=2025-10-17, status=in_progress)
  - why: Sana picked up APP-402 and set a deadline for tomorrow.
  - > Sana: I'm picking up the Hermes retry bug, APP-402, the one where it retries forever on a 400.
  - > Sana: Should be done tomorrow, it's small.
- **reassign** T-007 Update onboarding documentation links (owners=Rohan)
  - why: Rohan volunteered to take over the previously unassigned onboarding documentation ticket.
  - > Rohan: Um, I can take the onboarding doc, if that's still a thing?
  - > Arjun: It's still a thing. Yes, take it.
  - ⚠️ “Rohan” is not on the team list yet; approving adds them.

## 2025-10-17 (Friday) — 5 changes, 5 applied, 42s

- **update_timeline** T-011 Fix Hermes retry bug on 400 (due=2025-10-20)
  - why: Sana is out sick and Arjun announced that all of her work rolls to Monday, updating T-011's deadline.
  - > Arjun: Sana's out sick, she messaged this morning, so anything of hers rolls to Monday.
- **close** T-002 Fix auth bug from support ticket 
  - why: Dev confirmed the auth bug fix is verified and monitored overnight without issues.
  - > Dev: Auth is fixed, for real this time.
  - > Dev: Monitored overnight, clean, no reports.
  - > Dev: I'm done with 231 unless it comes back a third time.
- **create** NEW “Retro on PAY-231 auth bug” (owners=Arjun, due=2025-10-24, status=open)
  - why: Arjun proposed a retro next week on the auth bug, and as the lead proposing future work, he owns the ticket.
  - > Arjun: Good. We should do a retro on that one next week, it bounced twice, I want to know why we missed the cookie thing the first time.
  - ⚠️ Date 2025-10-24 for “next week” is the model's guess; please check.
- **update** T-010 Falcon payments DB migration 
  - why: Priya shared the Falcon schema draft and Dev committed to reviewing it today, adding progress context to the existing ticket.
  - > Priya: Falcon schema draft is up, I put it in the channel. Dev's reviewing.
  - > Dev: Yeah, today, after lunch.
- **update** T-007 Update onboarding documentation links (status=in_review)
  - why: Rohan finished a draft of the onboarding doc updates and shared it with Priya for review, moving the ticket to in_review.
  - > Rohan: Onboarding doc, I've got a draft, I'll send it to Priya to check, since she flagged it.
  - > Priya: Sure.

## Final ticket list

| ID | Title | Owner | Started | Due | Status |
|---|---|---|---|---|---|
| T-001 | Search latency investigation | Arjun | 2025-10-13 | 2025-10-15 | closed |
| T-002 | Fix auth bug from support ticket | Dev | 2025-10-13 | - | closed |
| T-003 | Hermes staging deploy cert issue | Sana | 2025-10-13 | 2025-10-15 | closed |
| T-004 | Investigate flaky CI test timeout | - | 2025-10-13 | - | open |
| T-005 | Export feature | Priya | 2025-10-13 | 2025-10-22 | in_progress |
| T-006 | Customer CSV encoding issue | Dev | 2025-10-13 | - | closed |
| T-007 | Update onboarding documentation links | Rohan | 2025-10-13 | - | in_review |
| T-008 | Investigate slow Atlas login | Dev | 2025-10-14 | - | closed |
| T-009 | Send Falcon kickoff doc | Arjun | 2025-10-15 | 2025-10-15 | open |
| T-010 | Falcon payments DB migration | Priya, Dev | 2025-10-16 | 2025-10-31 | in_progress |
| T-011 | Fix Hermes retry bug on 400 | Sana | 2025-10-16 | 2025-10-20 | in_progress |
| T-012 | Retro on PAY-231 auth bug | Arjun | 2025-10-17 | 2025-10-24 | open |
