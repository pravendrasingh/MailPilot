"""Mock Gmail mailbox used when GMAIL_MOCK=true.

Seeds a realistic set of conversations, including the 15-email delayed
project-delivery thread from the product brief.
"""
from datetime import datetime, timedelta, timezone

MOCK_USER_EMAIL = "alex.morgan@acme.io"
MOCK_USER_NAME = "Alex Morgan"

TODAY = datetime(2026, 12, 12, 9, 30, tzinfo=timezone.utc)


def _dt(days_ago: int, hour: int = 10, minute: int = 0) -> datetime:
    return (TODAY - timedelta(days=days_ago)).replace(hour=hour, minute=minute, second=0, microsecond=0)


def _thread(tid: str, subject: str, labels: list[str], messages: list[dict]) -> dict:
    return {
        "gmail_thread_id": tid,
        "subject": subject,
        "labels": labels,
        "messages": messages,
    }


def mock_threads() -> list[dict]:
    """Return mock threads. Each message: from_name, from_email, to_emails, subject, body, sent_at, is_from_me."""
    me = f"{MOCK_USER_NAME} <{MOCK_USER_EMAIL}>"
    priya = "Priya Shah <priya.shah@northwind.co>"
    jordan = "Jordan Lee <jordan.lee@acme.io>"
    sam = "Sam Patel <sam.patel@acme.io>"
    dana = "Dana Kim <dana.kim@acme.io>"
    newsletter = "Dev Weekly <news@devweekly.io>"

    project_atlas = _thread(
        "mock-atlas-delay",
        "Project Atlas - API Integration & Delivery Timeline",
        ["IMPORTANT", "CLIENT"],
        [
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Hi Alex,\n\nThanks for the kickoff last week. Before we lock the go-live date, "
                    "could you share the current status of the API integration? Our marketing launch "
                    "is fixed for December 22 and we need the order-sync API feeding our storefront "
                    "at least 48 hours before then.\n\nPlease confirm the integration status and the "
                    "delivery timeline by end of day tomorrow.\n\nRegards,\nPriya Shah\nDirector of Operations, Northwind Co."
                ),
                "sent_at": _dt(11, 9, 15), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "priya.shah@northwind.co",
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Hi Priya,\n\nThanks for the note. I've asked Jordan to pull the latest integration "
                    "test results this morning and I will get back to you with a confirmed status and "
                    "timeline before EOD tomorrow.\n\nBest,\nAlex"
                ),
                "sent_at": _dt(11, 11, 40), "is_from_me": True,
            },
            {
                "from_name": "Jordan Lee", "from_email": "jordan.lee@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Alex - quick update before you reply to Priya:\n\n1. Order-sync endpoint: passing 12/15 contract tests. "
                    "The remaining 3 failures are around partial-capture refunds.\n"
                    "2. Webhook delivery: 97.2% success over the last 72h; the failures are retries on our side, fixable "
                    "with the queue backoff change (I can ship that Thursday).\n"
                    "3. Blocker: the Northwind sandbox cert rotation broke our staging environment on Monday. "
                    "I need the new cert details from their infra team before I can re-run the full regression suite.\n\n"
                    "If we get the cert by Friday, I can have regression green by Sunday night. "
                    "That would still put us ~36h short of your 48h buffer before Dec 22.\n\nJordan"
                ),
                "sent_at": _dt(11, 14, 5), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "jordan.lee@acme.io",
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Thanks Jordan. Two asks:\n\n1. Can you estimate what 're-running the full regression suite' takes "
                    "once we have the cert? I need a number for Priya.\n"
                    "2. Let's talk about whether the partial-capture refunds are launch-critical or can go in a "
                    "post-launch patch.\n\nI'll loop Sam in on the cert request."
                ),
                "sent_at": _dt(11, 15, 22), "is_from_me": True,
            },
            {
                "from_name": "Jordan Lee", "from_email": "jordan.lee@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "1. Full regression is ~5h of automation plus my review, so call it one business day.\n"
                    "2. Partial-capture refunds: technically separable, but the storefront will show "
                    "'payment failed' on edge cases. My recommendation is patch post-launch only if Priya "
                    "agrees the exposure is acceptable - it's their UX call.\n\nJordan"
                ),
                "sent_at": _dt(11, 16, 1), "is_from_me": False,
            },
            {
                "from_name": "Sam Patel", "from_email": "sam.patel@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "I've reached out to Priya's infra lead (Ravi) about the sandbox cert. He's on PTO until "
                    "Wednesday and his backup, Elena, said she'd send the cert details by Wednesday 3pm. "
                    "So realistically we re-run regression Thursday, results Friday.\n\nThat confirms we are "
                    "going to miss the Dec 22 buffer. We need a revised timeline for the client.\n\nSam"
                ),
                "sent_at": _dt(9, 10, 30), "is_from_me": False,
            },
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Hi Alex,\n\nJust following up - I haven't heard back since Tuesday and our launch team "
                    "stands up in 72 hours. Please confirm:\n\n1. Current integration status\n2. Revised delivery date\n3. Whether Dec 22 is at risk\n\n"
                    "If we need to move the marketing launch we have to decide by Friday.\n\nRegards,\nPriya"
                ),
                "sent_at": _dt(7, 9, 0), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "priya.shah@northwind.co",
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Hi Priya,\n\nApologies for the delay on my side - our staging environment was down over the "
                    "weekend due to a certificate rotation on your sandbox, and we were waiting on the new cert "
                    "details to re-run our test suite.\n\nI will get you a firm revised timeline by Thursday. To be "
                    "transparent: Dec 22 is at risk, and I'd rather flag that now than later. Let's also set up a "
                    "short call this week to walk through the plan.\n\nBest,\nAlex"
                ),
                "sent_at": _dt(7, 13, 20), "is_from_me": True,
            },
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Alex, thanks for the transparency. Given the risk, please share a revised delivery timeline "
                    "that we can plan the launch around, and confirm the API integration status in the same note. "
                    "I've cc'd my VP so we're aligned on one side.\n\nPlease "
                    "also propose two time slots for the call.\n\nRegards,\nPriya"
                ),
                "sent_at": _dt(6, 8, 45), "is_from_me": False,
            },
            {
                "from_name": "Jordan Lee", "from_email": "jordan.lee@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Cert arrived from Elena at 11:40 last night. I've re-pointed staging and started the regression "
                    "run overnight.\n\nInterim results: 14/15 contract tests passing (partial-capture refund still "
                    "failing, as expected). Webhook queue backoff fix is merged to staging; will deploy to prod "
                    "alongside the final release.\n\nIf nothing else surfaces in the full run, I can certify "
                    "production readiness on Friday afternoon. That gives us a realistic go-live of Saturday "
                    "Dec 19, which keeps 24h of buffer before the Dec 22 launch.\n\nJordan"
                ),
                "sent_at": _dt(5, 9, 50), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "jordan.lee@acme.io",
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "That's a workable date. Can you put together a one-page release plan (go-live Dec 19, "
                    "rollback criteria, on-call coverage for the launch window) by Thursday EOD? I'll send Priya "
                    "the revised timeline today so we're not silent again."
                ),
                "sent_at": _dt(5, 10, 12), "is_from_me": True,
            },
            {
                "from_name": "Jordan Lee", "from_email": "jordan.lee@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Release plan will be in your inbox by 4pm Thursday. One caveat: if the partial-capture "
                    "fix isn't merged by Thursday noon, I'd like that to be an explicit go/no-go item on the "
                    "call so Priya's team makes an informed decision.\n\nJordan"
                ),
                "sent_at": _dt(5, 10, 47), "is_from_me": False,
            },
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Alex,\n\nOur marketing team has confirmed the Dec 22 launch date is immovable - the paid "
                    "media commitments are already in place. So if the revised timeline lands on Dec 19, we "
                    "accept a 24-hour buffer, but we will need:\n\n1. A written revised delivery timeline with milestones.\n"
                    "2. Confirmation of the current API integration status.\n"
                    "3. A decision on the partial-capture refund gap: fix before launch or accepted risk with a patch date.\n"
                    "4. Two time slots for the call with my VP.\n\nPlease get us this by Friday 12pm so we can hold the launch. "
                    "Appreciate your help getting us back on track.\n\nRegards,\nPriya Shah"
                ),
                "sent_at": _dt(2, 15, 30), "is_from_me": False,
            },
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Alex - gentle nudge that our Friday 12pm deadline is tomorrow. We're finalizing the launch "
                    "decision on Monday morning and need your revised timeline to be part of that decision. "
                    "Can you confirm you're on track to send it by EOD today?\n\nRegards,\nPriya"
                ),
                "sent_at": _dt(1, 17, 5), "is_from_me": False,
            },
            {
                "from_name": "Priya Shah", "from_email": "priya.shah@northwind.co",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Project Atlas - API Integration & Delivery Timeline",
                "body": (
                    "Hi Alex,\n\nWe have not received the revised delivery timeline and our Monday launch "
                    "decision meeting is 24 hours away. I need, by 10am tomorrow at the latest:\n\n1. Revised delivery timeline with milestones\n"
                    "2. Current API integration status confirmation\n"
                    "3. Your position on the partial-capture refund gap (fix-before-launch vs accepted risk + patch date)\n"
                    "4. Two time slots for a call this week\n\nIf we don't have this we will be forced to consider "
                    "mitigation options that we would all prefer to avoid. Please treat this as urgent.\n\nRegards,\nPriya Shah"
                ),
                "sent_at": _dt(0, 8, 55), "is_from_me": False,
            },
        ],
    )

    invoice_approval = _thread(
        "mock-invoice",
        "Q4 infrastructure invoice needs approval",
        ["IMPORTANT"],
        [
            {
                "from_name": "Dana Kim", "from_email": "dana.kim@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Q4 infrastructure invoice needs approval",
                "body": (
                    "Hi Alex,\n\nThe Q4 cloud infrastructure invoice ($48,210) needs your approval before "
                    "Friday 5pm or it slips to the Q1 cycle and we lose the early-pay discount. I've attached "
                    "the cost breakdown by service.\n\nAlso flagging: the usage increase is mostly from the "
                    "Northwind staging environment running 24/7 - worth reviewing after their launch lands.\n\nDana"
                ),
                "sent_at": _dt(3, 11, 10), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "dana.kim@acme.io",
                "subject": "Re: Q4 infrastructure invoice needs approval",
                "body": (
                    "Hi Dana - reviewing today. I'll approve in the system by Thursday so there's margin "
                    "before Friday.\n\nOn the staging cost: let's kill the Northwind 24/7 environment "
                    "right after their Dec 22 launch. Can you set up a reminder?"
                ),
                "sent_at": _dt(3, 14, 2), "is_from_me": True,
            },
            {
                "from_name": "Dana Kim", "from_email": "dana.kim@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Re: Q4 infrastructure invoice needs approval",
                "body": (
                    "Reminder set for Dec 23. One thing I need from you before I close the month: "
                    "the approval must come from you directly (delegate approvals aren't valid for "
                    "invoices over $40k). Please action it by Thursday so I can submit before the "
                    "Friday cutoff.\n\nDana"
                ),
                "sent_at": _dt(0, 9, 12), "is_from_me": False,
            },
        ],
    )

    incident = _thread(
        "mock-incident",
        "[Incident] API gateway 502 errors - RESOLVED",
        ["INTERNAL"],
        [
            {
                "from_name": "Sam Patel", "from_email": "sam.patel@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "[Incident] API gateway 502 errors",
                "body": (
                    "We're seeing elevated 502s on the public API gateway (12% of requests, started 04:12 UTC). "
                    "Likely cause: LB node failure after last night's patch. Investigating. Will update in 30 min."
                ),
                "sent_at": _dt(4, 4, 20), "is_from_me": False,
            },
            {
                "from_name": "Sam Patel", "from_email": "sam.patel@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "[Incident] API gateway 502 errors - mitigated",
                "body": (
                    "Mitigated: we re-weighted traffic away from the failed LB node at 04:41 UTC. Error rate "
                    "back to baseline (<0.1%). Root cause: a bad kernel parameter in last night's patch. "
                    "I'll roll the node back tonight and file a post-mortem."
                ),
                "sent_at": _dt(4, 5, 10), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "sam.patel@acme.io",
                "subject": "Re: [Incident] API gateway 502 errors - RESOLVED",
                "body": (
                    "Good quick response. Two asks: (1) post-mortem by Friday, (2) add a canary check for LB "
                    "kernel params to the deploy pipeline so this class of issue gets caught. Marking resolved."
                ),
                "sent_at": _dt(4, 9, 45), "is_from_me": True,
            },
        ],
    )

    offsite = _thread(
        "mock-offsite",
        "Team offsite - January logistics",
        [],
        [
            {
                "from_name": "Jordan Lee", "from_email": "jordan.lee@acme.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Team offsite - January logistics",
                "body": (
                    "Planning for the January offsite (Jan 19-21, coastal hotel). We need a final headcount by "
                    "Dec 18 for the block. Current RSVPs: 22/26. Who's still unconfirmed? Also voting on "
                    "activity day: rafting vs. bike tour."
                ),
                "sent_at": _dt(8, 12, 0), "is_from_me": False,
            },
            {
                "from_name": MOCK_USER_NAME, "from_email": MOCK_USER_EMAIL,
                "to_emails": "jordan.lee@acme.io",
                "subject": "Re: Team offsite - January logistics",
                "body": (
                    "I'll chase the four unconfirmed folks this week and give you the final number by Dec 16. "
                    "Voting for bike tour - gentler on the knees after two years of standing in server rooms."
                ),
                "sent_at": _dt(8, 13, 30), "is_from_me": True,
            },
        ],
    )

    newsletter = _thread(
        "mock-newsletter",
        "Dev Weekly #214: Platform engineering trends",
        ["PROMOTIONS"],
        [
            {
                "from_name": "Dev Weekly", "from_email": "news@devweekly.io",
                "to_emails": MOCK_USER_EMAIL,
                "subject": "Dev Weekly #214: Platform engineering trends",
                "body": (
                    "In this issue: 1) Internal developer platforms in 2027, 2) A practical guide to golden "
                    "paths, 3) Case study: cutting deploy times 10x, 4) The rise of AI pair-programming policy. "
                    "Plus: 5 books our editors read this month."
                ),
                "sent_at": _dt(1, 7, 0), "is_from_me": False,
            },
        ],
    )

    return [project_atlas, invoice_approval, incident, offsite, newsletter]
