# Email Automation

The email service uses property search, market statistics
and recommendation results to prepare client emails.

## Supported emails

- Property summaries with available comparable sales
- Alerts for matching properties in saved searches
- Weekly market reports
- Property recommendation digests

## Modules

- email_templates.py: email content and recipient validation
- email_queue.py: draft storage and approval workflow
- email_triggers.py: property alerts and weekly report triggers
- email_service.py: integration with existing agents
- email_transport.py: restricted local SMTP delivery
- email_scheduler.py: session-based scheduled draft generation

## Approval workflow

Every draft starts with pending_approval status.
A draft can be approved or rejected after review.
Unapproved and rejected drafts cannot proceed to delivery.
Approved drafts can be previewed. Local SMTP test delivery is optional and disabled by default.

## Testing

All four email types were tested using synthetic data
and actual MLS results through the isolated Docker sandbox.

Tests also covered duplicate alerts, weekly report
deduplication, input validation, approval enforcement
and response formatting.

## Current limitations

Saved searches, draft storage and report tracking are
maintained in memory for the local demonstration.

Saved-search checks and weekly reports can be triggered
manually or by the five-minute scheduler while the bridge
is running. Subscriptions do not persist across restarts.

Database-backed weekly report generation and duplicate
prevention have been verified using a manual scheduler tick.
Automatic timing with actual MLS data remains unverified.

Independent search sessions, photo attachments,
authenticated reviewers and authorized email delivery
remain pending.

SMTP transmission to a temporary localhost receiver has been verified using synthetic emails. External delivery is not enabled.

## Live WhatsApp verification

On December 3, 2026, a database-backed weekly market report
was generated and previewed through WhatsApp. Delivery
without approval was correctly blocked. No email was sent.

Automatic scheduler execution was observed during the live
session. City validation was strengthened and tested after
a malformed subscription was identified.
