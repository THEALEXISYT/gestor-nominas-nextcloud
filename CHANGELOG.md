<p align="right"><b>English</b> · <a href="CHANGELOG.es.md">Español</a></p>

# Changelog

What each version brings. Every new change comes in through a pull request.

## 0.1 beta

Fixed: in **Trabajadores**, with a medium-width window (tablet or half screen), the buttons of each row now wrap to a second line instead of running off to the right.

Every list now has a search box with its button, filters and sorting, and results change as you type or choose, without reloading the page. **Trabajadores** filters by status, document type and access sheet, and sorts by name, sign-up date or document. **Registro** and the history under *Repartir nóminas* filter by action, who did it and dates. **Descargar en Excel** downloads exactly what is filtered. Names and documents searched are never put in the page address.

first public, generic version: delivery of payslips and documents by DNI, NIE or passport, worker account creation, a panel inside Nextcloud and an app so that everyone sees only their own.

Added the step-by-step installation guide (`INSTALL.md`).

The two READMEs are now the same, in Spanish and in English, and the technical details move to `TECHNICAL.md`.

All the documentation is now in English and Spanish.

Texts and looks (colors, logo, font, access sheet, message, report and menu) are now changed in `app/nominas/personalizar/`, explained in `CUSTOMIZE.md`. What you see does not change.

Fixed: behind a proxy that lowercases header names (such as HAProxy), uploading from the panel said the page had expired.

There is now a loading bar while files upload, and the waiting screen shows progress and what is being saved (accounts and files). The full report comes folded.

The history now records everything done in the app and who did it: files and lists uploaded, passwords changed, access sheets viewed, names and documents corrected, deactivations, reactivations and deletions. The full record can be downloaded for a spreadsheet (up to 5 MB). A deletion is noted without any data about the person.

The menu has a **Registro** (log) button that opens the full history. It is still at the bottom of *Repartir nóminas* too.
