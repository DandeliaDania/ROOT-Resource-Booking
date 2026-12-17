# Nong ROOT MVP

Mock deployment approved. Live AI is outside Phase 7.

- [x] Phase 1 - Independent add-on, backend assets and service packages.

- [x] Phase 2 - Overview-only OWL launcher, responsive chat, original avatar and in-memory turns.

- [x] Phase 3 - Current-company ORM lookups, own bookings, schedules, exceptions, stats and conservative occupancy checks.

- [x] Phase 4 - Mock default and configurable HTTPS Chat Completions adapter. The provider selects a constrained reply template. Facts stay local.

- [x] Phase 5 - Offline validation passed. Eight tests, Python compile and controller import, XML, asset paths, CSS brace check, native and Odoo-transpiled JS syntax, restricted-call review.

- [x] Simulated JavaScript handlers checked for action visibility, resizing, minimising, draft and history retention, and close/reset.

## Phase 6 - DONE (17 December 2026)

- [x] Verified prior archive. Refreshed after schedule and filestore changes.
  Backup folder ROOT_BACKUPS/pre_nong_root_20261217_044016_886454. Archive list passed and 80 file hashes matched.
- [x] Installed only root_ai_assistant 19.0.1.0.0 on room_booking_db with ROOT_AI_PROVIDER=mock.
  Exit 0. Installed module count 27 to 28. No pending operations.
- [x] Restarted on port 8069. HTTP 200. No new server errors or migration messages.
  New warning for missing manifest author. Existing HTTP interface warning unchanged.

## Phase 7 - PARTIAL (17 December 2026)

- [x] Compared room_booking before and after. Same source hash, version 19.0.1.1.7,
  seven booking table hashes, list/form architectures, administrator rights, record rule and ACL metadata.
  Dashboard reported nine resources both times. Four workflow buttons remained in the form.
- [x] Read-only Odoo shell calls with a substituted request and real administrator ORM environment:
  categories, requirements, weekly schedules, booking counts and empty personal bookings.
  Mock responses matched calendar availability for six intervals on 21-23 December 2026.
- [x] Off-topic and write requests refused. Wrong company and public user denied.
  Anonymous HTTP JSON-RPC returned Odoo Session Expired with no result.
- [x] Injected provider error returned a friendly message. Dashboard backend still responded.
- [x] All three assets registered. Static files served byte-for-byte including original JPEG.
- [ ] Remaining visual checks for authorised Overview only, avatar, suggestions, typed questions,
  compact/expand/minimise/reopen, clear, browser console and booking navigation.
- [ ] Verify different owners and occupied-slot conflicts with authorised data. No bookings and
  no second internal user at verification time. Workflow transitions were not executed.
- [x] User confirmed browser rendering and category retrieval for the installed mock version.
- [ ] Confirm visual failure isolation.

Stopped after Phase 7. No live provider configured.

## Bilingual conversation - deployed in mock mode, browser acceptance pending

- [x] English, Thai and common mixed questions, polite small talk and domain-specific refusals.
- [x] Localised authorised results and errors. Preserve resource names and identifiers.
- [x] Constrained pending availability fields, same-language time-only follow-up and reset.
- [x] Compact footer mode label, localised prompts, loading and retry text. Original JPEG verified.
- [x] 18 offline tests passed (8 original, 10 bilingual), simulated provider and ORM only.
- [x] Offline controller authorisation and error checks, simulated JavaScript state, XML parsing,
  Python import/compile and JavaScript syntax before and after Odoo transpilation passed.
- [x] Approved deployment of Python and backend assets in mock mode.
- [ ] Verify both languages, numeric follow-ups, mode label and actual ORM output in the browser.

Implementation phase used offline checks only.

## Bilingual deployment - 17 December 2026

- [x] Verified old backup and refreshed it under ROOT_BACKUPS/pre_bilingual_20261217_045838_374355.
  PostgreSQL archive list verified and all 92 filestore file hashes matched.
- [x] Restarted room_booking_db in mock mode. No module upgrade or schema change.
  Registry loaded in 0.626s, 28 modules installed and HTTP 200 on port 8069.
- [x] Odoo generated and served web.assets_web.min.js version 0e80cb4.
  Both mode labels present. Three static assets and the original avatar matched byte for byte.
- [x] Reran 18 offline tests. All passed.
- [x] Direct controller invocation using a substituted HTTP request and actual read-only Odoo
  ORM under a non-elevated booking administrator. Thai and English greetings, three active
  category names, mixed language lookup of nine resources and capacities, and empty personal
  bookings passed. Four time ranges matched the calendar for direct and follow-up questions.
- [x] Out-of-scope, write, private lookup and injection requests refused. Public user and
  invalid company denied. Injected provider errors returned localised replies in both languages.
- [x] Same room_booking source hash, seven business table hashes, view architectures and
  permission metadata before and after. No migration or server errors observed.
- [ ] Browser unavailable. Confirm bilingual input, footer, follow-ups, resize, minimise,
  avatar, Overview-only visibility and console after hard refresh.
- [ ] No booking records were present for verifying occupied slots or cross-owner filtering.

## Bilingual deployment recheck - 17 December 2026, 05:33 local

- [x] Verified fresh backup pre_bilingual_recheck_20261217_053323_990913 and 95 filestore hashes.
- [x] Restarted in mock mode without upgrades. Registry loaded in 0.625s. HTTP 200.
  Bundle 0e80cb4 already current. Both labels present and all assets including avatar matched.
- [x] 18 offline tests passed. Separate read-only ORM controller checks with a substituted
  request passed in Thai and English for greetings, three categories, nine resource names
  and capacities, empty personal bookings, refusals, denied access and simulated provider errors.
  Four calendar intervals and follow-ups matched. Signed-out HTTP request refused.
- [x] ROOT source and seven business table hashes unchanged. Same views and access metadata.
  No migration or server errors. Existing manifest author and HTTP interface warnings remain.
- [ ] Browser connection unavailable. Confirm bilingual rendering and interactions manually.
- [ ] Occupied-slot and cross-owner checks still need authorised nonempty booking data.
