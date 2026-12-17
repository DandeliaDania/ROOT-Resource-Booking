# Nong ROOT

Independent Odoo 19 add-on for the administrator Overview in room_booking.
No conversation model, booking writes, scheduled jobs or core patches.

## Integration

- Backend assets register one OWL main component. It watches ACTION_MANAGER:UI-UPDATED
  and displays only for room_booking.root_dashboard. The existing Overview is admin-only.
- The bottom-right launcher opens a compact chat. Expand and minimise retain the draft
  and up to 20 turns in memory. Escape minimises. Close clears the chat. Reload resets it.
  A pending availability question accepts a date or time in the next turn. Only the search
  fragment, minimum capacity, day, times and language are carried in memory. These are
  untrusted inputs validated on every request. No user, company or permissions travel in
  the clarification. A different question or closing the panel clears it.
- POST /root_ai_assistant/ask uses authenticated Odoo JSON-RPC. The server verifies
  administrator membership and the selected company, then uses the caller's ORM context.
- services/conversation.py detects Thai and English, handles social messages and validates
  clarification fields. services/provider.py interprets search intents. services/retrieval.py
  reads authorised facts. services/localisation.py formats them locally. There is no provider access
  to the ORM, arbitrary queries, account selection, attachments or conversation history.
  Answers use escaped text. Individual booking details are restricted to the current user.
  Statistics are current-company all-time counts visible to the caller.
- Availability uses booking.resource._open_periods for the full interval and checks
  requested/confirmed overlaps per resource using the existing blocking states. The existing
  privileged occupancy helper is deliberately excluded. If read access or unrestricted
  visibility for occupancy, exceptions or schedules cannot be established, no free slot
  is reported. Times use the user's Odoo time zone (UTC fallback). Recurring schedules
  use the company calendar time zone. Free time is a snapshot, not a reservation.
- Results are capped at ten rows. Availability requires a single date and time range
  and at most 30 candidate resources. Weekly schedules and exceptions are separate lookups.

## Configuration after approval

Install root_ai_assistant after room_booking using an authorised Odoo deployment.
The existing Python environment includes requests and pytz. No provider SDK is needed.

Default ROOT_AI_PROVIDER=mock uses local keyword matching with real authorised ORM reads.
After the first response, the footer indicates the server mode. Demo mode uses no AI.
Thai text outside double-quoted names selects Thai. Numeric follow-ups inherit the pending
question language. English and Thai keywords can be mixed. For example, ask
“วันนี้มีห้องประชุมว่างไหม” followed by “09:00-10:00”, or “ขอดู categories ค่ะ”.
Use the suggestions, or try "Available rooms tomorrow 09:00-10:00", "My upcoming bookings",
"Weekly schedules", "Maintenance", "Rooms for 8 people" or "Booking statistics".
Use double quotes around a resource name, category or booking reference for a specific match.
Use 24-hour HH:MM and today, tomorrow, วันนี้, พรุ่งนี้ or YYYY-MM-DD in mock mode.

For live use configure the Odoo process environment through a server-side secret manager.
Do not commit keys or put them in browser settings. Restart the process after changing settings.

| Variable | Value |
| --- | --- |
| ROOT_AI_PROVIDER | openai |
| ROOT_AI_BASE_URL | Trusted HTTPS API base, default https://api.openai.com/v1 |
| ROOT_AI_MODEL | Provider model supporting Chat Completions and JSON object mode |
| ROOT_AI_API_KEY | Secret supplied to the server process only |

The adapter appends /chat/completions, uses bearer authentication and rejects redirects.
Only the current user-entered question, today's date and fixed instructions go to the provider.
User-entered text can contain private data. Approve the provider's data handling before
enabling it. Provider output can select an intent, limited parameters and a constrained
reply template. The local formatter always controls wording and facts. No second provider call is made.
Invalid plans or provider failures show an error. Live mode never silently falls back to mock.
For wider use, set request quotas at the provider or reverse proxy.

## Offline checks and acceptance

From this folder run the project's Python with -B -m unittest discover -s tests -v.
The suite substitutes in-memory records and a simulated HTTP response. It requires neither
Odoo database access nor an API key.

After installation approval, verify Overview-only visibility, desktop/mobile sizing, keyboard
controls, state retention, close/reset and permission denial. Compare resource results with
the calendar and own bookings, check a blocked interval and check an unknown time range.
Test a disabled provider and a timed-out request. Confirm the dashboard remains usable.
Review credential redaction and company isolation before enabling live mode.
