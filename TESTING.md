<p align="right"><b>English</b> · <a href="TESTING.es.md">Español</a></p>

# Tests

Done in a lab cloud with made-up data (Nextcloud 35.0.4).

## Security

| Check | Result |
|---|---|
| Other people's data hidden in each person's payslip (16 traps) | 14 failed; now 0 |
| Split page identical to the original (146 pages, pixel by pixel) | Good |
| Worker trying to see the staff list or another worker | 18 leaks; now 0 |
| Finding out from outside, without a password, whose a DNI is | It was possible; closed for worker accounts |
| Worker trying to upload, delete, rename or share | Blocked, also from the mobile app |
| 78 attempts to upload, delete, move, copy and share as a worker, also with encoded addresses | All rejected; no file changed |
| 258 cloud addresses (read), as a worker and without signing in | 0 leaks |
| Panel: who gets in, forged forms, tampered paths, HTML in names | 0 failures |
| New password, deactivation, DNI correction and deletion: session, app and password | 12 of 12: the previous one stops working |
| Manager changing the password, the document or the status of an account with more groups (admin, management or other) | It was possible before; now rejected |
| Manager opening the sheet with the password of someone who has been given another group | No longer shown, and deleted |
| Worker with another group (real Nextcloud 35) | Uploads their own things; cannot touch their payslips or share; does not see the user list |
| Worker without another group (real Nextcloud 35) | Cannot upload, delete or search for anyone; the same if the extra group is removed |

## Operation

| Check | Result |
|---|---|
| Whose it is, month and name (6,000 made-up payslips) | 100 % (before: 98.8 %, 43.7 % and almost 0 %) |
| 54 difficult files: broken, rotated, encrypted, photos, huge | All read or set aside with their reason |
| 45 worker lists in CSV and Excel | No errors; doubtful entries are rejected with a notice |
| 500-page PDF | Read in about 2 s |
| Killing the delivery process 9 times with 160 payslips half done | 160 in place, none repeated |
| Cloud failing 1 in every 8 requests (75 payslips) | 75 in place, none repeated; the last one, once the cloud recovered |
| Pressing «alta» (create) or «nueva contraseña» (new password) 4 times at once | A single account, and the sheet works |

## Timings

| | Before | Now |
|---|---|---|
| Request to the cloud (lab) | 470 ms | 13-20 ms |
| Pass with nothing new | 17 requests | 1 request |
| Reading a payslip | — | 5 ms |

With 300 workers (lab):

| | Before | Now |
|---|---|---|
| Creating all 300 accounts with a list | Failed from person 51 on | 268 s (0.9 s each) |
| First month, one PDF with 300 payslips | 88 s, 5,956 requests | 31 s, 1,589 requests |
| Payslips in place | 300 of 300 | 300 of 300 |

In the lab (SQLite database) some simultaneous accesses got «database busy» and got in on retrying.

## Counter and history

| Check | Result |
|---|---|
| Two months of a made-up staff and their contracts, watching the counter | Advances live; all users and payslips in the history |
| In the browser, list of 300 people | The counter advances on its own, the search box filters, no console errors |
| Worker requesting the history | Rejected |
| Searching «nunez» or a document typed with dots | Finds Núñez and the document |
| Filtering by action, author and dates and downloading the spreadsheet | Only the filtered rows come out |
| Workers: search, filter by status, type and sheet, sort by name, sign-up date and document | Only what matches, the same in the spreadsheet |
| Filtering the history while it refreshes on its own | The chosen filters stay |
| Worker requesting the list of workers or its spreadsheet | Rejected |
| New password, name change, deactivation, reactivation, sheet viewed and deletion from the panel | Recorded with who did it; the deletion without the person's data |

## To keep an eye on

- Pillow 13.0.0 has an advisory with no fixed version (CVE-2026-137940). It concerns `ImageMath`, which is not used here.

## Not tested

- A real payslip from the accountant.
